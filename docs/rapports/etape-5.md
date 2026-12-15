# Rapport d'étape 5 : décision manuelle, audit, paramètres

1. **Fait** : décision motivée (≥ 5 caractères), créateur ≠ décideur (403), `RETOURNEE` → `BROUILLON` ; contestation unique ; versions de paramètres (création, activation, une seule active) ; `GET /audit` filtré pour auditeur et administrateur, sans donnée personnelle ; écrans correspondants. Exigences : F-10, F-11, F-14, F-15.
2. **Preuves** : CR-07, CR-08, CR-09, CR-11 (y compris `TRUNCATE` sur PostgreSQL), CR-12 ; `test_audit_contains_no_personal_data` ; e2e CR-08, CR-09, CR-12, F-03/F-14.
3. **Écarts** : Q-01 (le motif de contestation n'a pas de colonne : exigé mais non conservé).
4. **Suite** : étape 6.
