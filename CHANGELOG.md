# Journal des modifications

Format [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [Non publié]

### Ajouté
- Page d'accueil de présentation ; une personne déjà connectée va droit à son écran (décision D-19). Son animation peut être arrêtée.
- Choix entre thème clair (par défaut) et thème sombre.
- Fichier `netlify.toml` pour publier l'interface sur Netlify ; l'API et la base restent hébergées ailleurs (décision D-21).

### Modifié
- Nouvelle apparence de tous les écrans, d'après le composant « Orbit Hero » (décision D-20). Aucune règle, aucun droit ni aucun appel à l'API ne change.

## [1.0.0-rc.2] - 2026-12-15

### Corrigé
- Restauration : déchiffrement dans un fichier temporaire privé avant `pg_restore` (la lecture par tube échouait) ; CR-15 démontré.

## [1.0.0-rc.1] - 2026-12-15

Version candidate : toutes les exigences `Must` et `Should` du cahier des charges, vérifiées sur le poste de développement. Recette officielle et déploiement à faire.

### Ajouté
- Authentification (Argon2id, cookies durcis, CSRF, renouvellement à usage unique, verrouillage, limitation de débit) et contrôle d'accès des 5 rôles par agence (F-01, F-02).
- Gestion des comptes (F-03), journal d'audit immuable et sans donnée personnelle (F-14).
- Clients avec les règles OCL, recherche paginée, anonymisation (F-04, F-05, F-22).
- Demandes, soumission et évaluation en une transaction, historique immuable, machine à états, verrouillage optimiste (F-06 à F-09, F-13).
- Moteur de scoring conforme à la chaîne IDM et à l'Annexe E ; paramètres versionnés (F-07, F-15).
- Décision de l'analyste, contestation unique, simulation sans écriture (F-10, F-11, F-12).
- Tableau de bord, export CSV, notifications par e-mail, import du jeu IDM (F-16, F-17, F-19, F-23).
- Interface Next.js accessible (WCAG 2.1 AA), en français, responsive.
- Compatibilité SQLite et PostgreSQL 17, migration des données vérifiée par empreintes (NF-10).
- Images Docker, Compose de développement et de production, Caddy, Prometheus, Grafana, alertes, sauvegarde chiffrée, déploiement, chaîne CI, Dependabot.
- Tests unitaires, d'intégration, de contrat, de bout en bout, d'accessibilité et de charge ; documentation de la section 3.13.

### Non réalisé
- Exigences `Could` F-18, F-20, F-21, F-24 (décision D-17).
