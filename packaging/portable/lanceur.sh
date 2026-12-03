#!/usr/bin/env bash
set -euo pipefail
umask 077

case "${1-}" in
    -h|--help)
        printf '%s\n' 'Enquêtes portable • Linux x86_64 et Wayland' \
          'Exécuter ce fichier pour ouvrir Enquêtes. Utiliser --check pour tester sans ses propres coffres.'
        exit 0
        ;;
    ""|--check) ;;
    *) printf '%s\n' 'Utilisation : Enquetes-x86_64.run [--check]' >&2; exit 1 ;;
esac
[[ $# -le 1 ]] || exit 1
[[ "$(uname -m)" == x86_64 ]] || { printf '%s\n' 'Cette version nécessite Linux x86_64.' >&2; exit 1; }
cache="${XDG_CACHE_HOME:-$HOME/.cache}"
mkdir -p -- "$cache"
work=$(mktemp -d "$cache/.enquetes-portable.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
archive=$(awk '/^__ENQUETES_PAYLOAD__$/ { print NR + 1; exit }' "$0")
test -n "$archive"
tail -n +"$archive" -- "$0" | tar -xf - -C "$work" --no-same-owner
tar -xJf "$work/firefox.tar.xz" -C "$work" --no-same-owner
rm -- "$work/firefox.tar.xz"
python3 -B "$work/demarrer.py" "$@"
exit
__ENQUETES_PAYLOAD__
