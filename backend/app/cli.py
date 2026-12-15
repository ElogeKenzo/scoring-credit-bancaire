"""Commandes d'exploitation : agences, comptes, import IDM, contrat OpenAPI."""

import argparse
import getpass
import json
import os
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, IntrouvableError
from app.db import repositories as repo
from app.db.models import Agence, Role
from app.db.session import get_sessionmaker
from app.domain.regles import ReglesNonRespecteesError
from app.services.auth import create_utilisateur
from app.services.import_idm import import_file
from app.services.migration_donnees import MigrationError, migrate_data

MIN_PASSWORD_LENGTH = 12


def _read_password() -> str:
    """Jamais en argument : il resterait visible dans l'historique du terminal."""
    password = os.environ.get("SCORING_NOUVEAU_MOT_DE_PASSE") or getpass.getpass("Mot de passe : ")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise SystemExit(f"Mot de passe trop court ({MIN_PASSWORD_LENGTH} caractères au minimum).")
    return password


def _creer_agence(session: Session, args: argparse.Namespace) -> None:
    if repo.get_agence_by_code(session, args.code) is None:
        session.add(Agence(code=args.code, nom=args.nom, ville=args.ville))
        session.commit()
    print(f"Agence {args.code} prête.")


def _creer_utilisateur(session: Session, args: argparse.Namespace) -> None:
    user = create_utilisateur(
        session,
        email=args.email,
        nom=args.nom,
        role=Role(args.role),
        agence_code=args.agence,
        password=_read_password(),
        acteur_id=None,
    )
    print(f"Compte {user.id} créé avec le rôle {user.role}.")


def _importer_idm(session: Session, args: argparse.Namespace) -> None:
    agence = repo.get_agence_by_code(session, args.agence)
    if agence is None:
        raise IntrouvableError("Agence introuvable : créez-la avec la commande creer-agence.")
    creator = repo.get_utilisateur_by_email(session, args.conseiller) if args.conseiller else None
    if args.conseiller and creator is None:
        raise IntrouvableError("Conseiller introuvable.")
    report = import_file(
        session, args.fichier, agence=agence, cree_par=creator.id if creator else None
    )
    print(f"Import terminé : {report.clients} clients, {report.demandes} demandes ajoutés.")


def _migrer_donnees(_session: Session, args: argparse.Namespace) -> None:
    for report in migrate_data(args.source, get_settings().database_url):
        print(f"{report.table:<20}{report.lignes:>10}  {report.empreinte}")
    print("Migration terminée : comptages et sommes de contrôle identiques.")


def _openapi(_session: Session, args: argparse.Namespace) -> None:
    from app.main import create_app

    content = json.dumps(create_app().openapi(), ensure_ascii=False, indent=2)
    args.sortie.write_text(content + "\n", encoding="utf-8", newline="\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__)
    commands = parser.add_subparsers(required=True)

    agence = commands.add_parser("creer-agence")
    agence.add_argument("--code", required=True)
    agence.add_argument("--nom", required=True)
    agence.add_argument("--ville")
    agence.set_defaults(run=_creer_agence)

    utilisateur = commands.add_parser("creer-utilisateur")
    utilisateur.add_argument("--email", required=True)
    utilisateur.add_argument("--nom", required=True)
    utilisateur.add_argument("--role", required=True, choices=[r.value for r in Role])
    utilisateur.add_argument("--agence")
    utilisateur.set_defaults(run=_creer_utilisateur)

    idm = commands.add_parser("importer-idm")
    idm.add_argument("fichier", type=Path)
    idm.add_argument("--agence", default="AG001")
    idm.add_argument("--conseiller", help="e-mail du conseiller créateur des demandes")
    idm.set_defaults(run=_importer_idm)

    migration = commands.add_parser(
        "migrer-donnees", help="copie une base SQLite vers SCORING_DATABASE_URL (PostgreSQL)"
    )
    migration.add_argument("source", help="exemple : sqlite:///scoring.db")
    migration.set_defaults(run=_migrer_donnees)

    openapi = commands.add_parser("openapi")
    openapi.add_argument("sortie", type=Path)
    openapi.set_defaults(run=_openapi)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        with get_sessionmaker()() as session:
            args.run(session, args)
    except (AppError, ReglesNonRespecteesError, MigrationError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
