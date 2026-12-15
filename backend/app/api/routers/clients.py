from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import PageNumber, PageSize, SessionDep, errors, require
from app.api.schemas import ClientCreation, ClientModification, ClientOut, Id, PageOut, Texte
from app.db import repositories as repo
from app.db.models import Role, Utilisateur
from app.services import clients as service

router = APIRouter(prefix="/clients", tags=["Clients"])
Conseiller = Annotated[Utilisateur, Depends(require(Role.CONSEILLER))]
Lecteur = Annotated[Utilisateur, Depends(require(Role.CONSEILLER, Role.ANALYSTE, Role.RESPONSABLE))]
Anonymiseur = Annotated[Utilisateur, Depends(require(Role.RESPONSABLE, Role.ADMIN))]
Recherche = Annotated[
    Texte | None, Query(max_length=100, description="Nom ou identifiant, en partie")
]


@router.get("", summary="Lister et rechercher les clients", responses=errors(401, 403, 422))
def list_clients(
    user: Lecteur,
    session: SessionDep,
    page: PageNumber = 1,
    size: PageSize = 20,
    q: Recherche = None,
) -> PageOut[ClientOut]:
    result = repo.list_clients(
        session, agence_id=user.agence_id, q=q.strip() if q else None, page=page, size=size
    )
    return PageOut(
        elements=[ClientOut.model_validate(c) for c in result.elements],
        page=page,
        size=size,
        total=result.total,
    )


@router.post("", status_code=201, summary="Créer un client", responses=errors(401, 403, 409, 422))
def create_client(body: ClientCreation, user: Conseiller, session: SessionDep) -> ClientOut:
    return ClientOut.model_validate(service.create_client(session, user, body.model_dump()))


@router.patch("/{id}", summary="Modifier un client", responses=errors(401, 403, 404, 422))
def update_client(
    id: Annotated[Id, Path()], body: ClientModification, user: Conseiller, session: SessionDep
) -> ClientOut:
    changes = body.model_dump(exclude_none=True)
    return ClientOut.model_validate(service.update_client(session, user, id, changes))


@router.post(
    "/{id}/anonymiser", summary="Anonymiser un client", responses=errors(401, 403, 404, 422)
)
def anonymize_client(
    id: Annotated[Id, Path()], user: Anonymiseur, session: SessionDep
) -> ClientOut:
    return ClientOut.model_validate(service.anonymize_client(session, user, id))
