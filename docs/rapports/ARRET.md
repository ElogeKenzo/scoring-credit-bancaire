# Arrêt prévu — 15/12/2026

**Statut : EN_ATTENTE_UTILISATEUR.** Version candidate `v1.0.0-rc.1` sur `develop`.

## Pourquoi l'arrêt

Tout ce qui peut être fait et vérifié sur le poste de développement l'est. La suite exige des accès, des secrets ou des actions irréversibles que l'agent ne doit ni inventer ni réaliser seul (section 5 du mode autonome) :

| Point | Motif d'arrêt | Ce qu'il faut de vous |
|---|---|---|
| Déploiement en recette puis en production (étapes 4 et 11) | Action sur un serveur réel ; secrets | Un serveur Ubuntu 24.04 (2 vCPU, 4 Go), deux noms DNS, un SMTP, puis `infra/.env` rempli par vous |
| Pipeline CI, *pull requests*, protection de `main` (E-02) | Accès manquant | Un dépôt GitHub privé `scoring-credit-bancaire` et l'autorisation de pousser |
| Docker, Trivy, ZAP, gitleaks (E-01, E-07) | Outil absent | Docker Desktop, ou l'exécution de la CI |
| CR-15, restauration dans le RTO (E-06) | Client PostgreSQL 17 indisponible ici | Docker, ou l'autorisation d'extraire le client PostgreSQL du paquet Python `pixeltable-pgserver` 0.7.2 déjà téléchargé |
| SUS (NF-07) | 5 testeurs humains | Organiser la séance avec `docs/recette/questionnaire-SUS.md` |
| Recette officielle | Signature de l'encadrant | `docs/recette/pv-recette.md` |

## Décisions à confirmer et questions ouvertes

* **D-18 (À CONFIRMER)** : paramètres Argon2id ramenés aux valeurs OWASP (46 Mio, 1 passe, 1 fil) pour tenir NF-01 sous charge.
* **Q-01** : où conserver le motif de contestation ? (aucune colonne dans le schéma de référence)
* **Q-02** : faut-il un endpoint et un rôle pour « annuler » une demande ?
* **Q-03** : faut-il le bouton « Imprimer la fiche » (F-24, `Could`) ?

## Reprise

Après vos réponses : mettre `docs/ETAT.json` à `EN_COURS`, puis reprendre à l'étape 11 (ou à l'étape 8 si vous autorisez les `Could` une fois la CI verte).
