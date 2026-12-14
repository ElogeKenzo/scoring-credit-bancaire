"""Démarre une API de test : base neuve, comptes fictifs et jeu de référence de la chaîne IDM.

Usage : python e2e/serveur.py [port]. Réservé aux tests et aux démonstrations locales.
"""

import json
import os
import secrets
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
BACKEND = HERE.parents[1] / "backend"
XMI = HERE.parents[1] / "idm/org.banque.credit.atl/models/banque_relationnel.xmi"


def main() -> None:
    folder = Path(tempfile.mkdtemp(prefix="scoring-e2e-"))
    os.environ.setdefault("SCORING_DATABASE_URL", f"sqlite:///{(folder / 'e2e.db').as_posix()}")
    os.environ.setdefault("SCORING_SECRET_KEY", secrets.token_hex(32))
    os.environ.setdefault("SCORING_ENVIRONMENT", "test")
    os.environ.setdefault("SCORING_LOGIN_RATE_PER_MINUTE", "1000")
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))

    import uvicorn
    from alembic import command
    from alembic.config import Config

    from app import cli

    command.upgrade(Config("alembic.ini"), "head")
    data = json.loads((HERE / "comptes.json").read_text(encoding="utf-8"))
    os.environ["SCORING_NOUVEAU_MOT_DE_PASSE"] = data["mot_de_passe"]
    cli.main(["creer-agence", "--code", "AG001", "--nom", "Agence Centrale de Douala"])
    for account in data["comptes"]:
        options = [f"--{key}={account[key]}" for key in ("email", "nom", "role")]
        if account["role"] not in {"ADMIN", "AUDITEUR"}:
            options.append("--agence=AG001")
        cli.main(["creer-utilisateur", *options])
    cli.main(["importer-idm", str(XMI), "--conseiller", "conseiller@example.com"])
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    uvicorn.run("app.main:create_app", factory=True, host="127.0.0.1", port=port, log_config=None)


if __name__ == "__main__":
    main()
