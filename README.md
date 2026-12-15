# Scoring de crédit bancaire

Application web qui évalue les demandes de crédit d'un réseau d'agences : saisie des clients et des demandes, calcul automatique du score, de la mensualité et du taux d'effort, décision motivée de l'analyste, contestation, tableau de bord et journal d'audit. Les règles reprennent exactement la chaîne IDM (`/idm`) et donnent les résultats de l'Annexe E du cahier des charges (`docs/cdc`).

Toutes les données du dépôt sont **fictives**.

## Contenu

| Dossier | Rôle |
|---|---|
| `backend/` | API FastAPI (Python 3.12), domaine de scoring, migrations Alembic, tests pytest, test de charge Locust |
| `frontend/` | Interface Next.js 16 (React 19, TypeScript), tests Vitest et Playwright |
| `infra/` | Images, Docker Compose, Caddy, Prometheus, Grafana, sauvegarde, déploiement |
| `docs/` | Cahier des charges, guides, traçabilité, décisions, rapports d'étape, preuves |
| `idm/` | Projet de la chaîne IDM (référence, non modifié) |

## Prérequis

* Python 3.12 et Node.js 22 LTS ;
* pour l'équivalent de la production : Docker 27 et Docker Compose v2 ;
* PostgreSQL 17 si l'on n'utilise pas Docker (SQLite suffit en développement).

## Lancement rapide (développement, SQLite)

```bash
# API
cd backend
python -m venv .venv && . .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install --require-hashes --no-deps -r requirements-dev.lock
export SCORING_ENVIRONMENT=development
export SCORING_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
alembic upgrade head
python -m app.cli creer-agence --code AG001 --nom "Agence Centrale de Douala"
SCORING_NOUVEAU_MOT_DE_PASSE='choisissez-un-mot-de-passe' \
  python -m app.cli creer-utilisateur --email admin@example.com --nom "Admin" --role ADMIN
uvicorn app.main:create_app --factory --port 8000

# Interface, dans un second terminal
cd frontend
npm ci
BACKEND_URL=http://127.0.0.1:8000 npm run dev            # http://localhost:3000
```

Démonstration avec les comptes fictifs et les 8 demandes de référence : `python frontend/e2e/serveur.py 8010`, puis `BACKEND_URL=http://127.0.0.1:8010 npm run dev`. Les identifiants de démonstration sont dans `frontend/e2e/comptes.json`.

Avec Docker : `docker compose -f infra/docker-compose.yml up --build` (renseigner d'abord `SCORING_SECRET_KEY` dans `infra/.env`).

## Vérifications

```bash
cd backend && ruff format --check . && ruff check . && mypy && pytest --cov=app
cd frontend && npm run format:check && npm run lint && npm run typecheck && npm test && npm run e2e
sha256sum -c docs/PROTEGES.sha256          # fichiers de référence intacts
```

Sur PostgreSQL : `TEST_DATABASE_URL=postgresql+psycopg://postgres@hote:5432/postgres pytest`.

## Documentation

| Document | Fichier |
|---|---|
| Guide d'installation (développement et production) | [docs/guides/installation.md](docs/guides/installation.md) |
| Documentation d'API | Swagger UI sur `/docs` (développement et test) ; spécification [docs/api/openapi.json](docs/api/openapi.json) |
| Dossier d'architecture et de conception | [docs/guides/architecture.md](docs/guides/architecture.md) (+ PDF) |
| Guide de migration SQLite → PostgreSQL | [docs/guides/migration-postgresql.md](docs/guides/migration-postgresql.md) |
| Guide d'exploitation et registre d'incidents | [docs/guides/exploitation.md](docs/guides/exploitation.md) (+ PDF), [docs/exploitation/registre-incidents.md](docs/exploitation/registre-incidents.md) |
| Guide utilisateur | [docs/guides/utilisateur.md](docs/guides/utilisateur.md) (+ PDF) |
| Règles de scoring | [docs/guides/regles-scoring.md](docs/guides/regles-scoring.md) |
| Procès-verbal de recette et questionnaire SUS | [docs/recette/](docs/recette/) |
| Traçabilité, décisions, écarts | [docs/TRACABILITE.md](docs/TRACABILITE.md), [docs/DECISIONS.md](docs/DECISIONS.md), [docs/ECARTS_ET_QUESTIONS.md](docs/ECARTS_ET_QUESTIONS.md) |

## Flux Git

`main` (production), `develop` (intégration), `feature/*`, `fix/*`. Commits [Conventional Commits](https://www.conventionalcommits.org/fr/), versions SemVer, [CHANGELOG.md](CHANGELOG.md).
