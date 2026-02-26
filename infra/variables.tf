# =============================================================================
# Variables — configurable values for the Terraform stack
# =============================================================================

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "frontend_bucket_name" {
  description = "S3 bucket name for the React frontend (must be globally unique)"
  type        = string
  default     = "property-insight-frontend-518435765808"
}

variable "xai_api_key" {
  description = "xAI Grok API key"
  type        = string
  sensitive   = true
}

variable "langchain_api_key" {
  description = "LangSmith API key"
  type        = string
  sensitive   = true
  default     = ""
}
