# =============================================================================
# Outputs — useful URLs printed after `terraform apply`
# =============================================================================

output "api_url" {
  description = "API Gateway URL"
  value       = aws_apigatewayv2_api.api.api_endpoint
}

output "cloudfront_url" {
  description = "CloudFront Distribution URL (your app lives here)"
  value       = "https://${aws_cloudfront_distribution.cdn.domain_name}"
}

output "frontend_bucket" {
  description = "S3 bucket for the frontend"
  value       = aws_s3_bucket.frontend.bucket
}

output "ecr_repository_url" {
  description = "ECR repository URL for the backend Docker image"
  value       = aws_ecr_repository.backend.repository_url
}
