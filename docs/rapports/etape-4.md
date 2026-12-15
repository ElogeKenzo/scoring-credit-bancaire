# Rapport d'étape 4 : moteur de scoring, évaluation, machine à états

1. **Fait** : module de scoring pur, paramètres lus dans `parametre_scoring` (v1 60/40/40/10 par migration 0003) ; soumission en une transaction (`SOUMISE` → `EVALUEE` → statut final, `evaluation` immuable avec entrées, version et motifs, historique, audit) ; machine à états de la figure 7 (409) ; verrouillage optimiste ; `POST /simulations` sans écriture. Exigences : F-07, F-08, F-09, F-12, F-13, F-15 (lecture).
2. **Preuves** : `test_annexe_e` et `test_cr05_reference_demandes` (D001–D008 exacts), taux nul, plancher 0, 360 mois ; `test_every_pair` ; CR-06 (dont soumissions simultanées) ; CR-10 ; couverture du moteur 100 %.
3. **Écarts** : la bêta n'a pas été déployée en recette (pas de serveur ; arrêt prévu, voir ARRET.md). L'état `ANNULEE` n'a pas d'accès (Q-02).
4. **Suite** : étape 5.
