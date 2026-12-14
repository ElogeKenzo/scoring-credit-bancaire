"""Paramètres de scoring, tableau de bord, journal d'audit et contrôle de vie."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import PageNumber, PageSize, SessionDep, errors, require
from app.api.schemas import (
    AuditOut,
    Id,
    PageOut,
    ParametreCreation,
    ParametreOut,
    Repartition,
    Sante,
    TableauDeBord,
)
from app.core.temps import day_bounds
from app.db import repositories as repo
from app.db.models import Role, Utilisateur
from app.services import parametres as service
from app.services.audit import Action
from app.services.portefeuille import compute_indicateurs

router = APIRouter()

Admin = Annotated[Utilisateur, Depends(require(Role.ADMIN))]
Responsable = Annotated[Utilisateur, Depends(require(Role.RESPONSABLE))]
Controleur = Annotated[Utilisateur, Depends(require(Role.AUDITEUR, Role.ADMIN))]
Jour = Annotated[date | None, Query(ge=date(1900, 1, 1), le=date(2200, 1, 1))]


@router.get(
    "/parametres-scoring",
    tags=["Paramètres"],
    summary="Lister les versions",
    responses=errors(401, 403),
)
def list_parametres(_user: Admin, session: SessionDep) -> list[ParametreOut]:
    return [ParametreOut.model_validate(p) for p in repo.list_parametres(session)]


@router.post(
    "/parametres-scoring",
    status_code=201,
    tags=["Paramètres"],
    summary="Créer une version",
    responses=errors(401, 403, 409, 422),
)
def create_parametre(body: ParametreCreation, user: Admin, session: SessionDep) -> ParametreOut:
    return ParametreOut.model_validate(service.create_version(session, user, body.model_dump()))


@router.post(
    "/parametres-scoring/{id}/activer",
    tags=["Paramètres"],
    summary="Activer une version",
    responses=errors(401, 403, 404, 422),
)
def activate_parametre(id: Annotated[Id, Path()], user: Admin, session: SessionDep) -> ParametreOut:
    return ParametreOut.model_validate(service.activate_version(session, user, id))


def _repartitions(data: dict[str, tuple[int, int]]) -> list[Repartition]:
    return [Repartition(libelle=k, nombre=n, montant=m) for k, (n, m) in sorted(data.items())]


@router.get(
    "/tableau-de-bord",
    tags=["Pilotage"],
    summary="Indicateurs du portefeuille",
    responses=errors(401, 403),
)
def get_tableau_de_bord(user: Responsable, session: SessionDep) -> TableauDeBord:
    data = compute_indicateurs(session, user)
    return TableauDeBord(
        par_decision=_repartitions(data.par_decision),
        par_statut=_repartitions(data.par_statut),
        total_demandes=sum(n for n, _ in data.par_statut.values()),
        montant_total=sum(m for _, m in data.par_statut.values()),
        delai_moyen_secondes=data.delai_moyen_secondes,
    )


@router.get(
    "/audit", tags=["Audit"], summary="Journal d'audit filtré", responses=errors(401, 403, 422)
)
def list_audit(
    _user: Controleur,
    session: SessionDep,
    action: Action | None = None,
    entite: Annotated[str | None, Query(pattern=r"^[a-z_]{1,40}$")] = None,
    acteur_id: Annotated[Id | None, Query()] = None,
    du: Jour = None,
    au: Jour = None,
    page: PageNumber = 1,
    size: PageSize = 20,
) -> PageOut[AuditOut]:
    start, end = day_bounds(du, au)
    filters = repo.AuditFilter(action=action, entite=entite, acteur_id=acteur_id, du=start, au=end)
    result = repo.list_audit(session, filters, page, size)
    return PageOut(
        elements=[AuditOut.model_validate(a) for a in result.elements],
        page=page,
        size=size,
        total=result.total,
    )


@router.get(
    "/sante",
    tags=["Exploitation"],
    summary="Contrôle de vie",
    responses={503: {"model": Sante, "description": "Service indisponible"}},
)
def get_sante(response: Response, session: SessionDep) -> Sante:
    try:
        repo.ping(session)
    except SQLAlchemyError:
        response.status_code = 503
        return Sante(statut="indisponible", base_de_donnees="indisponible")
    return Sante(statut="ok", base_de_donnees="ok")
