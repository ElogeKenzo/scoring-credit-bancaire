# Dossier d'architecture et de conception

Version 1.0.0 — 15/12/2026. Référence : cahier des charges v1.0 (`docs/cdc`), sections 3.1 à 3.14.

## 1. Vue d'ensemble

L'application transpose la chaîne IDM (modèle `Credit`, transformation ATL `Credit2Relationnel`, générateur Acceleo) en une application web à trois niveaux : une interface Next.js, une API FastAPI qui porte toutes les règles, une base relationnelle (SQLite en bêta, PostgreSQL 17 en production). Les décisions de conception non tranchées par le CDC sont dans [DECISIONS.md](../DECISIONS.md).

![Diagramme de composants](../cdc/diagrams/composants.png)

![Diagramme de déploiement](../cdc/diagrams/deploiement.png)

Écarts avec ces diagrammes du CDC : le module prédictif (F-20, `Could`) n'est pas réalisé (décision D-17) ; le relais HTTPS est Caddy.

## 2. Choix techniques

| Domaine | Choix | Raison |
|---|---|---|
| Interface | Next.js 16 (App Router, sortie *standalone*), React 19, TypeScript strict, Tailwind 4, composants Radix | Imposé par 3.1 ; accessibilité native des composants Radix |
| Formulaires | React Hook Form + Zod 4 | Mêmes règles que l'API, messages sous chaque champ ; Zod sans génération de code (CSP stricte) |
| Données côté client | TanStack Query 5 | Cache, invalidation ciblée après écriture |
| Graphiques | Recharts 3 | Tableau de bord (F-16) |
| API | FastAPI, Pydantic 2 (modèles stricts) | Imposé ; contrat OpenAPI produit par le code |
| Persistance | SQLAlchemy 2, Alembic, psycopg 3 | Même code pour SQLite et PostgreSQL (NF-10) |
| Sécurité | argon2-cffi (Argon2id), PyJWT, jeton CSRF à double soumission | 3.7 |
| Exploitation | Uvicorn derrière Caddy, Prometheus, Grafana, Alertmanager | 3.8, 3.12 |

## 3. Découpage du code

```
backend/app/
  domain/        règles pures, sans base ni HTTP : scoring.py, regles.py (OCL), etats.py
  db/            modèles SQLAlchemy, session, repositories (requêtes)
  services/      cas d'usage transactionnels : auth, clients, demandes, parametres,
                 portefeuille, audit, notifications, import_idm, migration_donnees, acces
  api/           routeurs FastAPI, schémas Pydantic, dépendances (session, rôles, CSRF)
  core/          configuration, sécurité, journaux JSON, métriques
  cli.py         commandes d'exploitation
frontend/src/
  app/           pages (App Router) : connexion, (app)/clients, demandes, simulation,
                 tableau-de-bord, parametres, utilisateurs, audit
  features/      formulaires et blocs métier ; components/ : composants d'interface
  lib/           client d'API typé (api-types.ts généré), session, formats XAF et dates
  proxy.ts       garde de navigation et en-tête CSP avec nonce
```

Dépendances à sens unique : `api → services → domain`, `services → db`. Le domaine n'importe rien d'autre que la bibliothèque standard ; c'est lui qui est couvert à 100 %.

## 4. Correspondance avec la chaîne IDM

| Élément IDM | Application |
|---|---|
| `AgenceCredit` | table `agence`, `agence_id` dans `client` et `demande_credit` |
| `Client` | table `client` ; l'âge est calculé depuis `date_naissance` |
| `DemandeCredit`, `TypeCredit` | table `demande_credit`, `CHECK` sur `type_credit`, énumération Pydantic |
| 8 contraintes OCL | `domain/regles.py` (un message par règle violée) + `CHECK` et `UNIQUE` en base |
| Helpers ATL `ratioEndettement`, `scoreCredit`, `mensualite`, `tauxEffort`, `decision` | `domain/scoring.py`, mêmes formules, mêmes arrondis, produit itéré |
| Colonnes calculées du modèle relationnel | table `evaluation`, historique immuable versionné |
| `banque_test.credit` / `banque_relationnel.xmi` | jeu de référence importé par `importer-idm` (F-23), Annexe E |

## 5. Modèle de données

Le schéma est **celui de `docs/cdc/schema_reference.sql`** (9 tables) ; un test compare à chaque exécution les tables, colonnes, types, contraintes et index produits par les migrations avec ce fichier.

![Modèle entité-association](../cdc/diagrams/er.png)

| Migration | Contenu |
|---|---|
| 0001 | Les 9 tables, contraintes et index de la référence |
| 0002 | Triggers d'immutabilité de `evaluation` et `journal_audit` (UPDATE, DELETE ; TRUNCATE sur PostgreSQL) |
| 0003 | Version 1 active des paramètres : 60 / 40 / 40 / 10 |

Verrouillage optimiste : colonne `version` de `demande_credit` ; deux soumissions simultanées ne produisent qu'une évaluation (test dédié).

## 6. Comportement

![Machine à états de la demande](../cdc/diagrams/etats.png)

Transitions autorisées (`domain/etats.py`) : `BROUILLON → SOUMISE` (soumission) ; `SOUMISE → EVALUEE` puis `EVALUEE → APPROUVEE | EN_ETUDE | REJETEE` selon la décision automatique, dans la même transaction ; `EN_ETUDE → APPROUVEE | REJETEE | BROUILLON` (décision motivée d'un analyste qui n'est pas le créateur ; `RETOURNEE` renvoie le dossier au conseiller pour correction) ; `REJETEE → EN_ETUDE` (contestation, une seule fois). `ANNULEE` est atteignable depuis `BROUILLON`, `EVALUEE` et `EN_ETUDE` dans le domaine, mais aucun endpoint ni rôle ne la déclenche (question Q-02). Toute autre paire est refusée par 409 (test exhaustif de toutes les paires).

![Séquence de soumission](../cdc/diagrams/seq_demande.png)

Soumission, en une transaction : verrou optimiste → contrôle des règles → lecture des paramètres actifs → calcul → insertion de l'évaluation (entrées et version des règles comprises) → historique de statut → audit → validation. Les notifications (F-19) partent **après** la validation et leur échec n'annule rien.

## 7. API

26 opérations sous `/api/v1`, conformes à `docs/cdc/openapi_cdc.yaml` (vérifié par Schemathesis sur toutes les opérations). Spécification complète : [docs/api/openapi.json](../api/openapi.json) ; Swagger UI sur `/docs` en développement.

| Ressource | Opérations |
|---|---|
| Authentification | `POST auth/login`, `auth/refresh`, `auth/logout` |
| Comptes (ADMIN) | `GET/POST utilisateurs`, `PATCH utilisateurs/{id}` |
| Clients | `GET/POST clients`, `PATCH clients/{id}`, `POST clients/{id}/anonymiser` |
| Demandes | `GET/POST demandes`, `GET/PATCH demandes/{id}`, `POST …/soumettre`, `GET …/evaluations`, `POST …/decision`, `POST …/contester` |
| Simulation | `POST simulations` (aucune écriture) |
| Pilotage | `GET tableau-de-bord`, `GET exports/demandes.csv`, `GET/POST parametres-scoring`, `POST parametres-scoring/{id}/activer`, `GET audit` |
| Exploitation | `GET sante` ; `/metrics` hors API, non publié par Caddy |

Format d'erreur unique : `{"code", "message", "details": [{"champ", "message"}]}`. Codes : 401 non authentifié, 403 rôle ou agence, 404, 409 transition ou conflit, 422 règles, 423 compte verrouillé, 429 trop de tentatives.

## 8. Sécurité

| Menace | Mesure | Preuve |
|---|---|---|
| Vol de mot de passe | Argon2id (m = 46 Mio, t = 1, p = 1, D-18) ; verrouillage 15 min après 5 échecs ; 10 tentatives par minute et par IP ; message identique pour un e-mail inconnu | `test_auth` |
| Vol de session | Jetons JWT dans des cookies `HttpOnly`, `Secure`, `SameSite=Strict` ; accès 15 min, renouvellement 7 jours à usage unique ; révocation à la déconnexion et au changement de mot de passe | `test_auth` |
| CSRF | Jeton à double soumission (`X-CSRF-Token`) sur toute écriture | `test_writes_need_the_csrf_token` |
| Élévation de droits | Rôle et agence contrôlés **côté serveur** sur chaque route ; matrice testée route par route ; créateur ≠ décideur | `test_acces`, CR-08 |
| Injection | Requêtes paramétrées (ORM), modèles stricts, CSV neutralisé contre les formules | `test_csv_neutralizes_formulas` |
| XSS, détournement de cadre | CSP avec nonce, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` | `test_headers_and_single_error_format`, e2e |
| Fuite de données | Journal d'audit sans donnée personnelle (IP hachée) ; journaux sans chaîne de requête ; anonymisation (F-22) | `test_audit_contains_no_personal_data` |
| Falsification | Évaluations et audit immuables en base (triggers) | CR-11 |
| Secrets | Aucun secret dans le dépôt ; `.env` ignoré ; gitleaks en CI et en *pre-commit* | CI |
| Transport | HTTPS seul (Caddy, TLS 1.2+, HSTS) | `infra/caddy/Caddyfile` |

## 9. Qualité et tests

| Niveau | Outil | Résultat au 15/12/2026 |
|---|---|---|
| Unitaires et intégration backend | pytest (SQLite et PostgreSQL 17) | 350 réussis sur SQLite, 354 sur PostgreSQL ; couverture 97,9 %, scoring 100 % |
| Contrat | Schemathesis | Aucune réponse hors contrat |
| Unitaires frontend | Vitest | 56 réussis ; couverture 91,9 % des instructions |
| Bout en bout et accessibilité | Playwright + axe-core | 64/64 sur Chrome, Edge, Firefox, mobile ; 0 violation WCAG 2.1 A/AA |
| Performance | Locust, 50 utilisateurs, volume de 3.14 | 0 erreur ; p95 API ≤ 410 ms ; écrans ≤ 44 ms |
| Sécurité statique | Bandit, pip-audit, npm audit | 0 faille haute ou moyenne ; 0 vulnérabilité connue |

Ce qui n'a pas pu être exécuté sur le poste de développement (Docker, Trivy, ZAP, gitleaks, SonarQube, CI) est listé dans [ECARTS_ET_QUESTIONS.md](../ECARTS_ET_QUESTIONS.md).

## 10. Maquettes réalisées

![Résultat d'une évaluation](../captures/resultat.png)

Les autres écrans sont présentés dans le [guide utilisateur](utilisateur.md).
