#!/usr/bin/env bash
# Déploiement d'une version (3.8) : sauvegarde, mise à jour, contrôle de santé.
# Usage, sur le serveur : infra/deployer.sh <version>     (ex. 1.0.0)
set -euo pipefail
version=${1:?usage : deployer.sh <version>}
cd "$(dirname "$0")"
compose=(docker compose -f docker-compose.prod.yml --env-file .env)
domaine=$(grep '^DOMAINE=' .env | cut -d= -f2)
precedente=$(grep '^VERSION=' .env | cut -d= -f2)

echo "Sauvegarde avant migration…"
"${compose[@]}" exec -T sauvegarde sauvegarder.sh

sed -i "s/^VERSION=.*/VERSION=$version/" .env
"${compose[@]}" pull api web
"${compose[@]}" up -d --remove-orphans

for _ in $(seq 1 30); do
  if curl -fsS "https://$domaine/api/v1/sante" > /dev/null; then
    echo "Version $version en service."
    exit 0
  fi
  sleep 5
done

echo "ÉCHEC : /api/v1/sante ne répond pas. Retour à la version $precedente." >&2
sed -i "s/^VERSION=.*/VERSION=$precedente/" .env
"${compose[@]}" up -d
echo "Si la migration a modifié le schéma, restaurer la sauvegarde (guide d'exploitation)." >&2
exit 1
