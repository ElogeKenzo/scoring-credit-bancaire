# Traçabilité des exigences

Statuts : À faire, En cours, Fait (code présent, vérification incomplète), Vérifié (test automatisé qui passe), Bloqué, Hors périmètre, Non réalisé (`Could` écarté, voir D-17).

Abréviations des tests : `b:` = `backend/tests/<fichier>::<test>` (pytest, SQLite **et** PostgreSQL 17) ; `w:` = `frontend/tests/pages.test.tsx` ou `lib.test.ts` (Vitest) ; `e2e:` = `frontend/e2e/*.spec.ts` (Playwright : Chrome, Edge, Firefox, mobile).

## Exigences fonctionnelles

| Exigence | Priorité | Code | Tests | Statut |
|---|---|---|---|---|
| F-01 Authentification | Must | `app/services/auth.py`, `app/core/security.py`, `app/api/routers/auth.py`, `src/app/connexion` | b:test_auth (17 tests, dont `test_cr01_login_then_lock_after_five_failures`, `test_password_is_hashed_with_argon2id`, `test_cookies_are_hardened`, `test_writes_need_the_csrf_token`, `test_refresh_rotates_and_old_token_is_refused`) ; e2e:CR-01 | Vérifié |
| F-02 Contrôle d'accès par rôle | Must | `app/api/deps.py`, `app/services/acces.py`, `src/proxy.ts`, navigation par rôle | b:test_acces (`test_cr02_each_role_on_each_endpoint`, `test_matrix_covers_every_route`, `test_other_agency_is_refused`) ; w:« montre la navigation du rôle » ; e2e:accessibilité par rôle | Vérifié |
| F-03 Gestion des comptes | Should | `app/services/auth.py`, `app/api/routers/utilisateurs.py`, `src/app/(app)/utilisateurs` | b:`test_admin_manages_accounts`, `test_password_reset_closes_open_sessions`, `test_admin_cannot_disable_own_account` ; e2e:F-03 et F-14 | Vérifié |
| F-04 Client et validations | Must | `app/domain/regles.py`, `app/services/clients.py`, `src/features/client-form.tsx` | b:test_regles, `test_cr03_one_message_per_rule`, `test_strict_input` ; w:« affiche les refus de l'API sous les champs » ; e2e:CR-03 | Vérifié |
| F-05 Recherche et pagination | Must | `app/db/repositories.py`, `src/app/(app)/clients` | b:`test_search_and_pagination`, `test_search_is_fast_on_the_planned_volume` ; e2e:CR-03 | Vérifié |
| F-06 Création de demande | Must | `app/services/demandes.py`, `src/app/(app)/demandes/nouvelle` | b:`test_create_draft`, `test_cr04_invalid_duration_then_duplicate`, `test_update_draft` ; w:« crée une seule demande… » ; e2e:CR-04 et CR-05 | Vérifié |
| F-07 Évaluation automatique | Must | `app/domain/scoring.py` | b:test_scoring (`test_annexe_e` D001–D008, taux nul, plancher 0, 360 mois), `test_cr05_reference_demandes` | Vérifié |
| F-08 Statut déduit et motifs | Must | `app/domain/scoring.py`, `app/domain/etats.py` | b:`test_reasons`, `test_decision_thresholds`, `test_exact_answer_of_section_3_6` ; w:« affiche le résultat de D001 » | Vérifié |
| F-09 Historique immuable | Must | migrations 0001–0003 (triggers), `app/services/demandes.py` | b:`test_cr11_history_is_immutable`, `test_truncate_is_rejected`, `test_cr07_history_keeps_each_rules_version` | Vérifié |
| F-10 Décision de l'analyste | Must | `app/services/demandes.py`, `src/features/motif-form.tsx`, `evaluation.tsx` | b:`test_cr08_decision_and_separation_of_duties`, `test_reason_is_mandatory` ; w:« exige un motif », « empêche le créateur de décider » ; e2e:CR-08 | Vérifié |
| F-11 Contestation | Should | idem | b:`test_cr09_contest_once` ; w:« affiche le refus d'une seconde contestation » ; e2e:CR-09 | Vérifié (motif non conservé : Q-01) |
| F-12 Simulation | Must | `app/api/routers/demandes.py`, `src/app/(app)/simulation` | b:`test_cr10_simulation_matches_submission_and_writes_nothing` ; w:« simule sans appeler autre chose » ; e2e:CR-10 | Vérifié |
| F-13 Cycle de vie | Must | `app/domain/etats.py` | b:test_etats (`test_every_pair`), `test_every_action_in_every_state`, `test_cr06_second_submission`, `test_concurrent_submissions_evaluate_once`, `test_optimistic_locking` | Vérifié (« annuler » sans accès : Q-02) |
| F-14 Journal d'audit | Must | `app/services/audit.py`, `src/app/(app)/audit` | b:`test_audit_contains_no_personal_data`, `test_audit_filters`, `test_cr11_history_is_immutable` ; e2e:F-03 et F-14 | Vérifié |
| F-15 Paramètres versionnés | Must | `app/services/parametres.py`, `src/app/(app)/parametres` | b:`test_cr12_new_version_applies_to_new_evaluations_only`, `test_threshold_of_70_from_the_acceptance_case`, `test_thresholds_come_from_parameters`, `test_no_threshold_is_hard_coded` ; e2e:CR-12 | Vérifié |
| F-16 Tableau de bord | Should | `app/services/portefeuille.py`, `src/app/(app)/tableau-de-bord` | b:`test_cr13_dashboard_matches_control_query`, `test_empty_dashboard` ; e2e:CR-13 | Vérifié |
| F-17 Export CSV | Should | idem | b:`test_cr13_csv_export`, `test_csv_neutralizes_formulas` ; w:« garde les filtres… et les applique à l'export » ; e2e:CR-13 | Vérifié |
| F-18 Export Excel | Could | Aucun | Aucun | Non réalisé (D-17) |
| F-19 Notifications | Should | `app/services/notifications.py` | b:test_notifications (4 tests) | Vérifié (envoi réel non testé : aucun serveur SMTP) |
| F-20 Module prédictif | Could | Aucun | Aucun | Non réalisé (D-17) |
| F-21 Rapport de comparaison | Could | Aucun | Aucun | Non réalisé (D-17) |
| F-22 Anonymisation | Should | `app/services/clients.py` | b:`test_anonymization`, `test_anonymized_client_blocks_pending_draft` ; w:« demande confirmation avant d'anonymiser » | Vérifié |
| F-23 Import IDM | Should | `app/services/import_idm.py`, `app/cli.py importer-idm` | b:`test_import_then_evaluate`, `test_broken_import_changes_nothing`, `test_import_needs_existing_agency_and_adviser` | Vérifié |
| F-24 Fiche PDF | Could | Aucun | Aucun | Non réalisé (D-17, Q-03) |
| F-25 Pièces, paiement, mobile, *core banking* | Won't | Aucun | Aucun | Hors périmètre |

## Exigences non fonctionnelles

| Exigence | Code ou moyen | Preuve | Statut |
|---|---|---|---|
| NF-01 Temps des écrans < 2 s (p95) | — | `backend/perf/locustfile.py` (échoue si p95 > 2 s) ; `docs/preuves/charge.txt` : p95 écrans 42–44 ms (HTML seul) | Vérifié en local (pas sur le serveur cible) |
| NF-02 Évaluation < 300 ms (p95) | `app/domain/scoring.py` | `docs/preuves/charge.txt` : soumission p95 120 ms sous 50 utilisateurs | Vérifié en local |
| NF-03 Disponibilité 99 % | `infra/` (redémarrage auto, contrôles de santé, alertes) | Aucune : se mesure en production | Fait |
| NF-04 Reprise RTO 4 h / RPO 24 h | `infra/sauvegarde/*.sh`, alerte `SauvegardeEnRetard` | `docs/preuves/restauration.txt` : sauvegarde chiffrée, restauration vierge en 4 s, 9 tables identiques par empreinte | Fait (démontré localement par exécution scriptée, sans test dans la suite ; à rejouer sur le serveur) |
| NF-05 Sécurité | Argon2id, cookies, CSRF, RBAC, en-têtes, Caddy TLS | b:test_auth, test_acces, `test_headers_and_single_error_format` ; Bandit 0 haute/moyenne ; pip-audit et npm audit : 0 vulnérabilité | Fait (ZAP, Trivy, gitleaks non exécutés : E-01, E-07) |
| NF-06 Compatibilité | — | e2e : 64/64 sur Chrome, Edge, Firefox et mobile | Vérifié |
| NF-07 Utilisabilité (< 3 min, SUS ≥ 68) | Formulaires guidés | `docs/recette/questionnaire-SUS.md` ; mesure humaine requise | À faire (5 testeurs humains) |
| NF-08 Accessibilité WCAG 2.1 AA | — | e2e:accessibilite.spec.ts (axe-core : 0 violation A/AA, clavier) | Vérifié |
| NF-09 Maintenabilité | Ruff, mypy strict, ESLint | couverture backend 97,9 % (scoring 100 %), frontend 91,9 % ; SonarQube non exécuté (E-07) | Fait |
| NF-10 Portabilité | SQLAlchemy, Alembic | suite complète sur SQLite et PostgreSQL 17 ; b:`test_migrations_match_reference_schema`, `test_cr14_migration` | Vérifié |
| NF-11 Rejeu d'une décision | `evaluation.entrees`, version de règles | b:`test_nf11_decision_can_be_replayed` | Vérifié |
| NF-12 Localisation | `src/lib/format.ts`, `libelles.ts` | w:lib.test.ts (XAF, espace insécable, jj/mm/aaaa) | Vérifié |

## Cas de recette

| Cas | Tests automatisés | Statut |
|---|---|---|
| CR-01 | b:`test_cr01_login_then_lock_after_five_failures` ; e2e:CR-01 | Vérifié |
| CR-02 | b:`test_cr02_each_role_on_each_endpoint` | Vérifié |
| CR-03 | b:`test_cr03_one_message_per_rule` ; e2e:CR-03 | Vérifié |
| CR-04 | b:`test_cr04_invalid_duration_then_duplicate` ; e2e:CR-04 et CR-05 | Vérifié |
| CR-05 | b:`test_annexe_e`, `test_cr05_reference_demandes` ; e2e:CR-04 et CR-05 | Vérifié |
| CR-06 | b:`test_cr06_second_submission`, `test_concurrent_submissions_evaluate_once` | Vérifié |
| CR-07 | b:`test_cr07_history_keeps_each_rules_version` | Vérifié |
| CR-08 | b:`test_cr08_decision_and_separation_of_duties` ; e2e:CR-08 | Vérifié |
| CR-09 | b:`test_cr09_contest_once` ; e2e:CR-09 | Vérifié |
| CR-10 | b:`test_cr10_simulation_matches_submission_and_writes_nothing` ; e2e:CR-10 | Vérifié |
| CR-11 | b:`test_cr11_history_is_immutable`, `test_truncate_is_rejected` (PostgreSQL) | Vérifié |
| CR-12 | b:`test_cr12_new_version_applies_to_new_evaluations_only` ; e2e:CR-12 | Vérifié |
| CR-13 | b:`test_cr13_dashboard_matches_control_query`, `test_cr13_csv_export` ; e2e:CR-13 | Vérifié |
| CR-14 | b:`test_cr14_migration` (SQLite → PostgreSQL 17) | Vérifié |
| CR-15 | `infra/sauvegarde/restaurer.sh` ; preuve `docs/preuves/restauration.txt` | Fait (démontré localement, pas de test automatisé dans la suite) |
