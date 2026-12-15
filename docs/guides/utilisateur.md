# Guide utilisateur

Application de scoring de crédit — version 1.0. Ce guide présente chaque écran par rôle. Les données montrées sont fictives (jeu de référence de l'Annexe E).

## 1. Se connecter

![Écran de connexion](../captures/connexion.png)

1. Ouvrez l'adresse communiquée par votre agence (toujours en `https://`), puis choisissez **Connexion**.
2. Saisissez votre e-mail professionnel et votre mot de passe, puis **Se connecter**.
3. Après 5 erreurs successives, le compte est bloqué 15 minutes. Si vous avez oublié votre mot de passe, demandez à l'administrateur de le réinitialiser.

La session reste ouverte 7 jours au plus. Pour la fermer vous-même, utilisez l'icône de sortie en haut à droite, à côté de votre nom et de votre rôle.

Le bouton rond en forme de soleil ou de lune passe du thème clair au thème sombre. Votre choix est retenu sur cet appareil.

Les montants sont en francs CFA (XAF), avec une espace entre les milliers ; les dates sont au format jj/mm/aaaa.

## 2. Ce que voit chaque rôle

| Rôle | Menus | Peut |
|---|---|---|
| Conseiller clientèle | Demandes, Clients, Simulation | Créer et modifier les clients et les demandes de son agence, soumettre, contester un rejet, simuler |
| Analyste crédit | Demandes, Clients | Consulter les dossiers de son agence, décider des dossiers « En étude » qu'il n'a pas créés |
| Responsable d'agence | Demandes, Clients, Tableau de bord | Comme l'analyste ; tableau de bord et export CSV ; anonymiser un client |
| Administrateur | Utilisateurs, Paramètres de scoring, Journal d'audit | Gérer les comptes et les versions des règles ; anonymiser un client |
| Auditeur | Demandes, Journal d'audit | Tout consulter, sans rien modifier |

## 3. Conseiller clientèle

### 3.1 Trouver ou créer un client

![Liste des clients](../captures/clients.png)

* **Rechercher** : saisissez un nom ou un identifiant, puis **Rechercher**. Les résultats sont paginés.
* **Nouveau client** : identifiant, nom, date de naissance, revenu et charges mensuels, nombre d'incidents de paiement. L'application refuse un client mineur, des charges supérieures ou égales au revenu, ou un identifiant déjà utilisé ; chaque erreur s'affiche sous le champ concerné.
* **Modifier** corrige une fiche. Les évaluations déjà faites ne changent pas.

### 3.2 Saisir une demande

![Nouvelle demande](../captures/nouvelle-demande.png)

1. Menu **Demandes**, **Nouvelle demande**.
2. **Choisir un client**, puis la référence (unique), le type, le montant, la durée (1 à 360 mois) et le taux annuel.
3. **Soumettre et évaluer** : l'évaluation est immédiate. **Enregistrer en brouillon** permet de revenir plus tard ; un brouillon se modifie depuis sa fiche (**Modifier**).

### 3.3 Lire le résultat

![Résultat d'une évaluation](../captures/resultat.png)

La carte **Résultat d'évaluation** donne le score sur 100, la décision automatique, le ratio d'endettement, la mensualité estimée, le taux d'effort après octroi et les **motifs** (chaque seuil comparé à la valeur obtenue). La version des règles utilisée est rappelée en bas. **Historique** liste toutes les évaluations et tous les changements de statut ; rien n'y est jamais effacé.

| Décision automatique | Statut de la demande | Suite |
|---|---|---|
| Acceptée | Approuvée | Dossier clos |
| À étudier | En étude | Un analyste décide |
| Refusée | Rejetée | Le conseiller peut contester une fois |

### 3.4 Contester un rejet

![Contestation](../captures/contestation.png)

Sur une demande rejetée, saisissez un motif (5 caractères au moins), puis **Contester le rejet**. La demande repasse « En étude » pour un analyste. Une seconde contestation est refusée.

### 3.5 Simuler

Menu **Simulation** : mêmes champs qu'une demande, résultat identique à une soumission, mais **rien n'est enregistré**. Utile pour conseiller un client avant de créer son dossier.

## 4. Analyste crédit

### 4.1 Portefeuille

![Liste des demandes](../captures/demandes.png)

Filtrez par statut, client ou période ; les filtres restent dans l'adresse de la page, que l'on peut donc partager avec un collègue.

### 4.2 Décider

![Décision d'un analyste](../captures/decision.png)

Sur une demande « En étude » : saisissez le **motif de la décision** (obligatoire), puis **Approuver**, **Rejeter** ou **Retourner au conseiller** (le dossier redevient un brouillon à corriger et à soumettre de nouveau). Vous ne pouvez pas décider d'un dossier que vous avez créé : la séparation des tâches est contrôlée par le serveur.

## 5. Responsable d'agence

![Tableau de bord](../captures/tableau-de-bord.png)

Le **Tableau de bord** présente les demandes par statut et les décisions automatiques de l'agence. Depuis **Demandes**, **Exporter en CSV** télécharge la liste filtrée (ouvrable dans un tableur). Le responsable décide aussi des dossiers en étude, comme l'analyste.

**Anonymiser** (écran **Clients**) efface définitivement les données personnelles d'un client qui l'a demandé, après confirmation. Les évaluations restent, sans nom.

## 6. Administrateur

### 6.1 Comptes

![Gestion des comptes](../captures/utilisateurs.png)

**Utilisateurs** : créer un compte (e-mail, nom, rôle, agence pour les rôles d'agence, mot de passe initial), désactiver ou réactiver un compte, réinitialiser un mot de passe (les sessions ouvertes de la personne sont fermées). Vous ne pouvez pas désactiver votre propre compte.

### 6.2 Paramètres de scoring

![Paramètres de scoring](../captures/parametres.png)

**Nouvelle version** part des valeurs actives ; modifiez les seuils puis enregistrez. Une version n'est utilisée qu'après **Activer**, confirmé dans une boîte de dialogue. Les évaluations déjà faites gardent leur version.

### 6.3 Journal d'audit

![Journal d'audit](../captures/audit.png)

Toutes les actions sensibles y sont inscrites (connexions, refus d'accès, créations, soumissions, décisions, changements de paramètres), avec la date, l'auteur, l'action et l'objet. Filtrez par action, utilisateur ou période. Le journal ne contient aucune donnée personnelle de client et ne peut pas être modifié.

## 7. Auditeur

L'auditeur consulte les demandes de toutes les agences et le journal d'audit. Aucun bouton de modification ne lui est proposé et le serveur refuse toute écriture.

## 8. Sur téléphone

![Affichage mobile](../captures/mobile.png)

Tous les écrans s'adaptent aux petits écrans ; les tableaux défilent horizontalement dans leur cadre.

## 9. Messages fréquents

| Message | Signification | Que faire |
|---|---|---|
| « E-mail ou mot de passe incorrect. » | Identifiants refusés | Vérifier la saisie ; après 5 essais, attendre 15 minutes |
| « Compte verrouillé. Réessayez dans quelques minutes. » | Trop d'échecs | Attendre 15 minutes ou contacter l'administrateur |
| « La demande a été modifiée entre-temps. Rechargez-la. » | Un collègue a agi sur le même dossier | Recharger la page, puis recommencer |
| « Transition interdite » | L'action ne correspond plus au statut du dossier | Recharger la page |
| Erreur avec un identifiant de corrélation | Incident technique | Transmettre cet identifiant au support |
