---
title: "Chaîne d'ingénierie dirigée par les modèles — Scoring de crédit dans une banque"
subtitle: "Métamodèle Ecore + OCL · DSL Xtext · Transformation ATL · Générateur Acceleo"
author: "Mini-projet — Ingénierie des Modèles (GLO, ENSPD)"
date: "Décembre 2026"
lang: fr
geometry: margin=2.2cm
fontsize: 10.5pt
---

# 1. Objectif et architecture

Le projet applique la chaîne IDM du cours au thème **prédiction / scoring de crédit** d'une agence bancaire. Un modèle d'agence (clients et demandes de crédit) est écrit **une seule fois** dans un DSL ; il est ensuite transformé en schéma relationnel enrichi du résultat du scoring, puis converti en code Java et en script SQL. Aucune étape n'est réécrite à la main.

```
 banqueCredit.ecore + OCL        (M2 : syntaxe abstraite et contraintes)
          │ conforme à
 banque_test.credit ──Xtext──►  banque_test.xmi          (M1 : modèle métier, PIM)
          │ ATL  Credit2Relationnel.atl
          ▼
 banque_relationnel.xmi          (M1 : tables, colonnes, lignes + scoring, PSM)
          │ Acceleo  generateCredit.mtl
          ▼
 src-gen/ (code généré) + src/ (code manuel)  ──javac──►  simulation
```

| Étape | Projet | Fichier clé |
|---|---|---|
| Métamodèle + OCL | `org.banque.credit.model` | `banqueCredit.ecore`, `banqueCredit.genmodel` |
| DSL | `org.banque.creditdsl` | `CreditDsl.xtext`, `banque_test.credit` |
| Transformation | `org.banque.credit.atl` | `Credit2Relationnel.atl`, `relationnelCredit.ecore` |
| Génération | `org.banque.credit.acceleo`, `org.banque.credit.java` | `generateCredit.mtl`, `src-gen/`, `src/` |

Le thème bancaire est présent à chaque étape : agence, client (revenu, charges, incidents de paiement), demande (type, montant, durée, taux), score, mensualité et décision.

# 2. Métamodèle Ecore et contraintes OCL

Paquetage `banqueCredit`, `nsURI = http://enspd.cm/banquecredit`, `nsPrefix = banqueCredit`.

* **AgenceCredit** (`code`, `nom`) contient (*containment*) `clients : Client [0..*]` et `demandes : DemandeCredit [0..*]`.
* **Client** (`identifiant`, `nom`, `age`, `revenuMensuel`, `chargesMensuelles`, `incidentsPaiement`) ; `agence [1..1]` (opposé du containment) ; `demandes [0..*]` (transitoire, opposée de `DemandeCredit.client`).
* **DemandeCredit** (`reference`, `typeCredit : TypeCredit`, `montant`, `dureeMois`, `tauxAnnuel : EDouble`) ; `client [1..1]` ; `agence [1..1]`.
* **TypeCredit** : `CONSOMMATION`, `IMMOBILIER`, `AUTO`. Montants en francs CFA (XAF), entiers.

Chaque paire de références inverses est déclarée avec `eOpposite` des deux côtés. `banqueCredit.genmodel` couvre toutes les classes et propriétés (package de base `org.banque.credit`).

Huit contraintes OCL sont portées par des annotations Ecore (`.../Ecore/OCL/Pivot`) :

| Classe | Contrainte | Expression OCL |
|---|---|---|
| Client | `revenuPositif` | `self.revenuMensuel > 0` |
| Client | `chargesCoherentes` | `self.chargesMensuelles >= 0 and self.chargesMensuelles < self.revenuMensuel` |
| Client | `ageValide` | `self.age >= 18 and self.age <= 75` |
| Client | `incidentsPositifs` | `self.incidentsPaiement >= 0` |
| DemandeCredit | `demandeValide` | `self.montant > 0 and self.dureeMois > 0 and self.dureeMois <= 360 and self.tauxAnnuel >= 0.0` |
| DemandeCredit | `clientMemeAgence` | `self.client.agence = self.agence` |
| AgenceCredit | `clientsUniques` | `self.clients->isUnique(identifiant)` |
| AgenceCredit | `referencesUniques` | `self.demandes->isUnique(reference)` |

# 3. DSL Xtext

La grammaire **réutilise** le métamodèle existant (`import "http://enspd.cm/banquecredit"`, pas de `generate`) : la syntaxe concrète est donc fidèle par construction. Chaque règle correspond à une classe ; la demande désigne son client par une référence croisée `client=[Client|ID]`. Comme le métamodèle n'a pas d'attribut `name`, `CreditDslNameProvider` utilise `identifiant`, et `CreditDslRuntimeModule` le lie par Guice.

```
agence AG001 "Agence Centrale de Douala" {
    client C001 "Mballa Jean" { age 35  revenu 650000  charges 120000  incidents 0 }
    demande D001 pour C001 { type consommation  montant 2000000  duree 24  taux 9.5 }
}
```

`banque_test.credit` est le **modèle unique** du projet : 6 clients (profils de score de 10 à 84), 8 demandes couvrant les trois types de crédit, dont un taux nul. `CreditToXmi.java` convertit un fichier `.credit` en `.xmi` (parsing Xtext, validation EMF, sérialisation XMI).

# 4. Transformation ATL

`Credit2Relationnel.atl` transforme le modèle métier (PIM) en modèle relationnel (PSM) conforme à `relationnelCredit.ecore` (`Schema`, `Table`, `Column`, `Ligne`, `Cellule`).

**Helpers** (calculs de scoring, écrits en OCL) :

| Helper | Définition |
|---|---|
| `Client.ratioEndettement` | `round(100 × charges / revenu)` |
| `Client.scoreCredit` | `max(0, 100 − ratioEndettement − 10 × incidents)` |
| `DemandeCredit.mensualite` | annuité constante `M = P·r·(1+r)ⁿ / ((1+r)ⁿ − 1)`, `r = taux/1200` (cas `r = 0` : `P/n`) |
| `DemandeCredit.tauxEffort` | `round(100 × (charges + mensualité) / revenu)` |
| `DemandeCredit.decision` | `ACCEPTEE` si score ≥ 60 et taux d'effort ≤ 40 ; sinon `A_ETUDIER` si score ≥ 40 ; sinon `REFUSEE` |
| `numero` (Client, Demande) | rang dans l'agence, utilisé comme clé primaire |

**Règles** : `Agence2Schema` (schéma, tables `CLIENT` et `DEMANDE`, colonnes, clé étrangère `clientId → CLIENT`), `Client2Ligne`, `Demande2Ligne` et la règle appelée `Cellule`. Les lignes sont rattachées aux tables par la résolution implicite de traces (`lignes <- a.clients`) ; les colonnes cibles sont retrouvées par `resolveTemp`.

Résultat sur `banque_test.credit` : 2 demandes acceptées, 4 à étudier, 2 refusées.

# 5. Générateur Acceleo

`generateCredit.mtl` lit `banque_relationnel.xmi` et produit : une classe Java par table (`Client`, `Demande`), `BanqueDonnees` (les lignes du modèle sous forme d'objets) et `sql/schema.sql` (DDL + `INSERT`). La table de correspondance des types est portée par des *queries* (`INTEGER→int`, `REAL→double`, `VARCHAR→String`).

**Séparation généré / manuel.**

* `org.banque.credit.java/src-gen/` : code généré, package `banque.credit.generated`, ne se modifie jamais à la main (hors zone protégée) ;
* `org.banque.credit.java/src/` : code manuel, package `banque.credit.manuel` (`SimulateurManuel`), jamais écrasé.

**Zone protégée.** Chaque classe générée contient `[protected ('methodes')] … [/protected]`. La classe `Client` y porte une méthode écrite à la main, `estProfilSur()`, conservée à chaque régénération et utilisée par le simulateur.

`SimulateurManuel` recalcule indépendamment score, mensualité (avec `Math.pow`) et décision, et les compare à ceux issus d'ATL : la simulation échoue en cas d'écart.

# 6. Exécution

## Dans Eclipse Modeling Tools (EMF, OCL, Xtext, ATL, Acceleo installés)

1. *File ▸ Import ▸ Existing Projects into Workspace* : choisir le dossier racine et cocher les cinq projets.
2. **Modèle** : ouvrir `banqueCredit.genmodel`, *Generate Model Code* (requis par Xtext). Pour valider l'OCL : charger `banque_test.xmi` dans l'éditeur Ecore, *Validate*.
3. **DSL** : créer un projet Xtext `org.banque.creditdsl` (extension `credit`) et y placer les fichiers fournis, puis *Run As ▸ MWE2 Workflow* sur `GenerateCreditDsl.mwe2`. Ouvrir `banque_test.credit` ; exporter en XMI avec `CreditToXmi` (*Run As ▸ Java Application*, arguments : `modeles/banque_test.credit modeles/banque_test.xmi`).
4. **ATL** : *Run Configurations ▸ ATL Transformation* : module `Credit2Relationnel.atl`, métamodèles `banqueCredit` et `relationnelCredit` (chemins workspace), source `banque_test.xmi`, cible `models/banque_relationnel.xmi`.
5. **Acceleo** : *Run As ▸ Launch Acceleo Application* : modèle `banque_relationnel.xmi`, dossier cible `org.banque.credit.java/src-gen`.
6. **Java** : *Run As ▸ Java Application* sur `SimulateurManuel`.

Les fichiers `banque_test.xmi`, `banque_relationnel.xmi` et `src-gen/` sont déjà fournis : on peut donc rejouer n'importe quelle étape isolément.

## Par script (Windows)

```
cd C:\Users\abel kenzo\Projet_IDM_BanqueCredit
python scripts\verif_chaine.py
scripts\compile_et_executer.bat
```

`verif_chaine.py` contrôle : XML bien formés, cohérence du métamodèle (multiplicités, `eOpposite`, containment), évaluation des 8 contraintes OCL sur le modèle et sur six modèles volontairement invalides, fidélité de la grammaire au métamodèle, égalité `banque_test.credit → banque_test.xmi`, application des règles ATL, conformité du modèle relationnel, égalité `src-gen/` avec la sortie du générateur, conservation des zones protégées, compilation `javac -Xlint:all -Werror` et simulation. L'option `--regenerer` reconstruit les fichiers dérivés. Prérequis : Python 3 et un JDK 11 ou plus. Sous Linux/macOS : `scripts/compile_et_executer.sh`.

# 7. Limites techniques

* **Scoring simplifié** : règle à seuils (ratio d'endettement et incidents), sans apprentissage statistique ni données externes (âge, ancienneté, garanties).
* **Valeurs entières** : montants en XAF et mensualités arrondis à l'unité ; les cellules du modèle relationnel sont stockées en chaînes, typées par la colonne.
* **Évaluation OCL** : les contraintes sont déclarées pour Eclipse OCL ; `verif_chaine.py` en évalue un sous-ensemble (comparaisons, `and`/`or`, navigation, `isUnique`) qui couvre les huit contraintes.
* **Contrôle hors Eclipse** : `scripts/outils/idm_chaine.py` reproduit la sémantique du DSL, des règles ATL et des templates pour permettre la vérification en ligne de commande ; il ne remplace pas l'exécution des moteurs Xtext, ATL et Acceleo, dont le résultat doit être identique aux fichiers fournis (c'est ce que montre une comparaison après exécution).
* **Un seul agrégat** : une agence par modèle ; pas de gestion d'historique de remboursement ni de garants.
* **Synchronisation** : modifier à la main un fichier généré en dehors d'une zone protégée est perdu à la régénération (limite classique de l'IDM).
