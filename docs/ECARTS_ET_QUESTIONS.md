# Écarts et questions

## Questions ouvertes (classe C : non tranchées)

| N° | Section | Problème | Options | Effet en attendant |
|---|---|---|---|---|
| Q-01 | 2.2 (F-11), 3.5, 3.7 | La contestation exige un motif, mais aucune colonne ne peut le recevoir. Un texte libre dans `journal_audit` violerait la règle « sans donnée personnelle ». | a) ajouter une colonne au schéma ; b) accepter le motif dans le journal ; c) ne pas le conserver | Motif exigé et validé, **mais non conservé** : l'analyste ne le voit pas. Le journal note seulement sa longueur. |
| Q-02 | 3.4 (figure 7), 3.6 | Le diagramme d'états prévoit « annuler », mais ni exigence, ni endpoint, ni rôle autorisé. | a) ajouter un endpoint `annuler` ; b) laisser l'état sans accès | Transitions présentes et testées dans le domaine, **inaccessibles** depuis l'API et l'interface. |
| Q-03 | 2.2 (F-24), Annexe I | La maquette 2 montre « Imprimer la fiche », qui relève de F-24 (`Could`). | a) réaliser F-24 ; b) laisser sans bouton | Bouton absent. |

## Écarts d'environnement

| N° | Constat | Conséquence | Ce qu'il faut |
|---|---|---|---|
| E-01 | Docker absent du poste | `docker compose up`, la construction des images, Trivy et OWASP ZAP ne peuvent pas être exécutés ici | Docker Desktop |
| E-02 | **En partie résolu le 15/12/2026** : dépôt privé GitHub `ElogeKenzo/scoring-credit-bancaire` créé par l'utilisateur, branches et étiquettes poussées. Restent sans `gh` : *pull requests*, protection de `main`, environnement `production` (réglages GitHub à faire par l'utilisateur). Constat initial : ni dépôt distant ni outil `gh` | Pipeline GitHub Actions écrit mais jamais exécuté ; pas de *pull request* ni de protection de `main` ; fusions locales `--no-ff` | Dépôt GitHub privé |
| E-03 | Node.js 20 sur le poste, 22 LTS attendu | **Résolu** : Node 22 installé à part (paquet npm), toutes les vérifications locales sous Node 22 | Rien |
| E-04 | Python 3.12 absent | Installé par `uv`, sans toucher au Python du système | Rien |
| E-05 | PostgreSQL absent | Suite jouée sur des binaires PostgreSQL 17 portables, pas sur le conteneur de service | Docker pour l'équivalent exact |

| E-06 | **Résolu le 15/12/2026** (client 18.6 extrait du paquet avec votre accord, CR-15 joué : `docs/preuves/restauration.txt`). Constat initial : aucun client PostgreSQL 17 (`pg_dump`, `pg_restore`, `psql`) n'est utilisable ici : celui disponible est en version 16 et refuse un serveur 17 ; l'extraction d'une version plus récente a été refusée par l'environnement d'exécution | CR-15 (sauvegarde, restauration, RTO) **non démontré** ; scripts écrits et vérifiés syntaxiquement seulement | Docker (image `postgres:17-alpine`) ou un client PostgreSQL 17, puis `infra/sauvegarde/sauvegarder.sh` et `restaurer.sh` |
| E-07 | SonarQube, gitleaks, OWASP ZAP, Trivy et Caddy absents | Dette technique, duplication, secrets dans l'historique, audit dynamique et analyse des images **non mesurés** ; ils tournent dans la CI (sauf SonarQube et ZAP, à brancher sur le serveur de recette) | Dépôt GitHub et Docker |
| E-08 | Mesure de charge sur un poste de 4 cœurs, pas sur le serveur cible (2 vCPU, 4 Go) | p95 à reconfirmer en recette ; marge la plus faible : tableau de bord 380 ms pour 500 ms | Serveur de recette |
| E-09 | Hébergement de démonstration (D-21) : l'API fait confiance à l'adresse IP transmise par tout proxy (`--forwarded-allow-ips='*'`, prévu pour Caddy). Exposée directement sur Internet, elle laisse contourner le limiteur de connexions en changeant l'en-tête `X-Forwarded-For`. À restreindre à l'adresse du proxy de l'hébergeur avant tout usage réel. Le déploiement Netlify n'a pas été exécuté (pas d'accès au compte) ; la prise en charge de `proxy.ts` (Next.js 16) par Netlify n'est pas confirmée par sa documentation. |

## Point connu

La bêta est décrite de deux façons (sections 4 et 5) : voir D-01.
