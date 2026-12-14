#!/usr/bin/env bash
# Vérifie la chaîne, compile le code Java (-Xlint:all -Werror) et exécute la simulation.
set -euo pipefail
cd "$(dirname "$0")/.."
JAVA_DIR="org.banque.credit.java"
BIN="$JAVA_DIR/bin"

if command -v python3 >/dev/null 2>&1; then
    python3 scripts/verif_chaine.py
else
    echo "[avertissement] python3 introuvable : vérification XML/OCL ignorée."
fi

command -v javac >/dev/null 2>&1 || { echo "[erreur] javac introuvable : installer un JDK 11 ou plus."; exit 1; }
rm -rf "$BIN" && mkdir -p "$BIN"
javac -Xlint:all -Werror -encoding UTF-8 -d "$BIN" $(find "$JAVA_DIR/src-gen" "$JAVA_DIR/src" -name '*.java')
echo "Compilation réussie (aucun avertissement)."
java -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -cp "$BIN" banque.credit.manuel.SimulateurManuel
