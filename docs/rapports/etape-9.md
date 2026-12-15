# Rapport d'étape 9 : tests, sécurité, performance

1. **Fait** : Playwright (Chrome, Edge, Firefox, mobile), Schemathesis sur toutes les opérations, axe-core, Locust à 50 utilisateurs sur le volume de 3.14, Bandit, pip-audit, npm audit ; procès-verbal de pré-recette ; questionnaire SUS.
2. **Preuves** :
   * backend : 350 réussis (SQLite), 354 (PostgreSQL 17, rejoué au contrôle final), couverture 97,9 %, scoring 100 % ; frontend : 56 réussis, 91,9 % ;
   * e2e : 64/64 au passage du 14/12 ; au contrôle final du 15/12, 63/64 (échec de « écrans accessibles et sans débordement : admin » sous Firefox, joué pendant que la suite PostgreSQL chargeait le poste ; trace écrasée par la relance, cause non établie), puis ce test seul et tout le projet Firefox (16/16) réussis ; 0 violation WCAG 2.1 A/AA ;
   * charge (`docs/preuves/charge.txt`) : 11 333 requêtes, 0 erreur, p95 API ≤ 410 ms (connexion 410, tableau de bord 380), soumission 120 ms, écrans ≤ 44 ms ;
   * Bandit : 0 haute, 0 moyenne, 2 basses (faux positifs : le mot « access » pris pour un mot de passe) ; pip-audit et npm audit : 0 vulnérabilité.
3. **Écarts** : premier passage de charge en échec sur la connexion (p95 1,3 s) : paramètres OWASP d'Argon2id (D-18, **à confirmer**). ZAP, Trivy, gitleaks, SonarQube non exécutés (E-01, E-07). SUS non mesuré (testeurs humains). Charge mesurée sur le poste, pas sur le serveur cible (E-08).
4. **Suite** : étape 10.
