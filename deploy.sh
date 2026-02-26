#!/bin/bash
# =============================================================================
# Deploy Property Insight Engine to AWS
#
# This script does everything:
# 1. Terraform creates AWS resources (ECR, Lambda, API Gateway, S3, CloudFront)
# 2. Docker builds and pushes the backend image to ECR
# 3. Lambda is updated with the new image
# 4. Frontend is built and uploaded to S3
# 5. CloudFront cache is cleared
#
# Usage:
#   ./deploy.sh              (uses XAI_API_KEY from .env)
#   XAI_API_KEY=xai-xxx ./deploy.sh  (pass key directly)
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INFRA_DIR="$SCRIPT_DIR/infra"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

info()  { echo -e "${GREEN}[INFO]${NC} $1"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# -------------------------------------------------------
# Step 0: Load xAI API key
# -------------------------------------------------------
if [ -f "$SCRIPT_DIR/.env" ]; then
  export $(grep -E '^(XAI_API_KEY|LANGCHAIN_API_KEY)=' "$SCRIPT_DIR/.env" | xargs)
fi

[ -z "${XAI_API_KEY:-}" ] && error "XAI_API_KEY not set. Add it to .env or pass it: XAI_API_KEY=xai-xxx ./deploy.sh"

info "XAI_API_KEY loaded ✓"
[ -n "${LANGCHAIN_API_KEY:-}" ] && info "LANGCHAIN_API_KEY loaded ✓" || warn "LANGCHAIN_API_KEY not set — LangSmith tracing will be disabled"

# -------------------------------------------------------
# Step 1: Terraform — create AWS resources
# -------------------------------------------------------
info "Initializing Terraform..."
cd "$INFRA_DIR"
terraform init -input=false

info "Applying Terraform (creating AWS resources)..."
terraform apply -auto-approve -input=false \
  -var="xai_api_key=$XAI_API_KEY" \
  -var="langchain_api_key=${LANGCHAIN_API_KEY:-}"

# Get outputs
ECR_URL=$(terraform output -raw ecr_repository_url)
BUCKET=$(terraform output -raw frontend_bucket)
CF_URL=$(terraform output -raw cloudfront_url)
CF_DIST_ID=$(aws cloudfront list-distributions \
  --query "DistributionList.Items[?Origins.Items[?DomainName=='${BUCKET}.s3.us-east-1.amazonaws.com']].Id" \
  --output text)

info "AWS resources created ✓"
info "ECR: $ECR_URL"
info "S3:  $BUCKET"

# -------------------------------------------------------
# Step 2: Build and push Docker image to ECR
# -------------------------------------------------------
info "Logging into ECR..."
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region)
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com"

info "Building Docker image..."
cd "$BACKEND_DIR"
docker build --platform linux/amd64 -t property-insight-api .

info "Pushing to ECR..."
docker tag property-insight-api:latest "$ECR_URL:latest"
docker push "$ECR_URL:latest"

info "Updating Lambda with new image..."
aws lambda update-function-code \
  --function-name property-insight-api \
  --image-uri "$ECR_URL:latest" \
  --region "$AWS_REGION" > /dev/null

# Wait for Lambda to finish updating
info "Waiting for Lambda update..."
aws lambda wait function-updated-v2 --function-name property-insight-api --region "$AWS_REGION"

info "Backend deployed ✓"

# -------------------------------------------------------
# Step 3: Build frontend
# -------------------------------------------------------
info "Building frontend..."
cd "$FRONTEND_DIR"
npm install --silent
npm run build

info "Frontend built ✓"

# -------------------------------------------------------
# Step 4: Upload frontend to S3
# -------------------------------------------------------
info "Uploading frontend to S3..."
aws s3 sync dist/ "s3://$BUCKET/" --delete --quiet

info "Frontend uploaded ✓"

# -------------------------------------------------------
# Step 5: Invalidate CloudFront cache
# -------------------------------------------------------
if [ -n "$CF_DIST_ID" ]; then
  info "Invalidating CloudFront cache..."
  aws cloudfront create-invalidation \
    --distribution-id "$CF_DIST_ID" \
    --paths "/*" > /dev/null
  info "Cache invalidated ✓"
fi

# -------------------------------------------------------
# Done!
# -------------------------------------------------------
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN} DEPLOYMENT COMPLETE!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "  App URL:     ${GREEN}$CF_URL${NC}"
echo -e "  API Health:  ${GREEN}$CF_URL/health${NC}"
echo ""
echo -e "  To tear down: cd infra && terraform destroy -var=\"xai_api_key=\$XAI_API_KEY\""
echo ""
