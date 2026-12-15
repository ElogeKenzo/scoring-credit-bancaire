# Guide de migration SQLite → PostgreSQL

La bêta tourne sur SQLite, la version finale sur PostgreSQL 17 (NF-10). Le même code applicatif sert aux deux ; seule la variable `SCORING_DATABASE_URL` change. La copie est vérifiée table par table (CR-14).

## 1. Principe

1. La base PostgreSQL est créée **vide** et amenée au même schéma par Alembic.
2. `python -m app.cli migrer-donnees <url SQLite>` copie toutes les tables dans une **seule transaction**, par lots de 5 000 lignes, dans l'ordre des clés étrangères.
3. Pour chaque table, le nombre de lignes et une empreinte SHA-256 des valeurs (triées par `id`) sont calculés sur la source puis sur la cible. Au moindre écart, la transaction est annulée : la cible reste vide.
4. Les séquences d'identité sont repositionnées après la copie.

La commande refuse : une source qui n'est pas SQLite ou une cible qui n'est pas PostgreSQL ; deux bases à des versions de schéma différentes ; une cible qui contient déjà des données.

Les triggers d'immutabilité (`evaluation`, `journal_audit`) n'empêchent pas la copie : ils refusent `UPDATE`, `DELETE` et `TRUNCATE`, pas `INSERT`.

## 2. Procédure

### 2.1 Préparation (J-1)

* Annoncer une interruption de service (environ 15 minutes pour le volume de la première année).
* Vérifier l'espace disque : deux fois la taille du fichier SQLite.
* Vérifier que les deux environnements sont à la même version applicative (`alembic current`).

### 2.2 Gel et sauvegarde de la source

```bash
docker compose -f infra/docker-compose.yml stop web api        # plus aucune écriture
cp /donnees/scoring.db /donnees/scoring-avant-migration.db
sha256sum /donnees/scoring-avant-migration.db > /donnees/scoring-avant-migration.db.sha256
```

### 2.3 Cible

```bash
docker compose -f infra/docker-compose.prod.yml --env-file infra/.env up -d db
# Schéma, sans démarrer l'API (pas encore de données) :
docker compose -f infra/docker-compose.prod.yml --env-file infra/.env run --rm api alembic upgrade head
```

### 2.4 Copie

```bash
docker compose -f infra/docker-compose.prod.yml --env-file infra/.env run --rm \
    -v /donnees:/source:ro api \
    python -m app.cli migrer-donnees sqlite:////source/scoring-avant-migration.db
```

La commande affiche, pour chaque table, le nombre de lignes et l'empreinte. Conserver cette sortie dans le dossier de recette : c'est la preuve de CR-14.

### 2.5 Vérifications

| Contrôle | Commande ou geste | Attendu |
|---|---|---|
| Comptages et empreintes | Sortie de `migrer-donnees` | Identiques source et cible (sinon la commande échoue) |
| Santé | `curl https://<domaine>/api/v1/sante` | `{"statut": "ok", …}` |
| Connexion | Un compte de chaque rôle | Accès accordé |
| Données de référence | Fiche de D001 à D008 | Résultats de l'Annexe E |
| Historique | Une demande réévaluée | Toutes les évaluations, chacune avec sa version de règles |
| Immutabilité | `UPDATE evaluation SET score = 0` en `psql` | Refus par la base |
| Tableau de bord | Indicateurs | Identiques à ceux d'avant la migration |

Puis démarrer l'ensemble : `docker compose -f infra/docker-compose.prod.yml --env-file infra/.env up -d`, et faire une première sauvegarde (`exec sauvegarde sauvegarder.sh`).

## 3. Retour arrière

La source n'a pas été modifiée. Tant que la nouvelle production n'a reçu aucune écriture :

1. arrêter la pile PostgreSQL ;
2. contrôler `sha256sum -c /donnees/scoring-avant-migration.db.sha256` ;
3. redémarrer la pile SQLite (`docker compose -f infra/docker-compose.yml up -d`).

Si des écritures ont eu lieu sur PostgreSQL, ne pas revenir en arrière sans les reporter : il n'existe pas d'outil de copie dans l'autre sens (la commande le refuse). Ouvrir un incident.

## 4. Preuve automatisée

`backend/tests/test_migration_donnees.py` joue ce scénario à chaque passage de la suite sur PostgreSQL : copie d'une base SQLite peuplée (CR-14), refus de la mauvaise direction, annulation complète sur écart.
