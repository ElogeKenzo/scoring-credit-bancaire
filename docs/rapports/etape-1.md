# Rapport d'étape 1 : socle du projet

1. **Fait** : monorepo `/backend`, `/frontend`, `/infra`, `/docs`, `/idm` ; branches `main`, `develop`, `feature/*` ; Ruff, mypy strict, ESLint, Prettier, pytest, Vitest ; `.pre-commit-config.yaml` ; README ; migrations Alembic 0001–0003 fidèles à `schema_reference.sql` (triggers d'immutabilité dans les deux dialectes) ; `GET /api/v1/sante` ; erreur unique `{code, message, details}` ; journaux JSON avec identifiant de corrélation ; Dockerfiles et `infra/docker-compose.yml` ; `.github/workflows/ci.yml`. Exigences : NF-09, NF-10 (socle).
2. **Preuves** : `test_migrations_match_reference_schema` (SQLite et PostgreSQL 17), `test_health`, `test_headers_and_single_error_format`, `test_json_logs` ; Ruff, mypy, ESLint, Prettier sans erreur.
3. **Écarts** : pipeline jamais exécuté, pas de protection de `main` (E-02) ; `docker compose up` non exécuté (E-01). La définition de terminé n'est donc atteinte que sur ses parties vérifiables localement.
4. **Suite** : étape 2.
