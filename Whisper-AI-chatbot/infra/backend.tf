# Terraform backend configuration
# This file configures remote state storage in S3 with DynamoDB locking
# 
# To use this backend:
# 1. First deploy the backend infrastructure: cd backend && terraform apply
# 2. Copy the outputs to configure this backend
# 3. Run: terraform init -migrate-state

terraform {
  backend "s3" {
    # These values will be provided via backend config or CLI
    # bucket         = "whisper-ai-terraform-state-xxxxxxxx"
    # key            = "environments/dev/terraform.tfstate"
    # region         = "ap-southeast-2"
    # dynamodb_table = "whisper-ai-terraform-state-lock"
    # encrypt        = true
    # kms_key_id     = "arn:aws:kms:ap-southeast-2:123456789012:key/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
  }
}

# Data source to get backend configuration (when using remote state)
data "terraform_remote_state" "backend" {
  count   = var.use_remote_state ? 1 : 0
  backend = "s3"

  config = {
    bucket = var.backend_bucket
    key    = "backend/terraform.tfstate"
    region = var.aws_region
  }
}
