#!/usr/bin/env bash
# 发布已审核的 PR 快照 / Publish a reviewed PR snapshot.
set -euo pipefail
if (( $# != 3 )); then
  echo "用法 / Usage: $0 <PR> <40-character SHA> <previous SHA|absent>" >&2
  exit 2
fi
pr=$1 sha=$2 previous=$3
[[ $pr =~ ^[1-9][0-9]*$ && $sha =~ ^[0-9a-f]{40}$ ]]
[[ $previous == absent || $previous =~ ^[0-9a-f]{40}$ ]]
repo=houhongxu/market-fragility-dashboard
target=${DEPLOY_SSH_TARGET:-server}
[[ $target =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.@-]*$ ]]
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
head_sha=$(gh api "repos/$repo/pulls/$pr" --jq 'select(.state == "open") | .head.sha')
[[ $head_sha == "$sha" ]]
ssh_opts=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
git archive "$sha" index.html index.en.html assets data README.md README.en.md METHODOLOGY.md METHODOLOGY.en.md | gzip > "$tmp/site.tgz"
git show "$sha:deploy/install-preview.sh" > "$tmp/install-preview.sh"
git show "$sha:deploy/preview.yaml" | sed -e "s/__SHA__/$sha/g" -e "s/__PR__/$pr/g" > "$tmp/preview.yaml"
remote=$(ssh "${ssh_opts[@]}" "$target" 'mktemp -d /tmp/market-fragility-preview.XXXXXXXX')
[[ $remote =~ ^/tmp/market-fragility-preview\.[[:alnum:]]+$ ]]
scp "${ssh_opts[@]}" "$tmp/"{site.tgz,install-preview.sh,preview.yaml} "$target:$remote/"
ssh "${ssh_opts[@]}" "$target" "sudo -n bash '$remote/install-preview.sh' '$remote' '$pr' '$sha' '$previous'"
