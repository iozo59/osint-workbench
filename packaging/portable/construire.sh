#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
project=$(cd -- "$here/../.." && pwd -P)
firefox=${IOZO_FIREFOX_ARCHIVES:?Indiquer le dossier des archives Firefox vérifiées}
version=160.0.1
asset=gocryptfs_v2.7.0_linux-static_amd64.tar.gz
target="$project/dist/Enquetes-x86_64.run"
mkdir -p -- "$project/dist"
stage=$(mktemp -d "$project/dist/.construction.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p -- "$stage/payload/web"
printf '%s\n' 'Vérification de Firefox auprès de Mozilla…'
# Verify the exact staged copy before adding it to the distribution.
cp -- "$firefox/firefox-$version.tar.xz" "$stage/payload/firefox.tar.xz"
cp -- "$firefox/SHA512SUMS" "$firefox/SHA512SUMS.asc" "$stage/"
python3 -B "$here/verify_firefox.py" "$stage/payload/firefox.tar.xz" \
    "$stage/SHA512SUMS.asc" "$stage/SHA512SUMS" "$version"
printf '%s\n' 'Téléchargement de gocryptfs…'
curl -qfsSL --proto '=https' --proto-redir '=https' --retry 2 --max-time 35 \
    -o "$stage/$asset" "https://github.com/rfjakob/gocryptfs/releases/download/v2.7.0/$asset"
printf '%s  %s\n' 3e2e2a5270921e01bfbb46ebc39b614d0146d6961a28de4ba9cc5d43534b8dcf "$stage/$asset" | sha256sum -c
tar -xzf "$stage/$asset" -C "$stage/payload" --no-same-owner gocryptfs
test -x "$stage/payload/gocryptfs"
curl -qfsSL --proto '=https' --proto-redir '=https' --max-time 20 \
    -o "$stage/payload/LICENCE-gocryptfs.txt" https://raw.githubusercontent.com/rfjakob/gocryptfs/v2.7.0/LICENSE
cp -- "$project/LICENSE" "$project/THIRD_PARTY.md" "$stage/payload/"
install -m 700 "$project/src/enquetes" "$stage/payload/enquetes"
cp -- "$project"/src/web/{server.py,coffres.py,demo.py,workspace.py,workspace.js,metadata.py,metadata.html,metadata.js,style.css,wiki.html,enquetes.png,enquetes.webmanifest} "$stage/payload/web/"
cp -- "$here"/{demarrer.py,LISEZ-MOI.txt} "$stage/payload/"
cat "$here/lanceur.sh" > "$stage/Enquetes-x86_64.run"
tar -C "$stage/payload" -cf - . >> "$stage/Enquetes-x86_64.run"
chmod 700 "$stage/Enquetes-x86_64.run"
mv -T -- "$stage/Enquetes-x86_64.run" "$target"
(
    cd "$project/dist"
    sha256sum Enquetes-x86_64.run > Enquetes-x86_64.run.sha256
)
cp -- "$here/LISEZ-MOI.txt" "$project/dist/LISEZ-MOI.txt"
du -h -- "$target"
