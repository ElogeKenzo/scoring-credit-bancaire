---
title: "Cahier des charges — Application web de prédiction et de scoring de crédit bancaire"
author: "Lissom Eloge Dekenzo Abel — École Nationale Supérieure Polytechnique de Douala (ENSPD)"
date: "Version 1.0 — 04/12/2026"
lang: fr
geometry: "margin=2cm"
fontsize: 10pt
toc: true
toc-depth: 2
header-includes:
  - \usepackage{etoolbox}
  - \AtBeginEnvironment{longtable}{\footnotesize}
  - \usepackage{fvextra}
  - \DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,commandchars=\\\{\},fontsize=\footnotesize}
  - \setlength{\parskip}{3pt}
  - \renewcommand{\arraystretch}{1.15}
  - \pretocmd{\tableofcontents}{\newpage}{}{}
  - \apptocmd{\tableofcontents}{\newpage}{}{}
---

\newpage

# Cahier des charges — Scoring de crédit bancaire

| | |
|--------------------|--------------------------------------------------------------------------------|
| **Projet** | Application web de prédiction et de scoring de crédit bancaire |
| **Version** | 1.0 |
| **Date** | 04/12/2026 |
| **Rédigé par** | Lissom Eloge Dekenzo Abel, étudiant en Génie Logiciel / Data Science (ENSPD), chef de projet et développeur unique |
| **Validé par** | Encadrant pédagogique du département Génie Informatique et Télécommunications, ENSPD — nom, signature et date à renseigner lors de la validation |

## Historique des versions

| Version | Date | Auteur | Modifications |
|------------|-----------------|---------------------|--------------------------------------------------|
| 1.0 | 04/12/2026 | Lissom Eloge Dekenzo Abel | Création du document : cahier des charges complet, aligné sur le mini-projet IDM « Banque Crédit » |

# 1. Présentation du projet

## 1.1 Contexte

Dans une agence bancaire, l'étude d'une demande de crédit repose encore souvent sur des dossiers papier et des tableurs : le conseiller reporte les revenus, les charges et les incidents de paiement du client, calcule à la main la mensualité et le taux d'endettement, puis transmet le dossier à un analyste. Cette pratique entraîne des erreurs de calcul, des décisions hétérogènes d'un conseiller à l'autre, des délais d'attente et, surtout, une **traçabilité faible** : il est difficile de retrouver pourquoi un crédit a été accordé ou refusé, avec quelles règles et sur quelles données.

Le projet naît d'un mini-projet d'Ingénierie des Modèles (IDM) réalisé sur le même thème. Ce mini-projet a formalisé le domaine à travers une chaîne complète :

* un **métamodèle Ecore** `banqueCredit.ecore` (`AgenceCredit`, `Client`, `DemandeCredit`, énumération `TypeCredit`) assorti de **8 contraintes OCL** ;
* un **DSL Xtext** et un modèle d'exemple `banque_test.credit` (6 clients, 8 demandes) ;
* une **transformation ATL** `Credit2Relationnel.atl` qui calcule, par des *helpers*, le ratio d'endettement, le score, la mensualité, le taux d'effort et la décision, et produit un modèle relationnel ;
* un **générateur Acceleo** qui produit le code Java et le script SQL, avec zones protégées.

Le présent cahier des charges décrit l'étape suivante : transformer ce modèle de connaissances en une **application web exploitable**, en conservant exactement les concepts, statuts et règles de scoring établis par l'IDM. Les données utilisées seront **fictives ou anonymisées** ; l'application est un prototype académique conçu selon les pratiques d'un système bancaire.

## 1.2 Objectifs

| Réf. | Objectif | Indicateur mesurable |
|--------|--------------------------------------|------------------------------------------------------|
| O-1 | Automatiser le calcul du scoring d'une demande | Évaluation produite en moins de 2 secondes (95 % des cas) |
| O-2 | Garantir la cohérence avec le modèle IDM | 8 demandes sur 8 du jeu de référence (Annexe E) reproduisent exactement score, mensualité, taux d'effort et décision |
| O-3 | Tracer chaque décision de crédit | 100 % des évaluations et changements de statut historisés et non modifiables, avec la version des règles appliquées |
| O-4 | Centraliser les dossiers dans une base unique | Un seul référentiel (agences, clients, demandes, évaluations) |
| O-5 | Garantir la qualité du code | Couverture des tests ≥ 80 % (≥ 95 % pour le moteur de scoring), aucun défaut bloquant à l'analyse statique |
| O-6 | Réussir la transition SQLite → PostgreSQL | Migration sans perte (comptages et sommes de contrôle identiques) et suite de tests verte sur les deux moteurs |
| O-7 | Offrir une interface simple | Un conseiller formé saisit et soumet une demande en moins de 3 minutes ; score d'utilisabilité SUS ≥ 68 sur 5 testeurs |

## 1.3 Périmètre

**Inclus**

* authentification et gestion des rôles (conseiller, analyste, responsable d'agence, administrateur, auditeur) ;
* gestion des clients et des demandes de crédit (consommation, immobilier, auto) ;
* moteur de scoring à règles versionnées, issu de l'IDM, et simulateur sans enregistrement ;
* cycle de vie complet d'une demande (états décrits en 3.4) et traitement des dossiers « à étudier » ;
* historique d'évaluation immuable, journal d'audit, paramètres de scoring versionnés ;
* tableau de bord, export CSV du portefeuille, notifications par e-mail ;
* module prédictif optionnel (scikit-learn) fonctionnant en **mode ombre** : il fournit une probabilité de défaut à titre indicatif, sans influencer la décision ;
* API REST documentée (OpenAPI), tests automatisés, pipeline CI/CD, déploiement conteneurisé ;
* migration maîtrisée de SQLite vers PostgreSQL.

**Exclu**

* décaissement, remboursement et comptabilité des prêts ;
* téléversement de pièces justificatives et vérification documentaire ;
* application mobile native (l'interface est responsive) ;
* intégration au système d'information bancaire réel (*core banking*), interrogation de centrales de risques externes ;
* décision d'octroi entièrement automatisée sans possibilité d'intervention humaine ;
* scoring sur données réelles de clients.

## 1.4 Parties prenantes

| Rôle | Nom | Responsabilité |
|-------------------|-----------------------------------------|-----------------------------------------|
| Client / maître d'ouvrage | Encadrant pédagogique, département Génie Informatique et Télécommunications, ENSPD | Valide le cahier des charges et les livrables, arbitre les changements de périmètre |
| Chef de projet | Lissom Eloge Dekenzo Abel | Planifie, suit les risques, rend compte à l'encadrant à chaque jalon |
| Équipe de développement | Lissom Eloge Dekenzo Abel (projet individuel) | Analyse, conception, développement full-stack, tests, déploiement, documentation |
| Jury d'évaluation | Enseignants désignés par l'ENSPD | Évalue le projet à la soutenance sur la base des livrables et de la recette |
| Utilisateurs finaux | Conseillers clientèle, analystes crédit, responsables d'agence, administrateur, auditeur d'une agence pilote fictive (« Agence Centrale de Douala ») | Utilisent l'application, participent aux tests d'utilisabilité |

\newpage

# 2. Description des besoins

## 2.1 Utilisateurs et rôles

| Rôle | Description | Droits principaux |
|------------------------|---------------------------|-------------------------------------------------|
| Conseiller clientèle | Reçoit le client, saisit le dossier | Créer et modifier les clients et les demandes de son agence, soumettre, simuler, consulter l'historique, contester un rejet |
| Analyste crédit | Étudie les dossiers « à étudier » | Consulter les dossiers de l'agence, approuver, rejeter ou retourner un dossier avec motif |
| Responsable d'agence | Supervise l'activité | Consulter le portefeuille et le tableau de bord, exporter, traiter les dossiers |
| Administrateur | Exploite l'application | Gérer les utilisateurs, créer et activer les versions de paramètres de scoring |
| Auditeur | Contrôle la conformité | Lecture seule de l'historique d'évaluation et du journal d'audit |

Règle de séparation des tâches : l'utilisateur qui a créé une demande ne peut pas rendre la décision manuelle sur cette même demande.

## 2.2 Besoins fonctionnels

Priorités selon MoSCoW (Must / Should / Could / Won't). Les règles de validité citées reprennent les contraintes OCL du métamodèle.

| ID | Exigence | Priorité | Critère d'acceptation |
|------|-----------------------------------------|------------|-----------------------------------------|
| F-01 | Le système authentifie un utilisateur par e-mail et mot de passe | Must | Connexion valide : accès au tableau de bord ; après 5 échecs consécutifs, compte verrouillé 15 minutes (code 423) |
| F-02 | Le système applique un contrôle d'accès par rôle côté serveur | Must | Chaque endpoint refuse (403) les rôles non autorisés, vérifié par test automatisé |
| F-03 | L'administrateur gère les comptes (création, désactivation, réinitialisation) | Should | Un compte désactivé ne peut plus se connecter ; action journalisée |
| F-04 | Le conseiller crée et modifie un client avec validation des règles `revenuPositif`, `chargesCoherentes`, `ageValide`, `incidentsPositifs` | Must | Revenu > 0, 0 ≤ charges < revenu, âge entre 18 et 75 ans, incidents ≥ 0 ; sinon refus 422 avec un message par règle |
| F-05 | Recherche et pagination de la liste des clients | Must | Recherche par nom ou identifiant ; page de 20 éléments, réponse en moins de 500 ms |
| F-06 | Le conseiller crée une demande (statut `BROUILLON`) avec validation `demandeValide`, `clientMemeAgence`, `referencesUniques` | Must | Montant > 0, durée de 1 à 360 mois, taux ≥ 0, client de la même agence, référence unique par agence ; sinon 422 |
| F-07 | La soumission déclenche l'évaluation automatique : ratio d'endettement, score, mensualité, taux d'effort, décision | Must | Les 8 demandes du jeu de référence (Annexe E) donnent exactement les valeurs attendues |
| F-08 | Le statut est déduit de la décision : `ACCEPTEE` → `APPROUVEE`, `A_ETUDIER` → `EN_ETUDE`, `REFUSEE` → `REJETEE` | Must | Les motifs de la décision sont affichés (seuils franchis) |
| F-09 | Chaque évaluation est conservée dans un historique immuable avec la version des règles et les valeurs d'entrée | Must | Toute tentative de modification ou suppression d'une évaluation est refusée ; la réévaluation ajoute une ligne |
| F-10 | L'analyste approuve, rejette ou retourne un dossier `EN_ETUDE` avec un motif obligatoire | Must | Motif d'au moins 5 caractères ; le créateur de la demande ne peut pas décider (403) |
| F-11 | Le conseiller peut contester un rejet (nouveau passage en `EN_ETUDE`) avec un motif | Should | Un dossier `REJETEE` repasse `EN_ETUDE` une seule fois ; action journalisée |
| F-12 | Simulation d'un score sans enregistrement | Must | Résultat identique à une soumission pour les mêmes données ; aucune écriture en base |
| F-13 | Le cycle de vie d'une demande respecte le diagramme d'états | Must | Toute transition interdite est refusée (409), vérifié par test de chaque couple d'états |
| F-14 | Journal d'audit des actions sensibles, consultable avec filtres | Must | Connexion, création, soumission, décision, changement de paramètres tracés avec acteur, date, entité ; aucune donnée personnelle |
| F-15 | Paramètres de scoring versionnés (seuils 60, 40, 40 et pénalité de 10 points par incident par défaut) | Must | Une nouvelle version n'affecte pas les évaluations passées ; une seule version active |
| F-16 | Tableau de bord : répartition par décision, montants, délai moyen de traitement | Should | Les chiffres correspondent à une requête SQL de contrôle |
| F-17 | Export CSV du portefeuille filtré | Should | Le fichier contient tous les champs filtrés, encodage UTF-8 |
| F-18 | Export Excel (.xlsx) du portefeuille | Could | Identique à l'export CSV |
| F-19 | Notifications par e-mail (dossier `EN_ETUDE`, décision finale) | Should | E-mail envoyé en moins de 1 minute ; aucune donnée sensible dans le message |
| F-20 | Module prédictif (scikit-learn) : probabilité de défaut en mode ombre | Could | Valeur affichée aux analystes uniquement, étiquetée « indicative » ; n'altère jamais la décision |
| F-21 | Rapport de comparaison règles / modèle prédictif | Could | Taux de concordance et AUC publiés dans la documentation |
| F-22 | Anonymisation d'un client (droit à l'effacement) | Should | Les données personnelles sont remplacées ; les évaluations restent exploitables statistiquement |
| F-23 | Import d'un jeu de données issu de la chaîne IDM (`banque_relationnel.xmi` ou `schema.sql`) | Should | Après import, les 6 clients et 8 demandes de référence sont présents |
| F-24 | Impression de la fiche d'évaluation en PDF | Could | La fiche reprend score, décision et motifs |
| F-25 | Gestion des pièces justificatives, paiement, application mobile native, interface avec le *core banking* | Won't | Hors périmètre de cette version |

## 2.3 Besoins non fonctionnels

| ID | Catégorie | Exigence | Mesure |
|--------|---------------------|----------------------------|-------------------------------------------|
| NF-01 | Performance | Temps de réponse des écrans | < 2 secondes pour 95 % des requêtes |
| NF-02 | Performance | Temps de calcul d'une évaluation | < 300 ms côté API, 95 % des cas |
| NF-03 | Disponibilité | Taux de disponibilité | 99 % hors maintenance planifiée |
| NF-04 | Reprise | Continuité d'activité | RTO 4 h, RPO 24 h |
| NF-05 | Sécurité | Authentification et protection des données | Mots de passe hachés (Argon2id), HTTPS obligatoire, aucune vulnérabilité critique à l'audit |
| NF-06 | Compatibilité | Navigateurs et appareils | Chrome, Firefox, Edge dans leurs deux dernières versions majeures ; affichage mobile responsive |
| NF-07 | Utilisabilité | Facilité d'usage | Saisie et soumission d'une demande en moins de 3 minutes ; SUS ≥ 68 |
| NF-08 | Accessibilité | Lisibilité | Contrastes et navigation clavier conformes WCAG 2.1 niveau AA sur les écrans principaux |
| NF-09 | Maintenabilité | Qualité du code | Code versionné sous Git, couverture ≥ 80 %, dette technique < 5 % |
| NF-10 | Portabilité | Changement de base de données | Même code applicatif sur SQLite et PostgreSQL, migrations versionnées |
| NF-11 | Traçabilité | Auditabilité des décisions | Une décision peut être rejouée à l'identique à partir des entrées et de la version de règles enregistrées |
| NF-12 | Localisation | Langue et formats | Interface en français, montants en XAF avec séparateur de milliers, dates au format jj/mm/aaaa |

## 2.4 Contraintes

* **Techniques** : langages JavaScript/TypeScript (frontend) et Python (backend) ; SQLite pour le prototypage puis PostgreSQL pour la production ; conservation des concepts et règles de l'IDM (Annexe F).
* **Légales et réglementaires** : la loi camerounaise n° 2024/017 du 23 décembre 2024 sur la protection des données à caractère personnel s'applique (autorité de contrôle : APDP) ; la loi n° 2010/012 du 21 décembre 2010 sur la cybersécurité et la cybercriminalité fixe le cadre général. Aucune donnée réelle de client n'est traitée avant validation de la conformité (finalité, durée de conservation, droits des personnes, hébergement). L'application d'un établissement réel relèverait en outre de la réglementation bancaire de la zone CEMAC, hors du périmètre de ce prototype.
* **Budgétaires** : ressources personnelles de l'étudiant ; outils gratuits ou open source ; coût d'hébergement limité (section 6).
* **Organisationnelles** : projet individuel, calendrier aligné sur l'année académique de l'ENSPD, jalons validés par l'encadrant, soutenance devant le jury.
* **Éthiques** : le scoring est une aide à la décision ; toute décision défavorable doit être explicable et contestable ; le modèle prédictif n'est jamais décisif.

\newpage

# 3. Spécifications techniques

## 3.1 Stack technique et justification des choix

Les versions ci-dessous sont des cibles majeures ; elles seront figées par fichiers de verrouillage (`package-lock.json`, `requirements.lock`) à l'ouverture du dépôt.

| Couche | Technologie (version) | Justification | Alternatives écartées |
|----------------|----------------------------|----------------------------|----------------------------|
| Frontend | Next.js 15+ (App Router), React 19, TypeScript 5 | Framework React mature, rendu hybride, routage et sécurité des cookies intégrés, typage strict partagé avec le contrat OpenAPI | Vue/Nuxt et Angular (moindre maîtrise, écosystème moins direct pour le contrat OpenAPI) ; React seul avec Vite (pas de rendu serveur ni de routage intégré) |
| UI et formulaires | Tailwind CSS, composants shadcn/ui, React Hook Form + Zod, TanStack Query, Recharts | Interface responsive rapide à produire, validation côté client identique aux règles OCL, cache des requêtes, graphiques du tableau de bord | Bootstrap (rendu plus générique), Redux (inutile avec TanStack Query) |
| Backend / API | Python 3.12, FastAPI 0.115+, Pydantic v2, Uvicorn | API REST asynchrone, validation et documentation OpenAPI automatiques, même langage que le moteur de scoring et les bibliothèques de données | Django REST (plus lourd pour une API pure), Flask (validation et documentation à assembler), Spring Boot ou NestJS (pas de continuité avec la pile scientifique Python) |
| ORM et migrations | SQLAlchemy 2.0, Alembic | Abstraction des dialectes SQLite et PostgreSQL, migrations versionnées, verrouillage optimiste | Django ORM (lié à Django), SQL brut (portabilité et sécurité moindres), Tortoise/SQLModel (moins éprouvés) |
| Base de données — prototypage | SQLite 3 | Fichier unique, zéro installation, tests unitaires et d'intégration très rapides (base en mémoire) | H2 (écosystème Java) |
| Base de données — production | PostgreSQL 17 (pilote psycopg 3) | ACID, concurrence multi-versions, index avancés, JSONB, triggers, sauvegardes et supervision matures | MySQL/MariaDB (moins riche pour les contraintes et le JSON), MongoDB (données fortement relationnelles et transactionnelles) |
| Moteur de scoring | Module Python pur (sans entrée-sortie), paramètres injectés | Fonctions déterministes, miroir exact des *helpers* ATL, testables isolément | Règles en base de données ou en moteur de règles externe (opacité, traçabilité plus difficile) |
| Module prédictif (Could) | pandas, scikit-learn (régression logistique, gradient boosting), joblib | Entraînement et évaluation reproductibles, modèle sérialisé et versionné, mode ombre | Deep learning (pas justifié par le volume), service externe (confidentialité) |
| Authentification | Cookies httpOnly portant des JWT (PyJWT), hachage Argon2id (argon2-cffi), jeton CSRF | Sans état côté serveur, jetons hors de portée de JavaScript, algorithme de hachage résistant au matériel dédié | Sessions serveur (état à partager), jetons dans le `localStorage` (exposés au XSS), BCrypt (acceptable mais moins résistant) |
| Tests | pytest + httpx, Schemathesis, Vitest + React Testing Library, Playwright, Locust, OWASP ZAP | Outils natifs de chaque langage ; Playwright multi-navigateurs en TypeScript ; Locust scriptable en Python | Jest (moins intégré à Vite/Next récents), Cypress (un seul onglet, moins de navigateurs), JMeter (interface lourde) |
| Qualité | Ruff, mypy, ESLint, Prettier, SonarQube Community ou SonarCloud, pre-commit | Contrôle automatique du style, des types et de la dette | Pylint/Black seuls (outillage dispersé) |
| Conteneurs et CI/CD | Docker, Docker Compose, GitHub Actions, Trivy | Environnements reproductibles, pipeline versionné avec le code, analyse des images | Déploiement manuel, Jenkins (maintenance d'un serveur) |
| Exposition | Caddy (TLS automatique) | HTTPS et en-têtes de sécurité simples à configurer | Nginx (configuration TLS manuelle) |
| Supervision | Prometheus, Grafana, journaux JSON structurés (Loki en option) | Standards ouverts, intégration FastAPI directe | ELK (trop gourmand pour un serveur unique) |

## 3.2 Architecture détaillée

L'application suit une architecture **en couches stricte**, déployée en trois niveaux (navigateur, API, base de données), avec séparation nette entre présentation, API métier, moteur de scoring et persistance.

| Couche | Responsabilité | Règle de dépendance |
|-------------------------|--------------------------------------------------|--------------------------|
| Présentation (Next.js) | Écrans, validation de confort, affichage des décisions et motifs | N'appelle que l'API REST |
| API (routeurs FastAPI) | Authentification, contrôle d'accès par rôle, validation Pydantic, format d'erreur unique | Appelle les services |
| Services métier | Cas d'usage : créer, soumettre, évaluer, décider ; machine à états ; transactions | Appelle le domaine et les dépôts |
| Domaine / moteur de scoring | Règles pures : ratio, score, mensualité, taux d'effort, décision ; transitions d'états autorisées | Ne dépend d'aucune autre couche |
| Persistance (dépôts SQLAlchemy) | Accès aux données, migrations, verrouillage optimiste | Seule couche qui connaît le SQL |
| Transverse | Audit, journalisation, notifications, configuration | Appelé par les services |

**Principes bancaires retenus**

1. **Traçabilité des décisions** : une évaluation enregistre la version des paramètres, les valeurs d'entrée figées (revenu, charges, incidents, montant, durée, taux) et les motifs ; elle est immuable. Une décision peut donc être rejouée à l'identique des années plus tard.
2. **Moteur de scoring pur et versionné** : les seuils proviennent de la table `parametre_scoring`, jamais du code.
3. **Audit sans donnée sensible** : le journal référence des identifiants techniques, jamais de noms, revenus ou mots de passe ; l'adresse IP est conservée sous forme hachée.
4. **Gestion des erreurs** : format unique `{code, message, details}`, aucune trace technique exposée, identifiant de corrélation propagé dans les journaux.
5. **Contrôle d'accès** : vérifié côté serveur à chaque requête, y compris l'appartenance à l'agence et la séparation des tâches.
6. **Résilience** : transactions atomiques (la demande, l'évaluation, l'historique de statut et l'audit sont écrits ensemble ou pas du tout), verrouillage optimiste, sauvegardes testées.

![Architecture en composants (Annexe A)](diagrams/composants.png){width=92%}

![Déploiement (Annexe B)](diagrams/deploiement.png){width=92%}

![Séquence d'authentification (Annexe C)](diagrams/seq_auth.png){width=85%}

![Séquence « saisie, soumission et évaluation d'une demande » (Annexe C)](diagrams/seq_demande.png){width=92%}

| Diagramme | Contenu | Référence annexe |
|----------------------|------------------------------------------------------|------------------------|
| Composants | Modules, dépendances, flux | Annexe A (figure 1) |
| Déploiement | Serveurs, conteneurs, réseau, sauvegardes | Annexe B (figure 2) |
| Séquence | Authentification ; saisie, soumission et évaluation d'une demande | Annexe C (figures 3 et 4) |

## 3.3 Interfaces avec d'autres systèmes

| Système externe | Type d'échange | Données échangées |
|-------------------------|----------------------|----------------------------------------------------|
| Service d'e-mail (SMTP) | Envoi sortant, TLS | Notifications de dossier à étudier et de décision (référence du dossier uniquement, sans montant ni donnée personnelle) |
| Chaîne IDM (fichiers) | Import ponctuel (F-23) | `banque_relationnel.xmi` ou `schema.sql` : agences, clients, demandes, résultats de référence |
| Prometheus (pull) | Lecture des métriques | Compteurs et latences techniques, sans donnée métier |
| Stockage externe de sauvegarde | Copie chiffrée quotidienne | Sauvegarde de la base |

## 3.4 Modélisation UML

Les diagrammes reprennent fidèlement les concepts du mini-projet IDM : `AgenceCredit`, `Client`, `DemandeCredit`, `TypeCredit`, la décision automatique (`ACCEPTEE`, `A_ETUDIER`, `REFUSEE`) et les formules des *helpers* ATL. Les attributs `ratioEndettement` et `scoreCredit` du client, `mensualite` et `tauxEffort` de la demande sont ici des opérations du domaine, dont le résultat est figé dans `Evaluation`.

| Diagramme | Objectif | Figure |
|-------------------------------------------|---------------------------------------|------------------|
| Cas d'utilisation | Fonctionnalités par acteur | Figure 5 |
| Classes | Structure du domaine | Figure 6 |
| États-transitions | Cycle de vie d'une demande | Figure 7 |
| Activité | Traitement d'une demande de crédit | Figure 8 |
| Architecture et séquence | Voir 3.2 | Figures 1 à 4 |

![Diagramme de cas d'utilisation](diagrams/uc.png){width=92%}

![Diagramme de classes du domaine](diagrams/classes.png){width=100%}

**Cycle de vie d'une demande.** Les états sont `BROUILLON`, `SOUMISE`, `EVALUEE`, `EN_ETUDE`, `APPROUVEE`, `REJETEE` et `ANNULEE`. `SOUMISE` et `EVALUEE` sont transitoires : la soumission enchaîne le scoring et le changement d'état dans une seule transaction. Les états `APPROUVEE`, `REJETEE` et `ANNULEE` sont finaux, sauf la contestation d'un rejet (F-11).

![Diagramme d'états-transitions de `DemandeCredit`](diagrams/etats.png){width=95%}

**Règles de scoring (issues de l'ATL).** Montants en XAF entiers, arrondi « demi supérieur ».

| Grandeur | Formule |
|----------------------------------|------------------------------------------------------------------|
| Ratio d'endettement | arrondi(100 × charges / revenu) |
| Score de crédit | max(0, 100 − ratio − 10 × incidents) |
| Mensualité (annuités constantes) | P·r·(1+r)ⁿ / ((1+r)ⁿ − 1), avec r = taux annuel / 1200 ; si r = 0 : P / n |
| Taux d'effort | arrondi(100 × (charges + mensualité) / revenu) |
| Décision | `ACCEPTEE` si score ≥ 60 et taux d'effort ≤ 40 ; sinon `A_ETUDIER` si score ≥ 40 ; sinon `REFUSEE` |

![Diagramme d'activité : traitement d'une demande](diagrams/activite.png){width=78%}

## 3.5 Modèle de données détaillé

Le schéma relationnel prolonge celui produit par la transformation ATL (tables `CLIENT` et `DEMANDE`, clé étrangère `clientId`) en ajoutant ce qu'exige une application réelle : agences, utilisateurs, historique d'évaluation, décisions manuelles, paramètres de scoring et audit. Le script complet, **exécuté avec succès sur SQLite** (insertion des 8 demandes de référence et rejet de 9 écritures invalides), figure en Annexe G.

![Modèle logique de données](diagrams/er.png){width=100%}

| Entité | Attributs clés | Contraintes | Volumétrie estimée |
|--------------------|---------------------------------|---------------------------------|-------------|
| `agence` | id, code, nom, ville | `code` unique | 5 lignes (pilote) |
| `utilisateur` | id, agence_id, email, nom, role, mot_de_passe_hash, tentatives_echec, actif | email unique ; rôle parmi 5 valeurs | 60 lignes |
| `client` | id, agence_id, identifiant, nom, date_naissance, revenu_mensuel, charges_mensuelles, incidents_paiement | `revenu_mensuel > 0` ; `0 ≤ charges < revenu` ; `incidents ≥ 0` ; (agence, identifiant) unique ; âge 18–75 contrôlé par le service | 20 000 lignes |
| `demande_credit` | id, agence_id, client_id, reference, type_credit, montant, duree_mois, taux_annuel, statut, version | `montant > 0` ; durée 1–360 ; `taux ≥ 0` ; type et statut énumérés ; (agence, référence) unique ; clé étrangère vers `client` | 40 000 lignes/an |
| `evaluation` | id, demande_id, parametre_id, ratio_endettement_pct, score, mensualite, taux_effort_pct, decision_auto, entrees (JSON), motifs, proba_defaut | score 0–100 ; décision énumérée ; **immuable** (triggers) | 60 000 lignes/an |
| `decision_manuelle` | id, demande_id, analyste_id, decision, motif | motif ≥ 5 caractères ; décision parmi `APPROUVEE`, `REJETEE`, `RETOURNEE` | 15 000 lignes/an |
| `parametre_scoring` | id, version, seuil_score_accept, seuil_score_etude, seuil_taux_effort, penalite_incident, actif | `seuil_score_accept > seuil_score_etude` ; version unique ; une seule version active | < 50 lignes |
| `historique_statut` | id, demande_id, ancien_statut, nouveau_statut, acteur_id | clé étrangère vers `demande_credit` | 150 000 lignes/an |
| `journal_audit` | id, horodatage, acteur_id, action, entite, entite_id, correlation_id, details | **immuable** ; détails sans donnée personnelle | 1,2 million de lignes/an |

**Correspondance des règles OCL.**

| Contrainte OCL du métamodèle | Garantie dans l'application |
|-------------------------------------------|---------------------------------------------------------|
| `revenuPositif`, `chargesCoherentes`, `incidentsPositifs` | Contraintes `CHECK` en base **et** validation Pydantic |
| `demandeValide` (montant, durée ≤ 360, taux ≥ 0) | Contraintes `CHECK` en base **et** validation Pydantic |
| `clientsUniques`, `referencesUniques` | Contraintes `UNIQUE (agence_id, identifiant)` et `UNIQUE (agence_id, reference)` |
| `clientMemeAgence` | Vérification dans le service de création de demande, complétée par un test d'intégration |
| `ageValide` | Vérification dans le service à partir de la date de naissance (une contrainte `CHECK` ne peut pas dépendre de la date courante) |

**Index.** `(agence_id, nom)` sur `client` ; `(agence_id, statut)` et `(client_id)` sur `demande_credit` ; `(demande_id, calcule_le)` sur `evaluation` ; `(horodatage)` sur `journal_audit`.

**Transition SQLite → PostgreSQL.** Elle est conçue dès le départ pour être maîtrisée :

| Étape | Contenu | Critère de passage |
|-----------------------|---------------------------------------------------|--------------------------|
| 1. Prototype SQLite | Développement local, tests unitaires sur base en mémoire, migrations Alembic écrites sans syntaxe propre à un moteur | Sprints 1 à 3 terminés |
| 2. Double compatibilité | Intégration continue exécutant la suite complète sur SQLite **et** sur PostgreSQL (conteneur de service) ; triggers d'immutabilité écrits dans les deux dialectes | Suite verte sur les deux moteurs |
| 3. Migration des données | Gel des écritures, copie table par table par script SQLAlchemy, remise à jour des séquences, comparaison des comptages et des sommes de contrôle | Écarts nuls |
| 4. Bascule | Production sur PostgreSQL ; sauvegarde SQLite conservée 30 jours ; retour arrière documenté | Recette sur PostgreSQL validée |

| Point de vigilance | SQLite (prototype) | PostgreSQL (production) | Traitement |
|-------------------------|------------------|---------------------|------------------------------------|
| Clés auto-incrémentées | `INTEGER PRIMARY KEY` | `GENERATED ALWAYS AS IDENTITY` | Géré par SQLAlchemy |
| Types temporels | Texte ISO 8601 | `TIMESTAMPTZ` | Type SQLAlchemy `DateTime(timezone=True)` |
| JSON | Texte | `JSONB` | Type `JSON` de SQLAlchemy |
| Modification de schéma | `ALTER TABLE` limité | Complet | Mode `batch` d'Alembic |
| Concurrence | Un seul écrivain | Multi-versions (MVCC) | Verrouillage optimiste, tests de concurrence sur PostgreSQL |
| Triggers | `RAISE(ABORT, …)` | Fonction PL/pgSQL | Migration propre à chaque dialecte |
| Sensibilité à la casse | Faible | Stricte | Normalisation des e-mails en minuscules |

## 3.6 Spécification de l'API

Conventions : format JSON, versionnage `/api/v1`, pagination `?page=&size=` (20 par défaut, 100 au maximum), format d'erreur `{code, message, details}`. Une spécification OpenAPI 3 (fichier `openapi_cdc.yaml`, validée par `openapi-spec-validator`) est jointe ; l'implémentation en génère la version définitive et Swagger UI est exposé en environnement de développement.

| Méthode | Endpoint | Description | Accès | Codes de retour |
|--------|-------------------------------------|--------------------|----------------------|-------------|
| POST | `/api/v1/auth/login` | Connexion | Public | 200, 401, 423 |
| POST | `/api/v1/auth/refresh` | Renouvellement du jeton | Authentifié | 200, 401 |
| POST | `/api/v1/auth/logout` | Déconnexion | Authentifié | 204 |
| GET | `/api/v1/clients` | Lister, rechercher | Conseiller, analyste, responsable | 200, 403 |
| POST | `/api/v1/clients` | Créer un client | Conseiller | 201, 409, 422 |
| PATCH | `/api/v1/clients/{id}` | Modifier un client | Conseiller | 200, 403, 404, 422 |
| POST | `/api/v1/clients/{id}/anonymiser` | Anonymiser | Responsable, administrateur | 200, 403, 404 |
| POST | `/api/v1/demandes` | Créer une demande (brouillon) | Conseiller | 201, 403, 422 |
| GET | `/api/v1/demandes` | Lister avec filtres (statut, type, date) | Conseiller, analyste, responsable, auditeur | 200, 403 |
| GET | `/api/v1/demandes/{id}` | Consulter une demande | Selon rôle et agence | 200, 403, 404 |
| POST | `/api/v1/demandes/{id}/soumettre` | Soumettre et évaluer | Conseiller | 200, 403, 404, 409, 422 |
| GET | `/api/v1/demandes/{id}/evaluations` | Historique d'évaluation | Conseiller, analyste, responsable, auditeur | 200, 403, 404 |
| POST | `/api/v1/demandes/{id}/decision` | Décision manuelle | Analyste, responsable | 200, 403, 404, 409, 422 |
| POST | `/api/v1/demandes/{id}/contester` | Contester un rejet | Conseiller | 200, 403, 409 |
| POST | `/api/v1/simulations` | Simuler un score, sans enregistrement | Conseiller | 200, 422 |
| GET, POST | `/api/v1/parametres-scoring` | Lire, créer une version | Administrateur | 200, 201, 403, 422 |
| POST | `/api/v1/parametres-scoring/{id}/activer` | Activer une version | Administrateur | 200, 403, 404 |
| GET | `/api/v1/tableau-de-bord` | Indicateurs | Responsable | 200, 403 |
| GET | `/api/v1/exports/demandes.csv` | Export du portefeuille | Responsable | 200, 403 |
| GET | `/api/v1/audit` | Journal d'audit filtré | Auditeur, administrateur | 200, 403 |
| GET | `/api/v1/sante` | Contrôle de vie (liveness / readiness) | Public | 200, 503 |

Exemple de réponse de `POST /api/v1/demandes/{id}/soumettre` pour la demande D001 de l'Annexe E :

```json
{
  "version_regles": 1,
  "ratio_endettement_pct": 18,
  "score": 82,
  "mensualite": 91829,
  "taux_effort_pct": 33,
  "decision_auto": "ACCEPTEE",
  "statut": "APPROUVEE",
  "motifs": ["Score 82 ≥ 60", "Taux d'effort 33 % ≤ 40 %"]
}
```

## 3.7 Sécurité détaillée

| Domaine | Exigence | Mise en œuvre |
|------------------------|--------------------------------|-------------------------------------------|
| Authentification | Mots de passe robustes, verrouillage après échecs | Longueur ≥ 12, hachage Argon2id, 5 tentatives maximum puis verrouillage de 15 minutes, limitation de débit sur `/auth/login` (10 requêtes par minute et par IP) |
| Sessions | Jetons non accessibles au code client | Cookies `httpOnly`, `Secure`, `SameSite=Strict` ; accès 15 minutes, renouvellement 7 jours avec rotation et révocation à la déconnexion |
| Autorisation | Contrôle d'accès par rôle et par agence | RBAC côté serveur sur chaque route ; filtre systématique par agence ; séparation des tâches (créateur ≠ décideur) |
| OWASP Top 10 | Injection, XSS, CSRF, contrôle d'accès défaillant | ORM et requêtes paramétrées ; échappement natif de React et en-tête CSP ; jeton CSRF sur les écritures ; tests d'accès pour chaque endpoint |
| Validation | Aucune entrée non validée | Schémas Pydantic stricts, limites de taille, énumérations fermées |
| Transport | Chiffrement des échanges | HTTPS, TLS 1.2 minimum, HSTS, CORS restreint à l'origine du frontend |
| En-têtes | Durcissement du navigateur | CSP, `X-Content-Type-Options`, `Referrer-Policy`, `frame-ancestors none` |
| Secrets | Aucun secret dans le code | Variables d'environnement ou secrets Docker ; analyse des dépôts (gitleaks) en CI ; rotation à chaque soupçon de fuite |
| Données au repos | Protection des données stockées | Disque chiffré sur le serveur, sauvegardes chiffrées, mots de passe jamais réversibles |
| Données personnelles | Minimisation, durée de conservation, droits | Pas de téléphone ni de pièce d'identité ; conservation de 5 ans après clôture du dossier (hypothèse à valider avec l'autorité de contrôle) ; anonymisation à la demande (F-22) ; finalité unique : l'étude de crédit |
| Décision automatisée | Intervention humaine, explicabilité | Motifs affichés, contestation (F-11), analyste obligatoire pour les dossiers incertains, modèle prédictif consultatif uniquement |
| Audit | Journalisation fiable | Journal immuable, sans donnée personnelle, IP hachée, horodatage serveur |
| Chaîne logicielle | Dépendances saines | Dependabot, `pip-audit`, `npm audit`, Trivy sur les images ; mise à jour mensuelle |
| Sauvegardes | Fréquence et test de restauration | Quotidienne, chiffrée, copie externe ; restauration testée chaque mois (voir 3.12) |

## 3.8 Environnements et déploiement

| Environnement | Usage | Données | Déploiement |
|-----------------|---------------------|---------------------------------|-----------------------------|
| Développement | Poste du développeur | Fictives (jeu de référence IDM et données générées) | Docker Compose local, SQLite |
| Test / Recette | Validation par l'encadrant | Fictives ou anonymisées | Automatique à chaque fusion sur `develop`, PostgreSQL |
| Production (pilote) | Utilisateurs finaux de démonstration | Fictives (réelles uniquement après validation de conformité) | Manuel validé, depuis `main`, étiquette de version |

**Pipeline CI/CD (GitHub Actions)** : formatage et analyse statique (Ruff, mypy, ESLint, Prettier) → tests unitaires → tests d'intégration sur SQLite et sur PostgreSQL → analyse des secrets et des dépendances → construction des images Docker → analyse Trivy → déploiement (automatique en recette, manuel en production) → vérification `/api/v1/sante`.

Les migrations Alembic sont appliquées au démarrage du conteneur d'API, après sauvegarde en production. Le retour arrière repose sur l'image précédente et la restauration de la sauvegarde.

## 3.9 Stratégie de tests

| Type de test | Outil | Périmètre | Objectif |
|--------------|------------------------------|-------------------------------|--------------------------|
| Unitaires (backend) | pytest | Moteur de scoring, machine à états, validations | Couverture ≥ 80 % global, ≥ 95 % du moteur de scoring |
| Conformité IDM | pytest | Les 8 demandes de référence (Annexe E) et cas limites : taux nul, score plancher à 0, durée 360 mois | 100 % de concordance avec l'ATL |
| Unitaires (frontend) | Vitest, React Testing Library | Composants, formulaires, formatage XAF | Couverture ≥ 70 % |
| Intégration | pytest, httpx, PostgreSQL en conteneur | API + base de données, transactions, verrouillage optimiste, triggers d'immutabilité | Tous les endpoints, sur SQLite et PostgreSQL |
| Contrat d'API | Schemathesis | Respect de la spécification OpenAPI | Aucune réponse hors contrat |
| Bout en bout | Playwright | Parcours critiques : connexion, saisie, soumission, décision d'un analyste, contestation | 100 % des parcours Must verts sur Chrome, Firefox et Edge |
| Performance | Locust | 50 utilisateurs simultanés (le double du pic estimé) | p95 < 500 ms pour l'API, < 2 s pour les écrans |
| Sécurité | OWASP ZAP (baseline), Bandit, gitleaks, pip-audit, npm audit, Trivy | Application complète, dépendances, images | Aucune faille critique ou haute ouverte |
| Accessibilité | axe-core (Playwright) | Écrans principaux | Aucune violation de niveau critique |
| Utilisabilité | Questionnaire SUS | 5 testeurs | Score ≥ 68 |
| Reprise d'activité | Procédure de restauration | Sauvegarde vers environnement vierge | RTO 4 h, RPO 24 h démontrés |
| Recette | Cahier de recette (section 7) | Exigences Must | Procès-verbal signé par l'encadrant |

Responsabilités : le développeur écrit et exécute tous les tests ; l'encadrant joue la recette ; les testeurs SUS sont des camarades volontaires. Les tests s'exécutent à chaque *pull request* ; une couverture insuffisante ou un test en échec bloque la fusion.

## 3.10 Gestion de configuration et workflow Git

* **Dépôt** : dépôt privé GitHub `scoring-credit-bancaire` (monorepo), dont l'URL sera communiquée à l'encadrant dès sa création. Organisation : `/frontend`, `/backend`, `/infra`, `/docs`, `/idm` (modèles et fichiers de la chaîne IDM).
* **Branches** : `main` (production, protégée), `develop` (intégration), `feature/*`, `fix/*`, `release/*` si besoin.
* **Commits** : convention Conventional Commits, par exemple `feat(scoring): calcul de la mensualité par annuités constantes`.
* **Revue de code** : *pull request* obligatoire même en projet individuel ; en l'absence de second relecteur, auto-revue guidée par une liste de contrôle (tests, sécurité, migrations, documentation) et pipeline vert avant fusion ; revue ponctuelle par l'encadrant à chaque jalon.
* **Versionnage** : SemVer (MAJEUR.MINEUR.CORRECTIF), étiquette à chaque livraison, journal des modifications `CHANGELOG.md`.
* **Hygiène** : hooks `pre-commit`, aucun fichier généré ni secret versionné, sauvegarde du dépôt sur un second hébergeur.

## 3.11 Standards de code et qualité

| Élément | Standard | Outil |
|--------------------|----------------------------------------------------|----------------------------|
| Style Python | PEP 8, typage strict | Ruff, mypy |
| Style TypeScript | ESLint (règles Next.js et TypeScript strict) | ESLint |
| Formatage | Automatique | Ruff format, Prettier |
| Analyse statique | Aucun bug bloquant, dette technique < 5 %, duplication < 3 % | SonarQube Community ou SonarCloud |
| Nommage | Anglais pour le code et les identifiants techniques, français pour la documentation, les libellés d'interface et les noms de domaine hérités de l'IDM (`DemandeCredit`, `Client`) | Revue de code |
| Dépendances | Mise à jour et audit des vulnérabilités | Dependabot, pip-audit, npm audit |
| Tests | Nommage explicite, un comportement par test | pytest, Vitest |

## 3.12 Supervision et exploitation

| Domaine | Exigence | Outil / Exemple |
|------------------|----------------------------------------------------|------------------------------|
| Journaux | Format JSON, niveaux définis (DEBUG à CRITICAL), identifiant de corrélation, sans donnée sensible | Journaux de conteneur, Loki en option |
| Monitoring | CPU, mémoire, latence, taux d'erreur, nombre d'évaluations, échecs de connexion | Prometheus, Grafana |
| Alertes | Indisponibilité, taux d'erreur 5xx élevé, espace disque, échec de sauvegarde, rafale d'échecs de connexion | E-mail ou messagerie instantanée |
| Sauvegarde | `pg_dump` quotidien chiffré, copie externe, rétention 30 jours, restauration testée chaque mois | Script planifié |
| Reprise d'activité | RTO : 4 h, RPO : 24 h | Procédure documentée et testée |
| Incidents | Qualification, correction, compte rendu | Registre d'incidents dans `/docs` |

## 3.13 Documentation technique attendue

| Document | Contenu | Format |
|-------------------------------|---------------------------------------------------|------------------|
| README | Présentation, prérequis, lancement rapide | Markdown |
| Guide d'installation | Installation et configuration pas à pas (développement et production) | Markdown / PDF |
| Documentation d'API | Endpoints, exemples de requêtes et de réponses | OpenAPI / Swagger UI |
| Dossier d'architecture et de conception | Diagrammes UML, choix techniques, correspondance avec l'IDM | PDF |
| Guide de migration SQLite → PostgreSQL | Procédure, vérifications, retour arrière | Markdown |
| Guide d'exploitation | Déploiement, supervision, sauvegardes, incidents | PDF |
| Guide utilisateur | Parcours par rôle avec captures d'écran | PDF |
| Règles de scoring | Formules, seuils, version, exemples chiffrés, limites | Markdown |
| Rapport du modèle prédictif (si F-20) | Données, métriques, limites, biais | PDF |

La documentation est écrite au fil des sprints (« documentation comme code » dans le dépôt) et relue avant chaque jalon.

## 3.14 Dimensionnement

Hypothèse de charge : un pilote de 5 agences. Les chiffres sont volontairement généreux par rapport à l'usage réel attendu.

| Paramètre | Valeur estimée | Marge de croissance |
|------------------------|----------------------------------|------------------------------------------|
| Agences | 5 | +2 par an |
| Utilisateurs inscrits | 60 | +20 % par an |
| Utilisateurs simultanés (pic) | 25 | +20 % par an |
| Requêtes par seconde (pic) | 10 | x2 |
| Clients | 20 000 | +5 000 par an |
| Demandes de crédit | 40 000 par an | +20 % par an |
| Évaluations | 60 000 par an | +20 % par an |
| Lignes de journal d'audit | 1,2 million par an | +20 % par an |
| Taille de la base de données | 1 Go la première année (provisionnée : 10 Go) | +1 à 2 Go par an |
| Sauvegardes et exports | 20 Go | +5 Go par an |
| Serveur de production | 2 vCPU, 4 Go de RAM, 80 Go de disque | Montée à 4 vCPU et 8 Go si le pic dépasse 40 utilisateurs |

Le calcul d'une évaluation est de complexité négligeable (quelques opérations arithmétiques et une boucle d'au plus 360 itérations) : le dimensionnement est dominé par la base de données et les journaux, pas par le scoring.

\newpage

# 4. Livrables

| Livrable | Description | Format | Date de livraison |
|---------------------|--------------------------------------------|-------------------|----------------|
| Cahier des charges | Le présent document, version 1.0 | PDF + Markdown | 04/12/2026 |
| Dossier de conception | UML, architecture, modèle de données, maquettes, spécification OpenAPI initiale | PDF | 29/01/2027 |
| Application — version bêta | Parcours Must de bout en bout sur SQLite | Dépôt Git + URL de recette | 02/04/2027 |
| Application — version finale | Code source, images Docker, version déployée sur PostgreSQL | Dépôt Git + URL | 11/06/2027 |
| Jeu de tests | Tests unitaires, d'intégration, API, bout en bout, performance, sécurité | Dépôt Git | 28/05/2027 |
| Procès-verbal de recette | Résultats des cas de recette et anomalies | PDF | 28/05/2027 |
| Documentation utilisateur | Guide d'utilisation par rôle | PDF | 28/05/2027 |
| Documentation d'exploitation | Installation, supervision, sauvegardes, migration SQLite → PostgreSQL | PDF + Markdown | 11/06/2027 |
| Rapport du modèle prédictif | Si F-20 est réalisé : données, métriques, limites | PDF | 11/06/2027 |
| Support de soutenance | Présentation et démonstration | PDF / PPTX | Date fixée par l'ENSPD |

# 5. Planning prévisionnel

Le calendrier est à ajuster à celui de l'année académique de l'ENSPD (périodes d'examens, vacances).

| Phase | Début | Fin | Contenu | Jalon de validation |
|----------------|------------|------------|-----------------------------------|------------------------|
| Analyse et conception | 07/12/2026 | 29/01/2027 | Validation du CDC, UML, modèle de données, maquettes, API, prototype du moteur de scoring validé sur le jeu de référence | Validation du dossier de conception |
| Développement — sprint 1 | 01/02/2027 | 19/02/2027 | Dépôt, intégration continue, authentification, rôles, SQLite | Démonstration de la connexion et du pipeline |
| Développement — sprint 2 | 22/02/2027 | 12/03/2027 | Clients, demandes, validations issues de l'OCL | Démonstration de la saisie |
| Développement — sprint 3 | 15/03/2027 | 02/04/2027 | Moteur de scoring, évaluations, machine à états, historique | **Livraison de la version bêta** |
| Développement — sprint 4 | 05/04/2027 | 30/04/2027 | Décision analyste, audit, paramètres, tableau de bord, export, notifications, double compatibilité PostgreSQL ; module prédictif (Could) si le temps le permet | Fin de développement |
| Tests et recette | 03/05/2027 | 28/05/2027 | Performance, sécurité, utilisabilité, recette, corrections | PV de recette |
| Déploiement | 31/05/2027 | 11/06/2027 | Migration des données vers PostgreSQL, mise en production du pilote, documentation finale, préparation de la soutenance | Mise en production |

# 6. Budget et ressources

Le coût d'un projet individuel étudiant est essentiellement une charge de travail ; elle est valorisée à titre indicatif au tarif d'un développeur junior (15 000 XAF par jour).

| Poste | Quantité | Coût unitaire (XAF) | Total (XAF) |
|-----------------------------------------------|------------------|--------------------------|----------|
| Charge de développement : analyse et conception | 20 jours/homme | 15 000 | 300 000 |
| Charge de développement : réalisation | 45 jours/homme | 15 000 | 675 000 |
| Charge de développement : tests et recette | 15 jours/homme | 15 000 | 225 000 |
| Charge de développement : déploiement et documentation | 10 jours/homme | 15 000 | 150 000 |
| Hébergement (serveur privé virtuel 2 vCPU, 4 Go) | 6 mois | 12 000 | 72 000 |
| Nom de domaine | 1 an | 15 000 | 15 000 |
| Stockage externe de sauvegarde | 6 mois | 3 000 | 18 000 |
| Certificat TLS, dépôt Git, intégration continue, analyse de code, supervision | — | 0 (offres gratuites ou open source) | 0 |
| Aléas (10 % des coûts hors charge de travail) | 1 | 10 500 | 10 500 |
| **Total valorisé** | | | **1 465 500** |
| dont décaissement réel (hors charge de travail) | | | **115 500** |

Ressources matérielles : un poste de développement personnel (Windows ou Linux, Docker, Node.js 22 LTS ou plus, Python 3.12) ; accès Internet ; compte GitHub. Ressources humaines : le développeur (90 jours/homme répartis sur 26 semaines) et l'encadrant (revue à chaque jalon).

# 7. Recette et critères d'acceptation

La recette est jouée par l'encadrant sur l'environnement de recette (PostgreSQL), avec les données de référence de l'Annexe E.

**Critères d'acceptation globaux**

* 100 % des exigences Must fonctionnent conformément à leurs critères d'acceptation ;
* les 8 demandes de référence donnent exactement les résultats de l'Annexe E ;
* aucune anomalie critique ou bloquante ouverte ; anomalies majeures corrigées ou acceptées par écrit ;
* couverture des tests ≥ 80 % (≥ 95 % pour le moteur de scoring), pipeline CI vert ;
* analyse de sécurité sans faille critique ou haute ouverte ;
* performance conforme à NF-01 et NF-02 sous la charge de test ;
* migration SQLite → PostgreSQL démontrée sans perte de données ;
* restauration d'une sauvegarde démontrée dans le délai RTO ;
* documentation livrée et validée (section 3.13).

**Cas de recette principaux**

| Cas | Scénario | Résultat attendu | Exigences |
|-------|----------------------------------------|----------------------------------------|-------------|
| CR-01 | Connexion avec bon mot de passe, puis 5 échecs successifs | Accès accordé ; compte verrouillé 15 minutes au cinquième échec | F-01 |
| CR-02 | Un conseiller tente d'appeler un endpoint réservé à l'administrateur | Refus 403, tentative journalisée | F-02, F-14 |
| CR-03 | Création d'un client avec charges égales au revenu, puis avec 17 ans | Refus 422 avec un message par règle | F-04 |
| CR-04 | Création d'une demande de 999 mois, puis d'une référence déjà utilisée | Refus 422 puis 409 | F-06 |
| CR-05 | Soumission des demandes D001 à D008 | Résultats identiques à l'Annexe E (score, mensualité, taux d'effort, décision) | F-07, F-08 |
| CR-06 | Soumission d'une demande déjà évaluée | Refus 409 ; aucune évaluation en double | F-13 |
| CR-07 | Consultation de l'historique d'une demande réévaluée après changement de paramètres | Deux lignes, chacune avec sa version de règles | F-09, F-15 |
| CR-08 | Un analyste approuve D002 avec motif ; le créateur tente de décider D003 | Statut `APPROUVEE` ; refus 403 pour le créateur | F-10 |
| CR-09 | Contestation du rejet de D005 | La demande repasse `EN_ETUDE` ; seconde contestation refusée | F-11 |
| CR-10 | Simulation avec les données de D001 | Même résultat que la soumission, aucune écriture | F-12 |
| CR-11 | Tentative de modification d'une évaluation ou d'une ligne d'audit en base | Refus par la base de données | F-09, F-14 |
| CR-12 | Création d'une version de paramètres (seuil de score 70) puis activation | Les nouvelles évaluations l'utilisent, les anciennes restent inchangées | F-15 |
| CR-13 | Tableau de bord et export CSV | Chiffres égaux à une requête de contrôle | F-16, F-17 |
| CR-14 | Migration vers PostgreSQL | Comptages et sommes de contrôle identiques | NF-10 |
| CR-15 | Restauration d'une sauvegarde sur un environnement vierge | Application opérationnelle en moins de 4 heures | NF-04 |

La recette est prononcée par un procès-verbal signé de l'encadrant ; les réserves éventuelles sont listées avec leur échéance de levée.

# 8. Risques

| Risque | Probabilité | Impact | Mesure préventive |
|------------------------------------|---------------|--------|----------------------------------------|
| Changement de périmètre en cours de projet | Moyenne | Élevé | Priorités MoSCoW ; toute évolution validée par l'encadrant ; les exigences Could sont les premières sacrifiées |
| Indisponibilité du développeur unique (maladie, examens) | Moyenne | Élevé | Marge dans le planning, documentation continue, dépôt sauvegardé sur un second hébergeur |
| Sous-estimation de la charge de travail | Moyenne | Élevé | Découpage en sprints courts, bêta intermédiaire, périmètre minimal viable défini (exigences Must) |
| Divergence entre les règles de l'IDM et celles de l'application | Faible | Élevé | Jeu de référence (Annexe E) exécuté en test automatique à chaque *commit* ; moteur de scoring unique |
| Difficultés lors de la migration SQLite → PostgreSQL | Moyenne | Moyen | Double compatibilité testée en continu dès le sprint 3 ; migrations portables ; répétition de la migration en recette |
| Absence de données réelles pour le module prédictif | Élevée | Faible | Module classé Could, jeux de données publics ou synthétiques, mode ombre, limites documentées |
| Biais ou mauvaise calibration d'un modèle prédictif | Moyenne | Moyen | Aucune influence sur la décision ; métriques et limites publiées ; revue par l'encadrant |
| Faille de sécurité ou fuite de secrets | Faible | Élevé | OWASP ASVS comme guide, analyse automatique en CI, gitleaks, données fictives uniquement |
| Non-conformité à la protection des données personnelles | Faible | Élevé | Minimisation, anonymisation, aucune donnée réelle avant analyse de conformité (loi n° 2024/017) |
| Vulnérabilité d'une dépendance | Moyenne | Moyen | Dependabot, `pip-audit`, `npm audit`, Trivy, mise à jour mensuelle |
| Dégradation des performances avec la volumétrie | Faible | Moyen | Index définis dès la conception, tests de charge Locust, pagination obligatoire |
| Indisponibilité de l'hébergement ou perte de données | Faible | Élevé | Sauvegardes quotidiennes chiffrées avec copie externe, restauration testée chaque mois, procédure de reprise |
| Ergonomie insuffisante | Moyenne | Moyen | Maquettes validées avant développement, test SUS sur 5 utilisateurs |

# 9. Glossaire

| Terme | Définition |
|-------------------------------|---------------------------------------------------------------------|
| Acceleo | Générateur de code à partir de modèles (Eclipse), utilisé dans le mini-projet IDM |
| Agence de crédit | Entité qui regroupe les clients et les demandes de crédit (`AgenceCredit`) |
| Annuités constantes | Mode de remboursement où la mensualité est identique pendant toute la durée du prêt |
| APDP | Autorité de protection des données à caractère personnel du Cameroun |
| ATL | *ATLAS Transformation Language* : langage de transformation de modèles, utilisé pour calculer le scoring et produire le modèle relationnel |
| Charges mensuelles | Dépenses mensuelles obligatoires du client (loyer, crédits en cours, etc.) |
| CI/CD | Intégration et déploiement continus |
| CSRF | *Cross-Site Request Forgery* : attaque forçant un navigateur authentifié à émettre une requête |
| Décision automatique | Résultat du moteur de scoring : `ACCEPTEE`, `A_ETUDIER` ou `REFUSEE` |
| DSL | *Domain-Specific Language* : langage dédié à un domaine ; ici le langage de description des agences, clients et demandes |
| Ecore | Méta-métamodèle d'EMF, dans lequel est écrit le métamodèle `banqueCredit.ecore` |
| IDM / MDE | Ingénierie des modèles : approche qui place les modèles au centre du développement |
| Incident de paiement | Retard ou défaut de paiement enregistré pour un client |
| JWT | *JSON Web Token* : jeton signé portant l'identité d'un utilisateur |
| Mensualité | Montant à rembourser chaque mois |
| MoSCoW | Méthode de priorisation : Must, Should, Could, Won't |
| Mode ombre | Fonctionnement d'un modèle qui produit un résultat comparé aux règles mais sans influencer la décision |
| MVCC | Contrôle de concurrence multi-versions de PostgreSQL |
| OCL | *Object Constraint Language* : langage de contraintes sur un modèle |
| ORM | *Object-Relational Mapping* : couche faisant correspondre objets et tables |
| OWASP | Organisme publiant les bonnes pratiques de sécurité des applications web |
| PIM / PSM | Modèle indépendant / spécifique d'une plateforme (approche MDA) |
| RBAC | Contrôle d'accès fondé sur les rôles |
| Ratio d'endettement | Part du revenu mensuel consacrée aux charges, en pourcentage |
| RPO / RTO | Perte de données maximale tolérée / durée maximale d'interruption tolérée |
| Score de crédit | Note de 0 à 100 : 100 moins le ratio d'endettement moins 10 points par incident de paiement |
| SUS | *System Usability Scale* : questionnaire d'utilisabilité |
| Taux d'effort | Part du revenu consacrée aux charges **après** octroi du crédit, mensualité comprise |
| Verrouillage optimiste | Technique évitant les écritures concurrentes contradictoires grâce à un numéro de version |
| XAF | Franc CFA (CEMAC) ; monnaie des montants de l'application |
| XMI | Format d'échange de modèles en XML |
| Xtext | Cadre de création de langages textuels (Eclipse) |

\newpage

# 10. Annexes

## Annexe A — Diagramme de composants

Voir la figure 1 (section 3.2).

## Annexe B — Diagramme de déploiement

Voir la figure 2 (section 3.2).

## Annexe C — Diagrammes de séquence

Voir les figures 3 et 4 (section 3.2).

## Annexe D — Diagrammes UML et modèle logique de données

Les diagrammes de cas d'utilisation, de classes, d'états-transitions et d'activité sont présentés en section 3.4 (figures 5 à 8) ; le modèle logique de données en section 3.5 (figure 9).

## Annexe E — Jeu de données et résultats de référence issus de l'IDM

Ces données proviennent de `banque_test.credit`. Les résultats ont été obtenus par la transformation ATL (`banque_relationnel.xmi`) et confirmés par un recalcul indépendant dans le simulateur Java (`SimulateurManuel`). Ils servent de **jeu d'étalonnage** de l'application (tests de conformité et recette CR-05). Seuils par défaut : score ≥ 60 et taux d'effort ≤ 40 pour `ACCEPTEE`, score ≥ 40 pour `A_ETUDIER`.

**Clients** (agence AG001, « Agence Centrale de Douala », montants en XAF)

| Client | Nom | Âge | Revenu mensuel | Charges mensuelles | Incidents | Ratio d'endettement (%) | Score |
|----------|------------|-----|------------|-----------------|---------------|---------------------|--------|
| C001 | Mballa Jean | 35 | 650 000 | 120 000 | 0 | 18 | 82 |
| C002 | Nguemo Aline | 28 | 420 000 | 150 000 | 1 | 36 | 54 |
| C003 | Tchoua Paul | 45 | 1 200 000 | 300 000 | 0 | 25 | 75 |
| C004 | Fotso Marie | 52 | 300 000 | 180 000 | 3 | 60 | 10 |
| C005 | Kamga Eric | 23 | 250 000 | 40 000 | 0 | 16 | 84 |
| C006 | Essomba Claire | 41 | 900 000 | 500 000 | 2 | 56 | 24 |

**Demandes**

| Demande | Client | Type | Montant | Durée (mois) | Taux annuel (%) | Mensualité | Taux d'effort (%) | Décision | Statut final |
|--------|-------|---------------|--------|--------|---------|------------|----------|-----------|-----------|
| D001 | C001 | Consommation | 2 000 000 | 24 | 9,5 | 91 829 | 33 | `ACCEPTEE` | `APPROUVEE` |
| D002 | C001 | Auto | 8 000 000 | 60 | 8,0 | 162 211 | 43 | `A_ETUDIER` | `EN_ETUDE` |
| D003 | C002 | Consommation | 1 500 000 | 18 | 10,0 | 90 086 | 57 | `A_ETUDIER` | `EN_ETUDE` |
| D004 | C003 | Immobilier | 45 000 000 | 240 | 6,5 | 335 508 | 53 | `A_ETUDIER` | `EN_ETUDE` |
| D005 | C004 | Consommation | 1 000 000 | 12 | 12,0 | 88 849 | 90 | `REFUSEE` | `REJETEE` |
| D006 | C005 | Auto | 3 500 000 | 36 | 7,5 | 108 872 | 60 | `A_ETUDIER` | `EN_ETUDE` |
| D007 | C006 | Immobilier | 30 000 000 | 180 | 7,0 | 269 648 | 86 | `REFUSEE` | `REJETEE` |
| D008 | C005 | Consommation | 500 000 | 10 | 0,0 | 50 000 | 36 | `ACCEPTEE` | `APPROUVEE` |

Bilan : 2 demandes acceptées, 4 à étudier, 2 refusées. Le cas D008 (taux nul) vérifie la branche `r = 0` de la mensualité ; D005 et D007 couvrent les scores faibles ; D004 couvre la durée longue (240 mois).

## Annexe F — Correspondance IDM → application web

| Élément du mini-projet IDM | Équivalent dans l'application |
|--------------------------------------------------|--------------------------------------------------|
| `AgenceCredit` (containment des clients et demandes) | Table `agence` ; clés étrangères `agence_id` dans `client` et `demande_credit` |
| `Client` (identifiant, nom, age, revenuMensuel, chargesMensuelles, incidentsPaiement) | Table `client` ; l'âge est calculé à partir de `date_naissance` |
| `DemandeCredit` (reference, typeCredit, montant, dureeMois, tauxAnnuel) et référence `client` | Table `demande_credit` ; clé étrangère `client_id` |
| Énumération `TypeCredit` | `CHECK` sur `type_credit` et énumération Pydantic |
| 8 contraintes OCL | `CHECK`, `UNIQUE`, validations Pydantic et services (tableau de 3.5) |
| Helpers ATL `ratioEndettement`, `scoreCredit`, `mensualite`, `tauxEffort`, `decision` | Fonctions du module de scoring, avec seuils issus de `parametre_scoring` |
| Tables `CLIENT` et `DEMANDE` du modèle relationnel (colonnes `ratioEndettement`, `score`, `mensualite`, `tauxEffort`, `decision`) | Colonnes de `client` et de `evaluation` ; le résultat devient un historique immuable |
| Décision `ACCEPTEE`, `A_ETUDIER`, `REFUSEE` | Colonne `decision_auto` ; statuts `APPROUVEE`, `EN_ETUDE`, `REJETEE` |
| Générateur Acceleo (`schema.sql`) | Point de départ du schéma initial et de l'import F-23 |
| DSL Xtext (`banque_test.credit`) | Format source du jeu de données de référence |
| Zones protégées / séparation `src-gen` et `src` | Séparation du code généré et du code écrit à la main dans `/idm` |

## Annexe G — Schéma SQL de référence (SQLite)

Script `schema_reference.sql`, joint à ce document. Il a été exécuté sur SQLite : les 8 demandes de référence sont insérées et les 9 écritures invalides (revenu négatif, charges égales au revenu, doublon de client, incidents négatifs, durée de 999 mois, doublon de référence, modification d'une évaluation, suppression et modification du journal d'audit) sont rejetées. L'équivalent PostgreSQL sera produit par les migrations Alembic.

```sql
-- Schéma de référence - Scoring de crédit bancaire (dialecte SQLite pour le prototype).
-- En production (PostgreSQL) : INTEGER PRIMARY KEY -> GENERATED ALWAYS AS IDENTITY,
-- TEXT/JSON -> JSONB, BOOLEAN natif, horodatages TIMESTAMPTZ. Les CHECK sont identiques.
PRAGMA foreign_keys = ON;

CREATE TABLE agence (
    id      INTEGER PRIMARY KEY,
    code    TEXT NOT NULL UNIQUE,
    nom     TEXT NOT NULL,
    ville   TEXT
);

CREATE TABLE utilisateur (
    id                  INTEGER PRIMARY KEY,
    agence_id           INTEGER REFERENCES agence(id),
    email               TEXT NOT NULL UNIQUE,
    nom                 TEXT NOT NULL,
    role                TEXT NOT NULL CHECK (role IN ('CONSEILLER','ANALYSTE','RESPONSABLE','ADMIN','AUDITEUR')),
    mot_de_passe_hash   TEXT NOT NULL,
    tentatives_echec    INTEGER NOT NULL DEFAULT 0 CHECK (tentatives_echec >= 0),
    verrouille_jusqua   TEXT,
    actif               INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0,1)),
    cree_le             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE client (
    id                  INTEGER PRIMARY KEY,
    agence_id           INTEGER NOT NULL REFERENCES agence(id),
    identifiant         TEXT NOT NULL,
    nom                 TEXT NOT NULL,
    date_naissance      TEXT NOT NULL,
    revenu_mensuel      INTEGER NOT NULL CHECK (revenu_mensuel > 0),                         -- OCL revenuPositif
    charges_mensuelles  INTEGER NOT NULL CHECK (charges_mensuelles >= 0
                                                AND charges_mensuelles < revenu_mensuel),    -- OCL chargesCoherentes
    incidents_paiement  INTEGER NOT NULL DEFAULT 0 CHECK (incidents_paiement >= 0),          -- OCL incidentsPositifs
    cree_le             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    anonymise_le        TEXT,
    UNIQUE (agence_id, identifiant)                                                          -- OCL clientsUniques
);
CREATE INDEX ix_client_agence_nom ON client(agence_id, nom);

CREATE TABLE parametre_scoring (
    id                  INTEGER PRIMARY KEY,
    version             INTEGER NOT NULL UNIQUE,
    seuil_score_accept  INTEGER NOT NULL DEFAULT 60,
    seuil_score_etude   INTEGER NOT NULL DEFAULT 40,
    seuil_taux_effort   INTEGER NOT NULL DEFAULT 40,
    penalite_incident   INTEGER NOT NULL DEFAULT 10,
    actif               INTEGER NOT NULL DEFAULT 0 CHECK (actif IN (0,1)),
    cree_le             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (seuil_score_accept > seuil_score_etude)
);

CREATE TABLE demande_credit (
    id           INTEGER PRIMARY KEY,
    agence_id    INTEGER NOT NULL REFERENCES agence(id),
    client_id    INTEGER NOT NULL REFERENCES client(id),
    reference    TEXT NOT NULL,
    type_credit  TEXT NOT NULL CHECK (type_credit IN ('CONSOMMATION','IMMOBILIER','AUTO')),
    montant      INTEGER NOT NULL CHECK (montant > 0),                                       -- OCL demandeValide
    duree_mois   INTEGER NOT NULL CHECK (duree_mois > 0 AND duree_mois <= 360),              -- OCL demandeValide
    taux_annuel  REAL NOT NULL CHECK (taux_annuel >= 0),                                     -- OCL demandeValide
    statut       TEXT NOT NULL DEFAULT 'BROUILLON'
                 CHECK (statut IN ('BROUILLON','SOUMISE','EVALUEE','EN_ETUDE','APPROUVEE','REJETEE','ANNULEE')),
    cree_par     INTEGER REFERENCES utilisateur(id),
    cree_le      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    soumise_le   TEXT,
    cloturee_le  TEXT,
    version      INTEGER NOT NULL DEFAULT 1,   -- verrouillage optimiste (accès concurrents)
    UNIQUE (agence_id, reference)                                                            -- OCL referencesUniques
);
CREATE INDEX ix_demande_statut ON demande_credit(agence_id, statut);
CREATE INDEX ix_demande_client ON demande_credit(client_id);

CREATE TABLE evaluation (
    id                    INTEGER PRIMARY KEY,
    demande_id            INTEGER NOT NULL REFERENCES demande_credit(id),
    parametre_id          INTEGER NOT NULL REFERENCES parametre_scoring(id),
    ratio_endettement_pct INTEGER NOT NULL CHECK (ratio_endettement_pct >= 0),
    score                 INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    mensualite            INTEGER NOT NULL CHECK (mensualite > 0),
    taux_effort_pct       INTEGER NOT NULL CHECK (taux_effort_pct >= 0),
    decision_auto         TEXT NOT NULL CHECK (decision_auto IN ('ACCEPTEE','A_ETUDIER','REFUSEE')),
    entrees               TEXT NOT NULL,   -- JSON : valeurs d'entrée figées (revenu, charges, incidents, montant, durée, taux)
    motifs                TEXT,
    proba_defaut          REAL CHECK (proba_defaut BETWEEN 0 AND 1),
    calcule_le            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    calcule_par           INTEGER REFERENCES utilisateur(id)
);
CREATE INDEX ix_evaluation_demande ON evaluation(demande_id, calcule_le);
-- Historique immuable : aucune mise à jour ni suppression d'une évaluation.
CREATE TRIGGER evaluation_immuable_upd BEFORE UPDATE ON evaluation
BEGIN SELECT RAISE(ABORT, 'evaluation immuable'); END;
CREATE TRIGGER evaluation_immuable_del BEFORE DELETE ON evaluation
BEGIN SELECT RAISE(ABORT, 'evaluation immuable'); END;

CREATE TABLE decision_manuelle (
    id             INTEGER PRIMARY KEY,
    demande_id     INTEGER NOT NULL REFERENCES demande_credit(id),
    analyste_id    INTEGER NOT NULL REFERENCES utilisateur(id),
    decision       TEXT NOT NULL CHECK (decision IN ('APPROUVEE','REJETEE','RETOURNEE')),
    motif          TEXT NOT NULL CHECK (length(motif) >= 5),
    decide_le      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE historique_statut (
    id              INTEGER PRIMARY KEY,
    demande_id      INTEGER NOT NULL REFERENCES demande_credit(id),
    ancien_statut   TEXT,
    nouveau_statut  TEXT NOT NULL,
    acteur_id       INTEGER REFERENCES utilisateur(id),
    change_le       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE journal_audit (
    id              INTEGER PRIMARY KEY,
    horodatage      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    acteur_id       INTEGER REFERENCES utilisateur(id),
    action          TEXT NOT NULL,
    entite          TEXT NOT NULL,
    entite_id       INTEGER,
    correlation_id  TEXT,
    details         TEXT            -- JSON sans donnée personnelle ni secret
);
CREATE INDEX ix_audit_date ON journal_audit(horodatage);
CREATE TRIGGER audit_immuable_upd BEFORE UPDATE ON journal_audit
BEGIN SELECT RAISE(ABORT, 'journal immuable'); END;
CREATE TRIGGER audit_immuable_del BEFORE DELETE ON journal_audit
BEGIN SELECT RAISE(ABORT, 'journal immuable'); END;
```

## Annexe H — Spécification OpenAPI

Le fichier `openapi_cdc.yaml` (OpenAPI 3.0.3, validé) décrit le contrat des endpoints principaux : connexion, clients, demandes, soumission, historique d'évaluation, décision manuelle et simulation, avec les schémas de requêtes, de réponses et d'erreurs. La version complète sera générée par FastAPI et publiée sous Swagger UI.

## Annexe I — Maquettes des écrans principaux

![Maquette 1 : Saisie d'une demande de crédit](diagrams/wire.png){width=55%}

![Maquette 2 : Résultat d'évaluation (demande D001)](diagrams/wire2.png){width=55%}
