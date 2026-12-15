# Rapport d'étape 6 : fonctionnalités Should

1. **Fait** : tableau de bord (répartition, montants, délai moyen), export CSV UTF-8 neutralisé contre les formules, notifications SMTP (référence seule, après validation, sans bloquer la décision), anonymisation, import du jeu IDM (6 clients, 8 demandes). Exigences : F-16, F-17, F-19, F-22, F-23.
2. **Preuves** : `test_cr13_dashboard_matches_control_query`, `test_cr13_csv_export`, `test_notifications.py`, `test_anonymization`, `test_import_then_evaluate` ; e2e CR-13.
3. **Écarts** : aucun envoi SMTP réel (pas de serveur de messagerie) ; testé avec un serveur simulé.
4. **Suite** : étape 7.
