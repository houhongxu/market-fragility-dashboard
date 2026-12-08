#!/usr/bin/env bash
# 由发布脚本在目标节点调用 / Invoked on the target node by publish-preview.sh.
set -euo pipefail
upload=$1 pr=$2 sha=$3 expected=$4
[[ $upload =~ ^/tmp/market-fragility-preview\.[[:alnum:]]+$ && -d $upload ]]
[[ $pr =~ ^[1-9][0-9]*$ && $sha =~ ^[0-9a-f]{40}$ ]]
[[ $expected == absent || $expected =~ ^[0-9a-f]{40}$ ]]
[[ ${EUID} == 0 && $(hostname) == VM-12-8-ubuntu ]]
trap 'rm -rf -- "$upload"' EXIT
ns=market-fragility-dashboard
domain=preview.market-fragility-dashboard.zeropress.site
k() { k3s kubectl "$@"; }
[[ $(k get node vm-12-8-ubuntu -o 'jsonpath={.status.conditions[?(@.type=="Ready")].status}') == True ]]
exec 9>"/var/lock/$ns-preview.lock"
flock -w 180 9
current=$(k -n "$ns" get deployment preview --ignore-not-found -o 'jsonpath={.metadata.name}{" "}{.spec.template.metadata.annotations.preview\.zeropress\.site/commit-sha}')
if [[ -z $current ]]; then
  [[ $expected == absent ]]
else
  [[ $current == "preview $expected" ]]
fi
# 在锁内复查公开 PR，以免排队中的旧提交覆盖新版本。 / Recheck the public PR under the lock.
curl -fsSL --retry 2 --connect-timeout 6 --max-time 25 "https://api.github.com/repos/houhongxu/$ns/pulls/$pr" |
  python3 -c 'import json,sys; pr=json.load(sys.stdin); sys.exit(pr["state"]!="open" or pr["head"]["sha"]!=sys.argv[1])' "$sha"

base="/opt/$ns/releases"
mkdir -p "$base"
stage=$(mktemp -d "$base/.incoming.XXXXXXXX")
trap 'rm -rf -- "$upload" "$stage"' EXIT
tar -xzf "$upload/site.tgz" -C "$stage" --no-same-owner
# BusyBox httpd 按请求提供预压缩文件 / Serve precompressed assets to clients that accept gzip.
for file in "$stage/index.html" "$stage/index.en.html" "$stage/assets/plotly-2.27.0.min.js"; do
  gzip -n -9 -c "$file" > "$file.gz"
done
printf 'ok %s\n' "$sha" > "$stage/healthz.txt"
chmod -R a+rX "$stage"
chmod 755 "$stage"
if [[ -d $base/$sha ]]; then
  diff -qr "$stage" "$base/$sha"
else
  mv -T "$stage" "$base/$sha"
fi

# 保留历史目录与 Pod 模板，更新失败时恢复上一版。 / Retain releases and restore the previous rollout on failure.
rollback() {
  result=$?
  trap - ERR
  if [[ $expected != absent && $(k -n "$ns" get deployment preview -o "jsonpath=$template") == "$sha" && $expected != "$sha" ]]; then
    k -n "$ns" rollout undo deployment/preview
    k -n "$ns" rollout status deployment/preview --timeout=150s
  fi
  exit "$result"
}
template='{.spec.template.metadata.annotations.preview\.zeropress\.site/commit-sha}'
trap rollback ERR
k apply -f "$upload/preview.yaml"
k -n "$ns" rollout status deployment/preview --timeout=150s
test "$(k -n "$ns" get deployment preview -o "jsonpath=$template")" = "$sha"
# 只接受新版本 Ready Pod 作为 Service 后端。 / Accept only ready endpoints from this revision.
endpoint_ready() {
  local pod descriptor
  local endpoints
  endpoints=$(k -n "$ns" get endpointslices -l kubernetes.io/service-name=preview -o 'jsonpath={range .items[*].endpoints[?(@.conditions.ready==true)]}{.targetRef.name}{"\n"}{end}') || return 1
  [[ -n $endpoints ]] || return 1
  for pod in $endpoints; do
    descriptor=$(k -n "$ns" get pod "$pod" -o 'jsonpath={.metadata.annotations.preview\.zeropress\.site/commit-sha}{" "}{.spec.nodeName}{" "}{.status.conditions[?(@.type=="Ready")].status}') || return 1
    [[ $descriptor == "$sha vm-12-8-ubuntu True" ]] || return 1
  done
}
for ((i=0; i<30; i++)); do endpoint_ready && break; sleep 2; done
endpoint_ready
# 入口更新期间，健康请求和页面请求可能命中不同 Pod。 / Routes may briefly serve different revisions.
public_matches() {
  local file
  for file in healthz.txt index.html index.en.html assets/plotly-2.27.0.min.js; do
    curl --compressed -fsS --connect-timeout 4 --max-time 30 "https://$domain/$file" -o "$upload/observed" || return 1
    cmp -s "$upload/observed" "$base/$sha/$file" || return 1
  done
}
deadline=$((SECONDS + 180))
until public_matches; do
  if (( SECONDS >= deadline )); then
    echo "公网快照与发布版本不符 / Public snapshot differs from the release: $sha" >&2
    false
  fi
  sleep 2
done
printf '已部署 / Deployed PR #%s @ %s\nhttps://%s/\n' "$pr" "$sha" "$domain"
