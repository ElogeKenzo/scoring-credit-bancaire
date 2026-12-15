# Rapport d'étape 7 : double compatibilité SQLite / PostgreSQL, infrastructure

1. **Fait** : toute la suite sur SQLite et PostgreSQL 17 ; triggers dans les deux dialectes ; `migrer-donnees` (copie par lots en une transaction, séquences, comptages et empreintes SHA-256) ; CI avec PostgreSQL 17 en conteneur de service ; images, Compose de production, Caddy, Prometheus, alertes, Grafana, scripts de sauvegarde chiffrée et de restauration, script de déploiement ; dépendances verrouillées par empreintes. Exigences : NF-10, NF-03, NF-04 (préparation).
2. **Preuves** : 354 tests réussis sur PostgreSQL 17 ; `test_cr14_migration`, `test_mismatch_cancels_everything` ; YAML et scripts validés (`yaml.safe_load`, `bash -n`) ; `pip-audit -r requirements.lock` : aucune vulnérabilité.
3. **Écarts** : CR-15 d'abord non joué, puis **démontré le 15/12/2026** après votre accord (`docs/preuves/restauration.txt`, correction A-07) ; constat initial : : le seul client PostgreSQL disponible est en version 16 et refuse un serveur 17, et l'extraction d'un client plus récent a été refusée par l'environnement d'exécution (E-06). Images, Compose et CI non exécutés (E-01, E-02).
4. **Suite** : étape 8.
