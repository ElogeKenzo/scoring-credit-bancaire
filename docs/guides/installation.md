# Guide d'installation

Ce guide couvre le poste de développement, puis les serveurs de recette et de production (section 3.8 du CDC).

## 1. Poste de développement

### 1.1 Logiciels

| Logiciel | Version | Usage |
|---|---|---|
| Python | 3.12 | API |
| Node.js | 22 LTS | Interface |
| Git | 2.40 ou plus | Dépôt |
| Docker et Compose v2 | facultatif | Environnement identique à la production |
| PostgreSQL | 17, facultatif | Tests d'intégration hors Docker |

### 1.2 API

```bash
cd backend
python -m venv .venv
. .venv/bin/activate                                   # Windows : .venv\Scripts\activate
pip install --require-hashes --no-deps -r requirements-dev.lock
```

Les dépendances sont verrouillées avec leurs empreintes (`requirements.lock` pour l'exécution, `requirements-dev.lock` pour les outils). Pour les mettre à jour : `uv pip compile pyproject.toml --universal --python-version 3.12 --generate-hashes -o requirements.lock`, puis la même commande avec `--extra dev -c requirements.lock -o requirements-dev.lock`.

### 1.3 Configuration de l'API

Toutes les variables commencent par `SCORING_`. Aucun secret n'a de valeur par défaut : l'API refuse de démarrer sans `SCORING_SECRET_KEY`.

| Variable | Défaut | Rôle |
|---|---|---|
| `SCORING_ENVIRONMENT` | `production` | `development`, `test`, `recette`, `production` ; Swagger UI seulement en `development` et `test` |
| `SCORING_DATABASE_URL` | `sqlite:///./scoring.db` | Ex. `postgresql+psycopg://scoring:***@db:5432/scoring` |
| `SCORING_SECRET_KEY` | aucun | Clé de signature des jetons, 32 caractères au moins (`openssl rand -hex 32`) |
| `SCORING_FRONTEND_ORIGIN` | `http://localhost:3000` | Seule origine autorisée par CORS |
| `SCORING_LOG_LEVEL` | `INFO` | `DEBUG` à `CRITICAL` |
| `SCORING_ACCESS_TOKEN_MINUTES` | 15 | Durée du jeton d'accès |
| `SCORING_REFRESH_TOKEN_DAYS` | 7 | Durée du jeton de renouvellement |
| `SCORING_MAX_LOGIN_FAILURES` | 5 | Échecs avant verrouillage |
| `SCORING_LOCK_MINUTES` | 15 | Durée du verrouillage |
| `SCORING_LOGIN_RATE_PER_MINUTE` | 10 | Tentatives de connexion par minute et par adresse IP |
| `SCORING_SMTP_HOST`, `_PORT`, `_USER`, `_PASSWORD`, `_SENDER`, `_STARTTLS` | vide, 587, …, `true` | Notifications F-19 ; sans hôte, aucune notification n'est envoyée |

### 1.4 Base et premiers comptes

```bash
alembic upgrade head
python -m app.cli creer-agence --code AG001 --nom "Agence Centrale de Douala" --ville Douala
SCORING_NOUVEAU_MOT_DE_PASSE='…' python -m app.cli creer-utilisateur \
    --email admin@example.com --nom "Administrateur" --role ADMIN
```

Le mot de passe passe par une variable d'environnement pour ne pas rester dans l'historique du terminal. Rôles : `CONSEILLER`, `ANALYSTE`, `RESPONSABLE`, `ADMIN`, `AUDITEUR` ; `--agence` est obligatoire pour les trois premiers.

Import du jeu de référence IDM (F-23) :

```bash
python -m app.cli importer-idm ../idm/org.banque.credit.atl/models/banque_relationnel.xmi \
    --agence AG001 --conseiller conseiller@example.com
```

### 1.5 Interface

```bash
cd frontend
npm ci
BACKEND_URL=http://127.0.0.1:8000 npm run dev
```

`BACKEND_URL` est l'adresse interne de l'API : l'interface relaie `/api/*` vers elle, si bien que navigateur et API partagent la même origine (cookies `SameSite=Strict`). En production, cette adresse est fixée **à la construction** (`npm run build`).

Types de l'API : après un changement de contrat, `python -m app.cli openapi ../frontend/openapi.json` puis `npm run api:types`.

## 2. Recette et production

### 2.1 Serveur

Ubuntu Server 24.04 LTS, 2 vCPU, 4 Go de RAM, 80 Go de disque (section 3.14), Docker 27 et Compose v2, ports 80 et 443 ouverts, un nom DNS par service (application et supervision), un second disque ou un partage pour la copie externe des sauvegardes.

### 2.2 Images

Elles sont construites et publiées par la chaîne CI à chaque étiquette `vX.Y.Z` (`ghcr.io/<compte>/scoring-api` et `scoring-web`). Construction manuelle :

```bash
docker build -t scoring-api:1.0.0 backend
docker build --build-arg BACKEND_URL=http://api:8000 -t scoring-web:1.0.0 frontend
```

L'image de l'API applique les migrations au démarrage, tourne sous un utilisateur non privilégié et n'utilise qu'un processus (le limiteur de connexions est en mémoire).

### 2.3 Configuration

```bash
sudo mkdir -p /srv/scoring && cd /srv/scoring
git clone <dépôt> .
cp infra/.env.example infra/.env && chmod 600 infra/.env
# Remplir infra/.env : domaines, secrets (openssl rand -hex 32), SMTP, dossiers de sauvegarde.
```

`infra/.env` n'est jamais versionné. La phrase de chiffrement des sauvegardes (`SAUVEGARDE_PHRASE`) doit aussi être conservée **hors du serveur** (coffre-fort de l'exploitant) : sans elle, aucune sauvegarde n'est restaurable.

### 2.4 Démarrage

```bash
docker compose -f infra/docker-compose.prod.yml --env-file infra/.env up -d
docker compose -f infra/docker-compose.prod.yml --env-file infra/.env exec api \
    sh -c 'python -m app.cli creer-agence --code AG001 --nom "Agence Centrale de Douala"'
docker compose -f infra/docker-compose.prod.yml --env-file infra/.env exec \
    -e SCORING_NOUVEAU_MOT_DE_PASSE='…' api \
    python -m app.cli creer-utilisateur --email admin@banque.example --nom "Administrateur" --role ADMIN
curl -fsS https://<domaine>/api/v1/sante
```

Caddy obtient les certificats TLS automatiquement. Seul Caddy est exposé ; la base est sur un réseau interne, `/metrics` n'est pas publié.

### 2.5 Recette

Même procédure avec `ENVIRONNEMENT=recette` et un domaine de recette. La recette se joue sur PostgreSQL avec le jeu de l'Annexe E (import IDM ci-dessus).

## 3. Désinstallation

`docker compose -f infra/docker-compose.prod.yml --env-file infra/.env down` arrête les services et garde les volumes ; ajouter `-v` les supprime **définitivement** (faire d'abord une sauvegarde).
