from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.api.deps import PageNumber, PageSize, SessionDep, errors, require
from app.api.routers.auth import to_out
from app.api.schemas import (
    Id,
    PageOut,
    UtilisateurCreation,
    UtilisateurModification,
    UtilisateurOut,
)
from app.db import repositories as repo
from app.db.models import Role, Utilisateur
from app.services import auth as service

router = APIRouter(prefix="/utilisateurs", tags=["Utilisateurs"])
Admin = Annotated[Utilisateur, Depends(require(Role.ADMIN))]


@router.get("", summary="Lister les comptes", responses=errors(401, 403, 422))
def list_utilisateurs(
    _user: Admin, session: SessionDep, page: PageNumber = 1, size: PageSize = 20
) -> PageOut[UtilisateurOut]:
    result = repo.list_utilisateurs(session, page, size)
    return PageOut(
        elements=[to_out(u) for u in result.elements], page=page, size=size, total=result.total
    )


@router.post("", status_code=201, summary="Créer un compte", responses=errors(401, 403, 409, 422))
def create_utilisateur(
    body: UtilisateurCreation, user: Admin, session: SessionDep
) -> UtilisateurOut:
    created = service.create_utilisateur(
        session,
        email=body.email,
        nom=body.nom,
        role=body.role,
        agence_code=body.agence_code,
        password=body.mot_de_passe,
        acteur_id=user.id,
    )
    return to_out(created)


@router.patch(
    "/{id}",
    summary="Désactiver, réactiver ou réinitialiser un compte",
    responses=errors(401, 403, 404, 409, 422),
)
def update_utilisateur(
    id: Annotated[Id, Path()], body: UtilisateurModification, user: Admin, session: SessionDep
) -> UtilisateurOut:
    updated = service.update_utilisateur(
        session, id, actif=body.actif, password=body.mot_de_passe, acteur=user
    )
    return to_out(updated)
