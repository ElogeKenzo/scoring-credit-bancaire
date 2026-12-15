# Rapport d'étape 2 : authentification, rôles, audit de base

1. **Fait** : `login`, `refresh`, `logout` ; Argon2id ; verrouillage 15 min au 5ᵉ échec (423) ; 10 tentatives/min/IP (429, D-15) ; cookies `HttpOnly`/`Secure`/`SameSite=Strict` ; CSRF à double soumission ; RBAC des 5 rôles avec filtrage par agence ; gestion des comptes (F-03) ; audit des connexions avec IP hachée ; écrans de connexion et de navigation par rôle. Exigences : F-01, F-02, F-03, F-14 (partie), NF-05.
2. **Preuves** : `test_auth.py` (17 tests, dont CR-01), `test_acces.py` (CR-02 : chaque route × chaque rôle, et une vérification que la matrice couvre toutes les routes) ; e2e CR-01.
3. **Écarts** : aucun.
4. **Suite** : étape 3.
