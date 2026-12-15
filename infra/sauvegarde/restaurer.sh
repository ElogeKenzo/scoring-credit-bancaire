#!/usr/bin/env bash
# Restauration sur une base vierge (CR-15) : contrôle d'intégrité, déchiffrement, pg_restore,
# puis comptages. Usage : restaurer.sh <fichier.dump.gpg>
# Variables : PGHOST PGUSER PGDATABASE PGPASSWORD SAUVEGARDE_PHRASE
set -euo pipefail
fichier=${1:?usage : restaurer.sh <fichier.dump.gpg>}
: "${SAUVEGARDE_PHRASE:?phrase de chiffrement absente}"

(cd "$(dirname "$fichier")" && sha256sum -c --quiet "$(basename "$fichier").sha256")
tables=$(psql -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
if [ "$tables" != "0" ]; then
  echo "Refus : la base $PGDATABASE n'est pas vierge ($tables tables)." >&2
  exit 1
fi
# Archive déchiffrée dans un dossier privé, effacée à la sortie : pg_restore lit un fichier
# (lecture par tube non fiable sur toutes les plateformes) et l'archive est contrôlée avant écriture.
umask 077
travail=$(mktemp -d)
trap 'rm -rf "$travail"' EXIT
gpg --batch --quiet --decrypt --passphrase-fd 3 --pinentry-mode loopback \
    -o "$travail/archive.dump" "$fichier" 3<<<"$SAUVEGARDE_PHRASE"
pg_restore --list "$travail/archive.dump" > /dev/null
pg_restore --no-owner --no-privileges --exit-on-error --dbname "$PGDATABASE" "$travail/archive.dump"
psql -c "SELECT 'clients' AS table_, count(*) FROM client
         UNION ALL SELECT 'demandes', count(*) FROM demande_credit
         UNION ALL SELECT 'evaluations', count(*) FROM evaluation
         UNION ALL SELECT 'audit', count(*) FROM journal_audit"
echo "Restauration terminée. Démarrer l'API, puis contrôler /api/v1/sante."
