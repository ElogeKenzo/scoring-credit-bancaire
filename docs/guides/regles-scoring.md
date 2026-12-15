# Règles de scoring

Version des règles : celle de la ligne active de `parametre_scoring` (version 1 à l'installation). Chaque évaluation enregistre la version utilisée, ses entrées et ses résultats : une décision se rejoue à l'identique (NF-11).

Les formules reproduisent les *helpers* de la transformation ATL `Credit2Relationnel.atl` ; le code est dans `backend/app/domain/scoring.py`. **Aucun seuil n'est écrit dans le code** : ils viennent tous de `parametre_scoring` (un test le vérifie).

## 1. Entrées

| Donnée | Origine | Unité |
|---|---|---|
| Revenu mensuel `R` | client | XAF, entier > 0 |
| Charges mensuelles `C` | client | XAF, entier ≥ 0, `C < R` |
| Incidents de paiement `I` | client | entier ≥ 0 |
| Montant `M` | demande | XAF, entier > 0 |
| Durée `n` | demande | mois, 1 à 360 |
| Taux annuel `t` | demande | %, ≥ 0 (aucun maximum dans le CDC) |

## 2. Formules

L'arrondi est **au plus proche, demi vers le haut** : `arrondi(x) = ⌊x + 0,5⌋`.

1. Ratio d'endettement : `ratio = arrondi(100 × C / R)` (%).
2. Score : `score = max(0, 100 − ratio − pénalité × I)`.
3. Mensualité, annuités constantes, `r = t / 1200` :
   * si `r = 0` : `mensualité = arrondi(M / n)` ;
   * sinon : `mensualité = arrondi(M × r × (1 + r)ⁿ / ((1 + r)ⁿ − 1))`, où `(1 + r)ⁿ` est calculé par produit itéré, comme dans l'ATL.
4. Taux d'effort : `taux = arrondi(100 × (C + mensualité) / R)` (%).
5. Décision automatique :
   * `ACCEPTEE` si `score ≥ seuil_score_accept` **et** `taux ≤ seuil_taux_effort` ;
   * sinon `A_ETUDIER` si `score ≥ seuil_score_etude` ;
   * sinon `REFUSEE`.
6. Statut de la demande : `ACCEPTEE` → `APPROUVEE`, `A_ETUDIER` → `EN_ETUDE` (décision d'un analyste), `REFUSEE` → `REJETEE` (contestable une fois).

## 3. Paramètres de la version 1

| Paramètre | Valeur |
|---|---|
| `seuil_score_accept` | 60 |
| `seuil_score_etude` | 40 |
| `seuil_taux_effort` | 40 % |
| `penalite_incident` | 10 points par incident |

Un administrateur crée une nouvelle version depuis l'écran **Paramètres**, puis l'active. Seules les évaluations suivantes l'utilisent ; les anciennes ne changent pas (CR-12).

## 4. Motifs affichés

Chaque résultat est accompagné des comparaisons qui l'expliquent, par exemple pour D002 : « Score 82 ≥ 60 » et « Taux d'effort 43 % > 40 % » (donc à étudier malgré un bon score).

## 5. Exemples chiffrés (Annexe E)

| Demande | R | C | I | M | n | t | Ratio | Score | Mensualité | Taux | Décision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D001 | 650 000 | 120 000 | 0 | 2 000 000 | 24 | 9,5 | 18 | 82 | 91 829 | 33 | ACCEPTEE |
| D002 | 650 000 | 120 000 | 0 | 8 000 000 | 60 | 8,0 | 18 | 82 | 162 211 | 43 | A_ETUDIER |
| D003 | 420 000 | 150 000 | 1 | 1 500 000 | 18 | 10,0 | 36 | 54 | 90 086 | 57 | A_ETUDIER |
| D004 | 1 200 000 | 300 000 | 0 | 45 000 000 | 240 | 6,5 | 25 | 75 | 335 508 | 53 | A_ETUDIER |
| D005 | 300 000 | 180 000 | 3 | 1 000 000 | 12 | 12,0 | 60 | 10 | 88 849 | 90 | REFUSEE |
| D006 | 250 000 | 40 000 | 0 | 3 500 000 | 36 | 7,5 | 16 | 84 | 108 872 | 60 | A_ETUDIER |
| D007 | 900 000 | 500 000 | 2 | 30 000 000 | 180 | 7,0 | 56 | 24 | 269 648 | 86 | REFUSEE |
| D008 | 250 000 | 40 000 | 0 | 500 000 | 10 | 0,0 | 16 | 84 | 50 000 | 36 | ACCEPTEE |

Calcul détaillé de D001 : ratio = arrondi(100 × 120 000 / 650 000) = arrondi(18,46) = 18 ; score = 100 − 18 − 0 = 82 ; r = 9,5 / 1200 = 0,0079167 ; (1 + r)²⁴ = 1,208345 ; mensualité = arrondi(2 000 000 × 0,0079167 × 1,208345 / 0,208345) = arrondi(91 828,99) = 91 829 ; taux = arrondi(100 × 211 829 / 650 000) = arrondi(32,59) = 33 ; 82 ≥ 60 et 33 ≤ 40 : `ACCEPTEE`.

Ces huit cas sont vérifiés à chaque exécution des tests (`test_annexe_e`, `test_cr05_reference_demandes`), ainsi que le taux nul, le score plancher à 0 et la durée de 360 mois.

## 6. Limites

* Le score ne regarde que l'endettement et les incidents déclarés : ni l'ancienneté, ni l'apport, ni les garanties. C'est une aide à la décision ; l'analyste reste décideur pour les dossiers à étudier et les contestations.
* Les incidents sont saisis par le conseiller : leur exactitude n'est pas contrôlée par l'application.
* Pour des taux extrêmes, `(1 + r)ⁿ` peut dépasser la double précision : la mensualité tend alors vers `M × r`, valeur que le code retient (test `test_extreme_rates_do_not_overflow`). Un taux si élevé que le résultat ne tient plus dans les colonnes est refusé (422 `REGLES_NON_RESPECTEES`, règle `resultatHorsBornes`) ; aucun taux réaliste n’atteint ces limites.
* Les seuils de la version 1 sont ceux de la chaîne IDM ; ils n'ont pas été étalonnés sur des données réelles de défaut.
