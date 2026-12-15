# Rapport d'étape 3 : clients et demandes

1. **Fait** : clients avec les règles OCL (revenu, charges, âge 18–75 calculé, incidents) en Pydantic, en service et en base, un message par règle ; recherche paginée (20 par défaut, 100 au plus) ; demandes en `BROUILLON` avec `demandeValide`, `clientMemeAgence`, `referencesUniques` ; écrans conformes aux maquettes ; formats XAF et jj/mm/aaaa. Exigences : F-04, F-05, F-06, NF-12.
2. **Preuves** : `test_regles.py`, `test_clients.py` (CR-03, recherche < 500 ms sur 20 000 clients), `test_demandes.py` (CR-04), `test_database_rejects_invalid_rows` (refus par la base) ; e2e CR-03, CR-04.
3. **Écarts** : aucun.
4. **Suite** : étape 4.
