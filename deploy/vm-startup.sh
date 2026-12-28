#!/bin/bash
# The VM's startup script (metadata key startup-script). Container-Optimized OS runs it as root on every boot.
#
# It mounts the data disk at /mnt/disks/data (formatting it only if it has no filesystem), then starts qpq-watch, a
# small service that waits for the instance's metadata key qpq-image to change. Each time it does (and once at every
# boot), qpq-watch pulls that image, reads the secrets from Secret Manager into a file in memory, and replaces the
# qpq-app container with one from the new image. Caddy (container qpq-caddy) answers on 80 and 443 with a Let's
# Encrypt certificate for the name in metadata key qpq-host and passes requests to qpq-app.
#
# The deploy workflow sets qpq-image; it reads back what happened from the guest attributes qpq/image, qpq/site and
# qpq/worker. Everything this writes outside /mnt/disks and /home is rebuilt at each boot (/etc is in memory on COS).
set -euo pipefail

DEV=/dev/disk/by-id/google-qpq-data
MNT=/mnt/disks/data

for _ in $(seq 1 60); do [ -e "$DEV" ] && break; sleep 2; done
if ! blkid "$DEV" >/dev/null 2>&1; then
  mkfs.ext4 -m 0 -E lazy_itable_init=0,lazy_journal_init=0,discard "$DEV"
fi
mkdir -p "$MNT"
if ! mountpoint -q "$MNT"; then
  fsck.ext4 -p "$DEV" || true
  mount -o discard,defaults "$DEV" "$MNT"
fi
mkdir -p "$MNT/app" "$MNT/caddy/data" "$MNT/caddy/config" /home/qpq /etc/qpq
# Docker restarts the containers of the last boot before this script runs. Their bind mounts fail while the disk is
# not mounted (/mnt/disks is in memory, so the folders are missing), but remove them anyway: qpq-watch starts both
# again on the mounted disk.
docker rm -f qpq-app qpq-caddy >/dev/null 2>&1 || true

cat > /etc/qpq/watch.sh <<'WATCH'
#!/bin/bash
set -u
MD=http://metadata.google.internal/computeMetadata/v1
H='Metadata-Flavor: Google'
STATE=/run/qpq
mkdir -p "$STATE" && chmod 700 "$STATE"

md() { curl -sf -H "$H" "$MD/$1"; }
guest() { curl -sf -X PUT -H "$H" --data "$2" "$MD/instance/guest-attributes/qpq/$1" >/dev/null || true; }
log() { echo "qpq-watch: $*"; }

PROJECT=$(md project/project-id)

# Writes NAME=value for each secret that has a version; a secret with none is left out.
secret_env() {
  local token name var data
  token=$(md instance/service-accounts/default/token | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')
  : > "$STATE/env"; chmod 600 "$STATE/env"
  for pair in ANTHROPIC_API_KEY:anthropic-api-key NEWSDATA_API_KEY:newsdata-api-key DATASF_APP_TOKEN:datasf-app-token \
              ADMIN_TOKEN:admin-token FETCH_CONTACT_EMAIL:fetch-contact-email PERADAPT_FLAGS_KEY:peradapt-flags-key; do
    var=${pair%%:*}; name=${pair#*:}
    data=$(curl -sf -H "Authorization: Bearer $token" \
      "https://secretmanager.googleapis.com/v1/projects/$PROJECT/secrets/$name/versions/latest:access" \
      | tr -d '\n ' | sed -n 's/.*"data":"\([^"]*\)".*/\1/p') || true
    if [ -n "$data" ]; then
      printf '%s=%s\n' "$var" "$(printf '%s' "$data" | base64 -d | tr -d '\r\n')" >> "$STATE/env"
    else
      log "secret $name has no value; $var not set"
    fi
  done
  # The site takes the address and its key together or neither. With neither, everyone gets the defaults in the code.
  if grep -q '^PERADAPT_FLAGS_KEY=' "$STATE/env"; then
    echo "PERADAPT_FLAGS_URL=https://app.peradapt.ai/v1/flags" >> "$STATE/env"
  fi
}

deploy() {
  local image=$1 host
  host=$(md instance/attributes/qpq-host) || { log "no qpq-host"; return 1; }
  docker-credential-gcr configure-docker --registries "${image%%/*}" >/dev/null 2>&1
  docker pull -q "$image" || { log "pull failed: $image"; return 1; }
  secret_env
  docker network inspect qpq >/dev/null 2>&1 || docker network create qpq >/dev/null
  docker stop -t 30 qpq-app >/dev/null 2>&1; docker rm -f qpq-app >/dev/null 2>&1
  docker run -d --name qpq-app --network qpq --restart unless-stopped --log-driver gcplogs \
    --mount type=bind,source=/mnt/disks/data/app,target=/data -e DATABASE_PATH=/data/pairing.db --env-file "$STATE/env" "$image" >/dev/null \
    || { log "run failed: $image"; return 1; }
  rm -f "$STATE/env"
  if [ "$(docker inspect -f '{{index .Config.Labels "qpq.host"}} {{.State.Running}}' qpq-caddy 2>/dev/null)" != "$host true" ]; then
    docker rm -f qpq-caddy >/dev/null 2>&1
    docker run -d --name qpq-caddy --network qpq --restart unless-stopped --log-driver gcplogs \
      --label "qpq.host=$host" -p 80:80 -p 443:443 \
      --mount type=bind,source=/mnt/disks/data/caddy/data,target=/data \
      --mount type=bind,source=/mnt/disks/data/caddy/config,target=/config \
      caddy:2 caddy reverse-proxy --from "$host" --to qpq-app:8080 >/dev/null || log "caddy failed"
  fi
  guest image "$image"; guest site starting; guest worker starting
  local site=down worker=down
  for _ in $(seq 1 40); do
    sleep 5
    docker exec qpq-app python -c "import urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:8080/', headers={'User-Agent': 'healthcheck'}), timeout=4)" \
      >/dev/null 2>&1 && site=up
    docker exec qpq-app python -c "import urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:8081/', headers={'User-Agent': 'healthcheck'}), timeout=4)" \
      >/dev/null 2>&1 && worker=up
    [ "$site" = up ] && [ "$worker" = up ] && break
  done
  guest site "$site"; guest worker "$worker"
  log "deployed $image: site $site, worker $worker"
}

etag=0; current=""
while true; do
  value=$(curl -sf -D "$STATE/headers" -H "$H" \
    "$MD/instance/attributes/qpq-image?wait_for_change=true&last_etag=$etag&timeout_sec=600") \
    || { sleep 15; continue; }
  etag=$(sed -n 's/^[Ee][Tt]ag: *\([^[:space:]]*\).*/\1/p' "$STATE/headers")
  image=${value%% *}   # the value is "IMAGE RUN": a new run of the workflow redeploys even the same image
  if [ -n "$image" ] && { [ "$value" != "$current" ] || [ "$(docker inspect -f '{{.State.Running}}' qpq-app 2>/dev/null)" != true ]; }; then
    if deploy "$image"; then current=$value; else etag=0; sleep 30; fi
  fi
done
WATCH

cat > /etc/systemd/system/qpq-watch.service <<'UNIT'
[Unit]
Description=QPQ: run the image named in metadata key qpq-image
Wants=network-online.target docker.service
After=network-online.target docker.service

[Service]
Environment=HOME=/home/qpq
ExecStart=/bin/bash /etc/qpq/watch.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl restart qpq-watch.service
