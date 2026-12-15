#!/usr/bin/env bash
# Sauvegarde chiffrée de la base (3.12) : pg_dump, chiffrement AES-256 authentifié (GnuPG),
# somme de contrôle, copie externe, rétention, métrique pour l'alerte « SauvegardeEnRetard ».
# Variables : PGHOST PGUSER PGDATABASE PGPASSWORD SAUVEGARDE_PHRASE
#             [SAUVEGARDE_DIR=/sauvegardes] [COPIE_DIR=/copie-externe] [METRIQUES_DIR=/metriques]
#             [RETENTION_JOURS=30]
set -euo pipefail
umask 077

DIR=${SAUVEGARDE_DIR:-/sauvegardes}
COPIE=${COPIE_DIR:-/copie-externe}
METRIQUES=${METRIQUES_DIR:-/metriques}
: "${SAUVEGARDE_PHRASE:?phrase de chiffrement absente}"
nom="scoring-$(date -u +%Y%m%dT%H%M%SZ).dump.gpg"
temporaire="$DIR/.${nom}.partiel"
trap 'rm -f "$temporaire"' EXIT

mkdir -p "$DIR"
# La phrase passe par un descripteur : elle n'apparaît ni dans ps ni dans les journaux.
pg_dump --format=custom --no-owner --no-privileges \
  | gpg --batch --quiet --yes --symmetric --cipher-algo AES256 --s2k-digest-algo SHA512 \
      --passphrase-fd 3 --pinentry-mode loopback -o "$temporaire" 3<<<"$SAUVEGARDE_PHRASE"
mv "$temporaire" "$DIR/$nom"
(cd "$DIR" && sha256sum "$nom" > "$nom.sha256")

if [ -d "$COPIE" ]; then
  cp "$DIR/$nom" "$DIR/$nom.sha256" "$COPIE/"
  (cd "$COPIE" && sha256sum -c --quiet "$nom.sha256")
else
  echo "ATTENTION : copie externe absente ($COPIE)" >&2
  exit 2
fi

for dossier in "$DIR" "$COPIE"; do
  find "$dossier" -maxdepth 1 -name 'scoring-*.dump.gpg*' -mtime +"${RETENTION_JOURS:-30}" -delete
done

if [ -d "$METRIQUES" ]; then
  printf 'sauvegarde_derniere_reussite_horodatage %s\n' "$(date +%s)" > "$METRIQUES/.sauvegarde.tmp"
  mv "$METRIQUES/.sauvegarde.tmp" "$METRIQUES/sauvegarde.prom"
fi
echo "Sauvegarde réussie : $nom ($(du -h "$DIR/$nom" | cut -f1))"
