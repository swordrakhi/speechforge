#!/usr/bin/env bash
# Build and deploy SpeechForge to AWS (ECS Fargate + RDS + S3/CloudFront).
#
# Needs: AWS CLI v2 with credentials, Terraform >= 1.6, Docker, Node 22+, git.
# Optional environment:
#   OPENAI_API_KEY / WISPR_API_KEY  stored in Secrets Manager (only when set)
#   AWS_REGION                      default us-east-1
#   PROJECT                         default speechforge (must match the tf variable)
#   IMAGE_TAG                       default: current git commit
#   AUTO_APPROVE=1                  skip Terraform's confirmation prompt
#   TF_INIT_ARGS                    extra `terraform init` flags, e.g. -backend-config=bucket=...
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TF_DIR="$ROOT/infra/terraform"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
PROJECT="${PROJECT:-speechforge}"
TAG="${IMAGE_TAG:-$(git -C "$ROOT" rev-parse --short=12 HEAD)}"
APPROVE=()
[ "${AUTO_APPROVE:-0}" = "1" ] && APPROVE=(-auto-approve)

tf() { terraform -chdir="$TF_DIR" "$@"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "error: '$1' is not installed" >&2; exit 1; }; }
step() { printf '\n==> %s\n' "$*"; }
for cmd in aws terraform docker npm git; do need "$cmd"; done
aws sts get-caller-identity --query Account --output text >/dev/null

step "Terraform init"
# shellcheck disable=SC2086  # TF_INIT_ARGS is a list of flags
tf init -input=false ${TF_INIT_ARGS:-}

step "Creating the image registry and secret containers"
tf apply -input=false -auto-approve -var "region=$REGION" -var "project=$PROJECT" \
  -target=aws_ecr_repository.backend \
  -target=aws_secretsmanager_secret.jwt \
  -target=aws_secretsmanager_secret.openai \
  -target=aws_secretsmanager_secret.wispr

has_value() { aws secretsmanager get-secret-value --region "$REGION" --secret-id "$1" --query VersionId --output text >/dev/null 2>&1; }
put_secret() {
  local tmp; tmp="$(mktemp)"; chmod 600 "$tmp"
  printf '%s' "$2" >"$tmp"
  aws secretsmanager put-secret-value --region "$REGION" --secret-id "$1" --secret-string "file://$tmp" >/dev/null
  rm -f "$tmp"
}

step "Secrets"
if ! has_value "$PROJECT/jwt-secret"; then
  put_secret "$PROJECT/jwt-secret" "$(openssl rand -base64 48 | tr -d '\n')"
  echo "generated a new JWT secret"
fi
[ -n "${OPENAI_API_KEY:-}" ] && put_secret "$PROJECT/openai-api-key" "$OPENAI_API_KEY" && echo "stored OPENAI_API_KEY"
[ -n "${WISPR_API_KEY:-}" ] && put_secret "$PROJECT/wispr-api-key" "$WISPR_API_KEY" && echo "stored WISPR_API_KEY"
ENABLE_OPENAI=false; has_value "$PROJECT/openai-api-key" && ENABLE_OPENAI=true
ENABLE_WISPR=false; has_value "$PROJECT/wispr-api-key" && ENABLE_WISPR=true
echo "OpenAI: $ENABLE_OPENAI   Wispr: $ENABLE_WISPR"

step "Building and pushing the backend image ($TAG)"
REPO="$(aws ecr describe-repositories --region "$REGION" --repository-names "$PROJECT/backend" \
  --query 'repositories[0].repositoryUri' --output text)"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "${REPO%%/*}"
docker build --platform linux/amd64 -f "$ROOT/backend/Dockerfile" -t "$REPO:$TAG" "$ROOT"
docker push "$REPO:$TAG"

step "Applying the full stack"
tf apply -input=false ${APPROVE[@]+"${APPROVE[@]}"} \
  -var "region=$REGION" -var "project=$PROJECT" -var "image_tag=$TAG" \
  -var "enable_openai=$ENABLE_OPENAI" -var "enable_wispr=$ENABLE_WISPR"

BUCKET="$(tf output -raw web_bucket)"
DIST="$(tf output -raw cloudfront_distribution_id)"
CLUSTER="$(tf output -raw ecs_cluster)"
SERVICE="$(tf output -raw ecs_service)"

step "Building and uploading the frontend"
npm --prefix "$ROOT/frontend" ci --no-audit --no-fund
npm --prefix "$ROOT/frontend" run build:site   # landing page at /, app at /app/
DIST_DIR="$ROOT/frontend/dist-site"
# Hashed bundles never change; everything else is revalidated.
aws s3 sync "$DIST_DIR" "s3://$BUCKET" --region "$REGION" --delete --exclude "*" \
  --include "assets/*" --include "app/assets/*" --cache-control "public,max-age=31536000,immutable"
aws s3 sync "$DIST_DIR" "s3://$BUCKET" --region "$REGION" --delete --exclude "assets/*" --exclude "app/assets/*" \
  --cache-control "no-cache"
aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/*" >/dev/null

step "Waiting for the backend service to become stable"
aws ecs wait services-stable --region "$REGION" --cluster "$CLUSTER" --services "$SERVICE"

step "Done"
echo "SpeechForge is live at $(tf output -raw app_url)"
echo "(a brand-new CloudFront distribution can take a few more minutes to reach every edge)"
