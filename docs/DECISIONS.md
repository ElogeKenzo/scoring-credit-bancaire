# Journal des décisions prises en autonomie

Format : addendum, section 3. Notes de 0 à 5 dans l'ordre (fidélité ×5, sécurité ×4, réversibilité ×3, compatibilité SQLite/PostgreSQL ×3, simplicité ×2), total sur 85.

## Classe B (effet fonctionnel ou technique, réversible)

| N° | Date | Section du CDC | Problème | Options notées | Choix et justification | Réversibilité | À CONFIRMER |
|---|---|---|---|---|---|---|---|
| D-01 | 14/12/2026 | 4 et 5 | Bêta : « parcours Must de bout en bout » ou fin de sprint 3 ? | Imposé par l'addendum | Section 5 : saisie → soumission → évaluation | Totale | oui |
| D-02 | 14/12/2026 | 2.2 (F-03), 3.6 | F-03 demande la gestion des comptes ; aucun endpoint n'est listé | A. `/api/v1/utilisateurs` (GET, POST, PATCH) (5,4,5,5,4)=79 ; B. ligne de commande seule (2,4,5,5,5)=66 | A : F-03 parle d'une action de l'administrateur dans l'application | Un routeur à retirer | oui |
| D-03 | 14/12/2026 | 2.1, 3.4, 3.6 | Le conseiller peut « modifier » une demande et un dossier retourné est « à corriger », mais aucun endpoint de modification n'est listé | A. `PATCH /api/v1/demandes/{id}` limité à `BROUILLON` (5,4,5,5,4)=79 ; B. rien (1,5,5,5,5)=65 | A : sans elle, le retour au conseiller est sans issue | Une route à retirer | oui |
| D-04 | 14/12/2026 | 7 (CR-06), 2.2 (F-13), `openapi_cdc.yaml` | Nouvelle soumission : « idempotente » (OpenAPI) ou 409 (CR-06, F-13) ? | A. 409 (5,5,4,5,5)=82 ; B. rejouer la réponse (2,4,4,5,3)=59 | A : cas de recette explicite, exigence Must | Locale au service | oui |
| D-05 | 14/12/2026 | 7 (CR-07), 3.4 | Comment réévaluer, puisque resoumettre donne 409 ? | A. `EN_ETUDE` → retour → `BROUILLON` → soumission (5,5,5,5,5)=85 ; B. endpoint de réévaluation (2,4,4,5,3)=59 | A : seul chemin du diagramme d'états ; aucun endpoint ajouté | Totale | oui |
| D-06 | 14/12/2026 | 2.2 (F-06), 3.6, 7 (CR-04) | Référence en double : 422 (F-06) ou 409 (CR-04) ? | A. 409 (5,4,5,5,5)=81 ; B. 422 (3,4,5,5,5)=71 | A : cas de recette et prompt ; 422 pour les autres règles de F-06, dont `clientMemeAgence` | Une constante | oui |
| D-07 | 14/12/2026 | 3.7, 3.5 | « Rotation et révocation » des jetons de renouvellement, sans table prévue | A. événements `JETON_*` dans `journal_audit` (identifiant aléatoire `jti`/`sid`) (5,5,4,5,4)=80 ; B. mémoire du processus (3,2,5,5,4)=61 | A : persistant, sans changer le schéma ; un `jti` n'est ni un secret ni une donnée personnelle | Un dépôt à remplacer | oui |
| D-08 | 14/12/2026 | 3.5, Annexe G | `REAL` vaut 8 octets sur SQLite mais 4 sur PostgreSQL ; `INTEGER` vaut 64 bits sur SQLite, 32 sur PostgreSQL | A. `DOUBLE PRECISION` et entiers bornés à 2 147 483 647 par validation (422) (5,4,4,5,5)=78 ; B. `REAL`/`BIGINT` (3,4,4,2,4)=57 | A : même calcul sur les deux moteurs ; borne égale à l'`EInt` du métamodèle | Une migration | oui |
| D-09 | 14/12/2026 | 3.5, Annexe G | `mensualite > 0` en base, mais 1 XAF sur 360 mois à 0 % donne 0 | A. refus 422 à la soumission et à la simulation (5,5,5,5,4)=83 ; B. forcer 1 (1,3,4,5,4)=52 | A : aucune formule modifiée, pas d'erreur 500 | Locale au service | oui |
| D-10 | 14/12/2026 | 2.2 (F-22) | Quelles données remplacer à l'anonymisation ? | A. nom et identifiant remplacés, date de naissance ramenée au 1er janvier, montants conservés (5,4,4,5,5)=78 ; B. tout effacer (2,5,1,2,3)=45 | A : les évaluations « restent exploitables statistiquement » | Une fonction | oui |
| D-11 | 14/12/2026 | 2.2 (F-23), Annexe E | L'IDM donne un âge, la base une date de naissance ; aucun endpoint d'import listé | A. commande `importer-idm`, 1er janvier de (année courante − âge), demandes en `BROUILLON` (5,5,5,5,5)=85 ; B. endpoint d'import (2,3,4,5,3)=55 | A : même convention que `test_schema.py` ; les statuts viennent ensuite du moteur | Totale | oui |
| D-12 | 14/12/2026 | 3.4 (figure 4), 2.2 (F-19) | Notifier `EN_ETUDE` ou `REJETEE` (figure 4), ou toute décision finale (F-19) ? | A. F-19 (5,4,5,5,5)=81 ; B. figure 4 (3,4,5,5,5)=71 | A : analystes de l'agence pour `EN_ETUDE`, créateur du dossier pour la décision finale | Une condition | oui |
| D-13 | 14/12/2026 | 2.1, 3.5 | Portée d'un utilisateur sans agence | A. toutes les agences, réservé à `ADMIN` et `AUDITEUR` (5,4,5,5,5)=81 ; B. aucune donnée (2,5,5,5,5)=70 | A : `agence_id` est facultatif et ces rôles sont transverses | Une condition | oui |
| D-14 | 14/12/2026 | 3.12, 3.6 | Prometheus lit des métriques, aucun endpoint n'est listé | A. `/metrics` hors `/api/v1`, bloqué par Caddy (5,4,5,5,5)=81 ; B. pas de métriques (0,5,5,5,5)=60 | A : exigé par 3.3 et 3.12 | Une route | oui |
| D-15 | 14/12/2026 | 3.7 | Code de réponse de la limitation de débit | A. 429 (5,5,5,5,5)=85 ; B. 423 (2,4,5,5,4)=64 | A : 423 désigne déjà le verrouillage du compte | Une constante | oui |
| D-16 | 14/12/2026 | 3.6 | `PATCH /clients/{id}` sans `GET /clients/{id}` listé | A. modifier depuis la liste, qui renvoie la fiche complète (5,5,5,5,5)=85 ; B. ajouter la route (3,4,4,5,4)=66 | A : rien à ajouter | Totale | non |
| D-17 | 15/12/2026 | 2.2, prompt (ordre Must → Should → Could) | Réaliser les `Could` (F-18, F-20, F-21, F-24) | A. ne pas les réaliser (5,5,5,5,5)=85 ; B. les réaliser (2,3,3,4,3)=58 | A : la règle les réserve au cas où tout est Vérifié et la chaîne CI verte ; la CI n'a jamais tourné (E-02) et NF-04, NF-07 restent ouverts | Totale | non |
| D-18 | 15/12/2026 | 3.7, NF-01 | Coût d'Argon2id : les paramètres par défaut (64 Mio, t=3, p=4) donnaient un p95 de connexion de 1,3 s sous 50 utilisateurs | A. paramètres OWASP « m=46 Mio, t=1, p=1 » (5,5,4,5,5)=81 ; B. garder les défauts (5,2,5,5,5)=74 | A : toujours Argon2id, conforme à la recommandation OWASP, p95 de connexion 410 ms ; les anciens hachages restent vérifiables | Une ligne | **À CONFIRMER** |
| D-19 | 15/12/2026 | 3.9, NF-06, NF-08 | Habillage demandé par le commanditaire d'après la maquette « BankAI » ; le CDC ne prévoit pas de page d'accueil | A. reprendre le style (thème sombre violet, thème clair au choix) et une page d'accueil de pure présentation ; B. copier la maquette telle quelle | A : la maquette annonce des choses fausses ou hors CDC (Random Forest, tarifs, export PDF, statistiques), non reprises. Aucun appel d'API, aucune donnée ni règle ajoutés ; l'exemple affiché est D001 (Annexe E). Polices et icônes servies localement, car la CSP interdit les CDN | Totale | non |
| D-20 | 15/12/2026 | 3.9, NF-06, NF-08 | Second habillage demandé par le commanditaire, d'après le composant « Orbit Hero » (21st.dev) ; il remplace le style violet de D-19 | A. reprendre fond crème, titres Newsreader, boutons noirs en pilule et anneau de cartes en 3D ; B. installer le composant tel quel | A : le composant affiche des textes en anglais, un portrait servi par un site externe (interdit par la CSP) et une fausse preuve sociale (« 50,000+ creators »), non repris. Le score de D001 remplace le portrait. Gris foncés pour le contraste AA, bouton d'arrêt et respect de « mouvement réduit » (WCAG 2.2.2). Le thème clair devient le défaut | Totale | non |


## Classe A (détails d'implémentation)

| N° | Date | Décision |
|---|---|---|
| A-01 | 14/12/2026 | Fichiers du CDC rangés dans `/docs/cdc`, projet IDM dans `/idm`, sans modification (empreintes dans `PROTEGES.sha256`). |
| A-02 | 14/12/2026 | Le frontend relaie `/api` vers l'API en développement : même origine, donc `SameSite=Strict` fonctionne. |
| A-03 | 14/12/2026 | Le verrouillage expiré remet le compteur d'échecs à 0. |
| A-04 | 15/12/2026 | Le tableau de bord, la connexion et la recherche sont mesurés par Locust sur PostgreSQL 17 avec le volume de 3.14 ; l'API est préchauffée avant la mesure. |
| A-05 | 15/12/2026 | Uvicorn tourne avec un seul processus derrière Caddy (`--proxy-headers`) : le limiteur de connexions et les métriques sont en mémoire. |
| A-06 | 15/12/2026 | Sauvegarde chiffrée par GnuPG (AES-256, phrase passée par descripteur), somme SHA-256, copie externe, métrique d'horodatage pour l'alerte. |
| A-07 | 15/12/2026 | `restaurer.sh` déchiffre dans un dossier temporaire privé, effacé à la sortie, et contrôle l'archive avant d'écrire : la lecture par tube a échoué sous Windows. |
| A-08 | 15/12/2026 | Thème clair (par défaut) ou sombre retenu dans un cookie `theme` (valeur `dark` ou `light`, un an, `SameSite=Strict`) : le serveur rend la page dans le bon thème sans script. Ce cookie n'identifie personne. |
