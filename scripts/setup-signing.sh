#!/usr/bin/env bash
set -euo pipefail
umask 077
repo=Jfdedit3/Limb
for cmd in gh keytool base64 openssl; do
  command -v "$cmd" >/dev/null || { echo "Missing: $cmd"; exit 1; }
done
gh auth status
dir="$HOME/.limb-signing"
mkdir -p "$dir"
chmod 700 "$dir"
key="$dir/limb.p12"
pass="$dir/password"
if [[ -e "$key" || -e "$pass" ]]; then
  [[ -s "$key" && -s "$pass" ]] || { echo "Incomplete local signing backup. Restore it before continuing."; exit 1; }
else
  existing="$(gh secret list -R "$repo")"
  if printf '%s\n' "$existing" | grep -Eq '^LIMB_KEYSTORE_(B64|PASSWORD)[[:space:]]'; then
    echo "Signing secrets already exist. Refusing to generate a replacement key."
    exit 1
  fi
  openssl rand -hex 32 > "$pass"
  keytool -genkeypair -storetype PKCS12 -keystore "$key" -alias limb \
    -storepass "$(cat "$pass")" -keypass "$(cat "$pass")" \
    -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Limb ARM64"
fi
base64 < "$key" | tr -d '\r\n' | gh secret set LIMB_KEYSTORE_B64 -R "$repo"
gh secret set LIMB_KEYSTORE_PASSWORD -R "$repo" < "$pass"
echo "Signing configured. Keep a private backup of $dir; never commit it."
gh workflow run build.yml -R "$repo" --ref main
