# Procès-verbal de recette

| | |
|---|---|
| Application | Scoring de crédit bancaire, version 1.0.0 |
| Référence | Cahier des charges v1.0, section 7 |
| Environnement prévu | Recette, PostgreSQL 17, jeu de référence de l'Annexe E |
| Environnement de cette pré-recette | Poste de développement : PostgreSQL 17 portable et SQLite, navigateurs Chrome, Edge, Firefox ; **pas** le serveur de recette |
| Date de pré-recette | 15/12/2026 |
| Statut | **Pré-recette automatisée. Non signé.** La recette officielle est jouée par l'encadrant sur l'environnement de recette. |

## 1. Cas de recette

Colonne « Pré-recette » : résultat des tests automatisés qui rejouent le cas. Colonne « Recette » : à remplir par l'encadrant.

| Cas | Scénario | Résultat attendu | Pré-recette | Recette (encadrant) |
|---|---|---|---|---|
| CR-01 | Connexion valide, puis 5 échecs | Accès ; verrouillage 15 min au 5ᵉ échec | Conforme | ☐ Conforme ☐ Non conforme |
| CR-02 | Conseiller sur un endpoint administrateur | 403, tentative journalisée | Conforme (toutes routes × tous rôles) | ☐ ☐ |
| CR-03 | Client avec charges = revenu, puis 17 ans | 422, un message par règle | Conforme | ☐ ☐ |
| CR-04 | Demande de 999 mois, puis référence existante | 422 puis 409 | Conforme | ☐ ☐ |
| CR-05 | Soumission de D001 à D008 | Résultats de l'Annexe E | Conforme (8/8) | ☐ ☐ |
| CR-06 | Seconde soumission | 409, aucune évaluation en double | Conforme (y compris soumissions simultanées) | ☐ ☐ |
| CR-07 | Historique après changement de paramètres | Deux lignes, chacune avec sa version | Conforme | ☐ ☐ |
| CR-08 | Analyste approuve D002 ; créateur tente D003 | `APPROUVEE` ; 403 | Conforme | ☐ ☐ |
| CR-09 | Contestation du rejet de D005 | `EN_ETUDE` ; seconde refusée | Conforme (motif non conservé, Q-01) | ☐ ☐ |
| CR-10 | Simulation de D001 | Même résultat, aucune écriture | Conforme | ☐ ☐ |
| CR-11 | Modification d'une évaluation ou de l'audit en base | Refus par la base | Conforme (SQLite et PostgreSQL, y compris TRUNCATE) | ☐ ☐ |
| CR-12 | Version de paramètres (seuil 70) puis activation | Nouvelles évaluations seulement | Conforme | ☐ ☐ |
| CR-13 | Tableau de bord et export CSV | Égaux à une requête de contrôle | Conforme | ☐ ☐ |
| CR-14 | Migration vers PostgreSQL | Comptages et empreintes identiques | Conforme | ☐ ☐ |
| CR-15 | Restauration sur environnement vierge | Opérationnelle en moins de 4 h | Conforme en local : restauration en 4 s, données identiques, application opérationnelle (`docs/preuves/restauration.txt`) | ☐ ☐ |

## 2. Critères globaux

| Critère | Constat au 15/12/2026 |
|---|---|
| 100 % des Must conformes | Oui, sur le poste de développement |
| Annexe E exacte | Oui (8/8, plus taux nul, plancher 0, 360 mois) |
| Aucune anomalie critique ou bloquante ouverte | Aucune connue |
| Couverture ≥ 80 % (≥ 95 % scoring) | 97,9 % (scoring 100 %) ; frontend 91,9 % |
| Pipeline CI vert | **Non démontré** : pas de dépôt distant (E-02) |
| Aucune faille critique ou haute | Bandit, pip-audit, npm audit : aucune ; ZAP et Trivy **non exécutés** (E-01, E-07) |
| NF-01 et NF-02 sous charge | Oui en local (p95 API ≤ 410 ms, écrans ≤ 44 ms, évaluation 120 ms) ; à confirmer sur le serveur (E-08) |
| Migration sans perte | Oui (CR-14) |
| Restauration dans le RTO | Démontrée en local ; à rejouer sur le serveur de recette |
| Documentation | Livrée (section 3.13), à valider par l'encadrant |
| SUS ≥ 68 | **Non mesuré** : 5 testeurs requis ([questionnaire](questionnaire-SUS.md)) |

## 3. Anomalies et réserves

| N° | Gravité | Description | Décision |
|---|---|---|---|
| R-01 | Majeure | Le motif de contestation est exigé mais pas conservé (aucune colonne dans le schéma de référence) | Q-01, en attente de l'encadrant |
| R-02 | Mineure | L'état « Annulée » n'est accessible par aucune action | Q-02, en attente |
| R-03 | Mineure | Pas de bouton « Imprimer la fiche » (F-24, `Could`) | Q-03, en attente |

## 4. Signatures

| | Nom | Date | Signature |
|---|---|---|---|
| Encadrant | | | |
| Développeur | | | |

Décision : ☐ Recette prononcée ☐ Prononcée avec réserves ☐ Refusée
