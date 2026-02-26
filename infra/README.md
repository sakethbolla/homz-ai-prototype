# Infrastructure — Terraform

## Overview

This Terraform config defines the production deployment for Property Insight Engine. It is **conceptual** — the code is valid and deployable but intentionally not deployed (to avoid AWS costs).

## Architecture

```
User → CloudFront (CDN)
        ├── /* → S3 Bucket (React static files)
        └── /api/* → API Gateway → Lambda (FastAPI + Mangum)
                                     ├── xAI Grok API
                                     ├── Neo4j AuraDB (managed)
                                     └── Secrets Manager (API keys)
```

## AWS Resources

| Resource | Purpose | Local Equivalent |
|----------|---------|-----------------|
| **Lambda** | Runs FastAPI backend | `uvicorn main:app` |
| **API Gateway** | HTTP routing, CORS, rate limiting | FastAPI's built-in router |
| **S3** | Stores React build files | `npm run build` output |
| **CloudFront** | CDN, HTTPS, caching | Vite dev server |
| **Secrets Manager** | Stores xAI API key securely | `.env` file |
| **CloudWatch Logs** | Lambda execution logs | Terminal output |

## How It Maps to Local Development

| Local (Docker) | Production (AWS) |
|----------------|-----------------|
| `docker-compose up` | `terraform apply` |
| `localhost:8000` | API Gateway URL |
| `localhost:3000` | CloudFront URL |
| `localhost:7687` (Neo4j container) | Neo4j AuraDB (managed) |
| `.env` file | AWS Secrets Manager |

## Deployment (If You Were to Deploy)

```bash
# Install Terraform
brew install terraform   # macOS

# Initialize providers
cd infra
terraform init

# Preview changes
terraform plan

# Deploy
terraform apply
```

## File Structure

```
infra/
├── main.tf          # All resources (Lambda, API GW, S3, CloudFront, Secrets)
├── variables.tf     # Configurable values (region, bucket name)
└── outputs.tf       # Printed URLs after deploy
```

## Production Considerations

1. **Neo4j AuraDB** — Use Neo4j's managed cloud service instead of self-hosting
2. **Mangum** — Adapter that wraps FastAPI for Lambda compatibility
3. **Secrets rotation** — Secrets Manager supports automatic key rotation
4. **Custom domain** — Add Route 53 + ACM certificate for a custom domain
5. **WAF** — Web Application Firewall for API protection
6. **Monitoring** — CloudWatch alarms for Lambda errors and latency
