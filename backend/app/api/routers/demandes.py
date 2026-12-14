from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import PageNumber, PageSize, SessionDep, SettingsDep, errors, require
from app.api.schemas import (
    ChangementStatut,
    Contestation,
    DecisionManuelle,
    DecisionOut,
    DemandeCreation,
    DemandeDetail,
    DemandeModification,
    DemandeOut,
    EvaluationHistorique,
    EvaluationOut,
    Id,
    PageOut,
    Simulation,
    SoumissionOut,
    StatutOut,
    TypeCredit,
)
from app.core.config import Settings
from app.core.metrics import EVALUATIONS
from app.core.temps import day_bounds
from app.db import repositories as repo
from app.db.models import DemandeCredit, Role, Utilisateur
from app.domain.etats import StatutDemande
from app.domain.scoring import DecisionAuto, ScoringInput
from app.services import demandes as service
from app.services import notifications
from app.services.portefeuille import export_csv

router = APIRouter(tags=["Demandes"])

Conseiller = Annotated[Utilisateur, Depends(require(Role.CONSEILLER))]
Decideur = Annotated[Utilisateur, Depends(require(Role.ANALYSTE, Role.RESPONSABLE))]
Responsable = Annotated[Utilisateur, Depends(require(Role.RESPONSABLE))]
Lecteur = Annotated[
    Utilisateur,
    Depends(require(Role.CONSEILLER, Role.ANALYSTE, Role.RESPONSABLE, Role.AUDITEUR)),
]
DemandeId = Annotated[Id, Path()]
Jour = Annotated[date | None, Query(ge=date(1900, 1, 1), le=date(2200, 1, 1))]


def get_filter(
    statut: StatutDemande | None = None,
    type_credit: TypeCredit | None = None,
    du: Jour = None,
    au: Jour = None,
) -> repo.DemandeFilter:
    start, end = day_bounds(du, au)
    return repo.DemandeFilter(
        agence_id=None, statut=statut, type_credit=type_credit, du=start, au=end
    )


Filtre = Annotated[repo.DemandeFilter, Depends(get_filter)]


def _detail(session: Session, demande: DemandeCredit) -> DemandeDetail:
    contestable = demande.statut == StatutDemande.REJETEE and not service.is_contested(
        session, demande.id
    )
    return DemandeDetail(
        **DemandeOut.model_validate(demande).model_dump(),
        historique=[
            ChangementStatut.model_validate(h) for h in repo.list_historique(session, demande.id)
        ],
        decisions=[DecisionOut.model_validate(d) for d in repo.list_decisions(session, demande.id)],
        contestable=contestable,
    )


def _notify(
    tasks: BackgroundTasks, notification: notifications.Notification | None, settings: Settings
) -> None:
    if notification:
        tasks.add_task(notifications.send, notification, settings)


@router.get("/demandes", summary="Lister les demandes", responses=errors(401, 403, 422))
def list_demandes(
    user: Lecteur,
    session: SessionDep,
    filters: Filtre,
    page: PageNumber = 1,
    size: PageSize = 20,
) -> PageOut[DemandeOut]:
    result = repo.list_demandes(session, filters.for_agence(user.agence_id), page, size)
    return PageOut(
        elements=[DemandeOut.model_validate(d) for d in result.elements],
        page=page,
        size=size,
        total=result.total,
    )


@router.post(
    "/demandes",
    status_code=201,
    summary="Créer une demande (BROUILLON)",
    responses=errors(401, 403, 409, 422),
)
def create_demande(body: DemandeCreation, user: Conseiller, session: SessionDep) -> DemandeOut:
    return DemandeOut.model_validate(service.create_demande(session, user, body.model_dump()))


@router.get("/demandes/{id}", summary="Consulter une demande", responses=errors(401, 403, 404, 422))
def get_demande(id: DemandeId, user: Lecteur, session: SessionDep) -> DemandeDetail:
    return _detail(session, service.get_demande(session, user, id))


@router.patch(
    "/demandes/{id}",
    summary="Modifier une demande en brouillon",
    responses=errors(401, 403, 404, 409, 422),
)
def update_demande(
    id: DemandeId, body: DemandeModification, user: Conseiller, session: SessionDep
) -> DemandeOut:
    changes = body.model_dump(exclude_none=True, exclude={"version"})
    demande = service.update_demande(session, user, id, body.version, changes)
    return DemandeOut.model_validate(demande)


@router.post(
    "/demandes/{id}/soumettre",
    summary="Soumettre et évaluer",
    responses=errors(401, 403, 404, 409, 422),
)
def submit(
    id: DemandeId,
    user: Conseiller,
    session: SessionDep,
    settings: SettingsDep,
    tasks: BackgroundTasks,
) -> SoumissionOut:
    demande, result, notification = service.submit(session, user, id)
    EVALUATIONS.labels(result.decision_auto).inc()
    _notify(tasks, notification, settings)
    evaluation = EvaluationOut.model_validate(result)
    return SoumissionOut(**evaluation.model_dump(), statut=StatutDemande(demande.statut))


@router.get(
    "/demandes/{id}/evaluations",
    summary="Historique d'évaluation",
    responses=errors(401, 403, 404, 422),
)
def list_evaluations(
    id: DemandeId, user: Lecteur, session: SessionDep
) -> list[EvaluationHistorique]:
    service.get_demande(session, user, id)
    return [
        EvaluationHistorique(
            id=e.id,
            version_regles=e.parametre.version,
            ratio_endettement_pct=e.ratio_endettement_pct,
            score=e.score,
            mensualite=e.mensualite,
            taux_effort_pct=e.taux_effort_pct,
            decision_auto=DecisionAuto(e.decision_auto),
            motifs=e.motifs or [],
            entrees=e.entrees,
            calcule_le=e.calcule_le,
        )
        for e in repo.list_evaluations(session, id)
    ]


@router.post(
    "/demandes/{id}/decision",
    summary="Décision manuelle",
    responses=errors(401, 403, 404, 409, 422),
)
def decide(
    id: DemandeId,
    body: DecisionManuelle,
    user: Decideur,
    session: SessionDep,
    settings: SettingsDep,
    tasks: BackgroundTasks,
) -> StatutOut:
    demande, notification = service.decide(session, user, id, body.decision, body.motif)
    _notify(tasks, notification, settings)
    return StatutOut.model_validate(demande)


@router.post(
    "/demandes/{id}/contester",
    summary="Contester un rejet",
    responses=errors(401, 403, 404, 409, 422),
)
def contest(
    id: DemandeId,
    body: Contestation,
    user: Conseiller,
    session: SessionDep,
    settings: SettingsDep,
    tasks: BackgroundTasks,
) -> StatutOut:
    demande, notification = service.contest(session, user, id, body.motif)
    _notify(tasks, notification, settings)
    return StatutOut.model_validate(demande)


@router.post(
    "/simulations",
    summary="Simuler un score sans rien enregistrer",
    responses=errors(401, 403, 422),
)
def simulate(body: Simulation, _user: Conseiller, session: SessionDep) -> EvaluationOut:
    result = service.simulate(session, ScoringInput(**body.model_dump()))
    return EvaluationOut.model_validate(result)


@router.get(
    "/exports/demandes.csv",
    summary="Exporter le portefeuille filtré",
    response_class=Response,
    responses={
        200: {"content": {"text/csv": {"schema": {"type": "string"}}}},
        **errors(401, 403, 422),
    },
)
def export_demandes(user: Responsable, session: SessionDep, filters: Filtre) -> Response:
    content = export_csv(session, user, filters.for_agence(user.agence_id))
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="demandes.csv"'},
    )
