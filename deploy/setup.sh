#!/bin/bash
# Makes (or checks) everything QPQ's production needs outside this repository, in its own Google Cloud project.
# Safe to run again from start to finish: each step makes what is missing, brings settings that can change in place
# to what is written here, and never deletes anything.
#
#   BILLING_ACCOUNT=XXXXXX-XXXXXX-XXXXXX deploy/setup.sh
#
# Run it as a Google account that may create projects and link that billing account (set CLOUDSDK_CORE_ACCOUNT to pick
# one). It needs gcloud and gh (signed in to GitHub, to look up the repository's numeric id). It prints no secret.
set -euo pipefail

PROJECT=${PROJECT:-quidproquote-prod}
REGION=us-central1
ZONE=us-central1-a
REPO_SLUG=${REPO_SLUG:-bhs/quidproquote}
VM=qpq
MACHINE=e2-small
HERE=$(cd "$(dirname "$0")" && pwd)

say() { echo "== $*"; }
exists() { "$@" >/dev/null 2>&1; }
g() { gcloud --project="$PROJECT" --quiet "$@"; }

# ---------------------------------------------------------------- the project and its APIs
if ! exists gcloud projects describe "$PROJECT"; then
  say "creating project $PROJECT"
  gcloud projects create "$PROJECT" --name="Quid Pro Quote"
fi
if [ "$(gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)')" != "True" ]; then
  : "${BILLING_ACCOUNT:?set BILLING_ACCOUNT to the billing account id to link}"
  say "linking billing"
  gcloud billing projects link "$PROJECT" --billing-account="$BILLING_ACCOUNT"
fi
NUMBER=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')
say "enabling APIs"
g services enable compute.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com \
  iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com cloudresourcemanager.googleapis.com \
  logging.googleapis.com

# ---------------------------------------------------------------- images
if ! exists g artifacts repositories describe qpq --location="$REGION"; then
  say "creating image repository"
  g artifacts repositories create qpq --location="$REGION" --repository-format=docker
fi
cat > "${TMPDIR:-/tmp}/qpq-cleanup.json" <<'JSON'
[{"name": "keep-recent", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 5}},
 {"name": "delete-older", "action": {"type": "Delete"}, "condition": {"tagState": "any", "olderThan": "7d"}}]
JSON
g artifacts repositories set-cleanup-policies qpq --location="$REGION" \
  --policy="${TMPDIR:-/tmp}/qpq-cleanup.json" --no-dry-run >/dev/null

# ---------------------------------------------------------------- service accounts
VM_SA=qpq-vm@$PROJECT.iam.gserviceaccount.com
DEPLOY_SA=qpq-deployer@$PROJECT.iam.gserviceaccount.com
exists g iam service-accounts describe "$VM_SA" || g iam service-accounts create qpq-vm --display-name="QPQ VM"
exists g iam service-accounts describe "$DEPLOY_SA" || \
  g iam service-accounts create qpq-deployer --display-name="QPQ deploy workflow"
for _ in $(seq 1 30); do exists g iam service-accounts describe "$DEPLOY_SA" && break; sleep 2; done

say "granting roles"
for role in roles/logging.logWriter roles/monitoring.metricWriter; do
  g projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$VM_SA" --role="$role" --condition=None >/dev/null
done
g artifacts repositories add-iam-policy-binding qpq --location="$REGION" \
  --member="serviceAccount:$VM_SA" --role=roles/artifactregistry.reader >/dev/null
g artifacts repositories add-iam-policy-binding qpq --location="$REGION" \
  --member="serviceAccount:$DEPLOY_SA" --role=roles/artifactregistry.writer >/dev/null

# The workflow may only set the VM's metadata and read back what the VM reports.
PERMS=compute.instances.get,compute.instances.setMetadata,compute.instances.getGuestAttributes,compute.zoneOperations.get
if exists g iam roles describe qpqDeployer; then
  g iam roles update qpqDeployer --permissions="$PERMS" >/dev/null
else
  g iam roles create qpqDeployer --title="QPQ deployer" --permissions="$PERMS" >/dev/null
fi
g projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$DEPLOY_SA" \
  --role="projects/$PROJECT/roles/qpqDeployer" --condition=None >/dev/null
# Setting metadata on a VM requires acting as the VM's service account.
g iam service-accounts add-iam-policy-binding "$VM_SA" --member="serviceAccount:$DEPLOY_SA" \
  --role=roles/iam.serviceAccountUser >/dev/null

# ---------------------------------------------------------------- secrets (made empty; values are supplied by hand)
for s in anthropic-api-key newsdata-api-key datasf-app-token admin-token fetch-contact-email peradapt-flags-key; do
  exists g secrets describe "$s" || g secrets create "$s" --replication-policy=automatic >/dev/null
  g secrets add-iam-policy-binding "$s" --member="serviceAccount:$VM_SA" \
    --role=roles/secretmanager.secretAccessor >/dev/null
done
if ! exists g secrets versions describe latest --secret=admin-token; then
  say "generating admin-token (not shown)"
  openssl rand -base64 32 | tr -d '\n' | g secrets versions add admin-token --data-file=- >/dev/null
fi

# ---------------------------------------------------------------- network
exists g compute networks describe default || g compute networks create default --subnet-mode=auto
exists g compute firewall-rules describe qpq-allow-web || \
  g compute firewall-rules create qpq-allow-web --network=default --allow=tcp:80,tcp:443 --target-tags=qpq-web
# SSH only through Google's IAP tunnel (gcloud compute ssh --tunnel-through-iap), for looking at the VM by hand.
exists g compute firewall-rules describe qpq-allow-iap-ssh || \
  g compute firewall-rules create qpq-allow-iap-ssh --network=default --allow=tcp:22 \
    --source-ranges=35.235.240.0/20 --target-tags=qpq-web
# Google gives a new project's default network rules that open SSH and RDP to the whole internet. Disabled, not deleted.
for rule in default-allow-ssh default-allow-rdp; do
  if exists g compute firewall-rules describe "$rule"; then
    g compute firewall-rules update "$rule" --disabled >/dev/null
  fi
done
exists g compute addresses describe qpq-ip --region="$REGION" || g compute addresses create qpq-ip --region="$REGION"
IP=$(g compute addresses describe qpq-ip --region="$REGION" --format='value(address)')
HOST=$(echo "$IP" | tr . -).nip.io

# ---------------------------------------------------------------- the data disk, backed up daily
if ! exists g compute resource-policies describe qpq-daily --region="$REGION"; then
  g compute resource-policies create snapshot-schedule qpq-daily --region="$REGION" \
    --daily-schedule --start-time=10:00 --max-retention-days=7 --on-source-disk-delete=keep-auto-snapshots
fi
exists g compute disks describe qpq-data --zone="$ZONE" || \
  g compute disks create qpq-data --zone="$ZONE" --type=pd-balanced --size=10GB
if ! g compute disks describe qpq-data --zone="$ZONE" --format='value(resourcePolicies)' | grep -q qpq-daily; then
  g compute disks add-resource-policies qpq-data --zone="$ZONE" --resource-policies=qpq-daily
fi

# ---------------------------------------------------------------- the VM
if ! exists g compute instances describe "$VM" --zone="$ZONE"; then
  say "creating VM $VM"
  g compute instances create "$VM" --zone="$ZONE" --machine-type="$MACHINE" \
    --image-family=cos-stable --image-project=cos-cloud --boot-disk-size=10GB --boot-disk-type=pd-balanced \
    --disk=name=qpq-data,device-name=qpq-data,mode=rw,boot=no,auto-delete=no \
    --address="$IP" --tags=qpq-web \
    --service-account="$VM_SA" --scopes=cloud-platform \
    --shielded-secure-boot --shielded-vtpm --shielded-integrity-monitoring --deletion-protection \
    --metadata=enable-guest-attributes=TRUE,qpq-host="$HOST" \
    --metadata-from-file=startup-script="$HERE/vm-startup.sh"
else
  say "VM $VM exists; refreshing its startup script (used at its next boot)"
  g compute instances add-metadata "$VM" --zone="$ZONE" \
    --metadata=enable-guest-attributes=TRUE,qpq-host="$HOST" \
    --metadata-from-file=startup-script="$HERE/vm-startup.sh" >/dev/null
fi

# ---------------------------------------------------------------- GitHub Actions signs in by Workload Identity Federation
REPO_ID=$(gh api "repos/$REPO_SLUG" --jq .id)
exists g iam workload-identity-pools describe github --location=global || \
  g iam workload-identity-pools create github --location=global --display-name="GitHub Actions"
CONDITION="assertion.repository_id == '$REPO_ID' && assertion.ref == 'refs/heads/main'"
MAPPING=google.subject=assertion.sub,attribute.repository_id=assertion.repository_id,attribute.ref=assertion.ref
if exists g iam workload-identity-pools providers describe github --location=global --workload-identity-pool=github; then
  g iam workload-identity-pools providers update-oidc github --location=global --workload-identity-pool=github \
    --attribute-mapping="$MAPPING" --attribute-condition="$CONDITION" >/dev/null
else
  g iam workload-identity-pools providers create-oidc github --location=global --workload-identity-pool=github \
    --issuer-uri=https://token.actions.githubusercontent.com \
    --attribute-mapping="$MAPPING" --attribute-condition="$CONDITION"
fi
g iam service-accounts add-iam-policy-binding "$DEPLOY_SA" --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/$NUMBER/locations/global/workloadIdentityPools/github/attribute.repository_id/$REPO_ID" \
  >/dev/null

echo
echo "Done. Address: https://$HOST/"
echo "Workflow settings: WIF_PROVIDER=projects/$NUMBER/locations/global/workloadIdentityPools/github/providers/github"
echo "                   DEPLOYER=$DEPLOY_SA  PROJECT=$PROJECT"
