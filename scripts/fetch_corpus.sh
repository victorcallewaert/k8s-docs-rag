#!/usr/bin/env bash
# Fetch a pinned subset of the Kubernetes docs (CC BY 4.0) into data/k8s-website.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/data/k8s-website"
LOCK="$ROOT/corpus.lock"
REPO="https://github.com/kubernetes/website.git"
SECTIONS=(
  content/en/docs/concepts/workloads
  content/en/docs/concepts/services-networking
  content/en/docs/concepts/storage
  content/en/docs/concepts/configuration
)

if [ ! -d "$DEST/.git" ]; then
  git clone --depth 1 --filter=blob:none --sparse "$REPO" "$DEST"
fi

cd "$DEST"
git sparse-checkout set "${SECTIONS[@]}"

if [ -f "$LOCK" ]; then
  sha="$(cat "$LOCK")"
  git fetch --depth 1 origin "$sha"
  git checkout --quiet "$sha"
else
  git rev-parse HEAD > "$LOCK"
fi

echo "Corpus at $(git rev-parse --short HEAD): $(find content -name '*.md' | wc -l) pages"
