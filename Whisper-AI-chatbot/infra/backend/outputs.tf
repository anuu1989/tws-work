# Outputs for Terraform backend configuration

output "s3_bucket_name" {
  description = "Name of the S3 bucket for Terraform state"
  value       = aws_s3_bucket.terraform_state.bucket
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket for Terraform state"
  value       = aws_s3_bucket.terraform_state.arn
}

output "s3_bucket_region" {
  description = "Region of the S3 bucket for Terraform state"
  value       = aws_s3_bucket.terraform_state.region
}

output "dynamodb_table_name" {
  description = "Name of the DynamoDB table for Terraform state locking"
  value       = aws_dynamodb_table.terraform_state_lock.name
}

output "dynamodb_table_arn" {
  description = "ARN of the DynamoDB table for Terraform state locking"
  value       = aws_dynamodb_table.terraform_state_lock.arn
}

output "kms_key_id" {
  description = "ID of the KMS key used for encryption"
  value       = aws_kms_key.terraform_state.key_id
}

output "kms_key_arn" {
  description = "ARN of the KMS key used for encryption"
  value       = aws_kms_key.terraform_state.arn
}

output "kms_key_alias" {
  description = "Alias of the KMS key used for encryption"
  value       = aws_kms_alias.terraform_state.name
}

# Backend configuration template
output "backend_config" {
  description = "Terraform backend configuration block"
  value = {
    bucket         = aws_s3_bucket.terraform_state.bucket
    key            = "terraform.tfstate"
    region         = data.aws_region.current.name
    dynamodb_table = aws_dynamodb_table.terraform_state_lock.name
    encrypt        = true
    kms_key_id     = aws_kms_key.terraform_state.arn
  }
}

# Configuration for different environments
output "backend_config_dev" {
  description = "Backend configuration for development environment"
  value = {
    bucket         = aws_s3_bucket.terraform_state.bucket
    key            = "environments/dev/terraform.tfstate"
    region         = data.aws_region.current.name
    dynamodb_table = aws_dynamodb_table.terraform_state_lock.name
    encrypt        = true
    kms_key_id     = aws_kms_key.terraform_state.arn
  }
}

output "backend_config_staging" {
  description = "Backend configuration for staging environment"
  value = {
    bucket         = aws_s3_bucket.terraform_state.bucket
    key            = "environments/staging/terraform.tfstate"
    region         = data.aws_region.current.name
    dynamodb_table = aws_dynamodb_table.terraform_state_lock.name
    encrypt        = true
    kms_key_id     = aws_kms_key.terraform_state.arn
  }
}

output "backend_config_prod" {
  description = "Backend configuration for production environment"
  value = {
    bucket         = aws_s3_bucket.terraform_state.bucket
    key            = "environments/prod/terraform.tfstate"
    region         = data.aws_region.current.name
    dynamodb_table = aws_dynamodb_table.terraform_state_lock.name
    encrypt        = true
    kms_key_id     = aws_kms_key.terraform_state.arn
  }
}

# CLI commands for backend initialization
output "terraform_init_commands" {
  description = "Terraform init commands for different environments"
  value = {
    dev = "terraform init -backend-config=\"bucket=${aws_s3_bucket.terraform_state.bucket}\" -backend-config=\"key=environments/dev/terraform.tfstate\" -backend-config=\"region=${data.aws_region.current.name}\" -backend-config=\"dynamodb_table=${aws_dynamodb_table.terraform_state_lock.name}\" -backend-config=\"encrypt=true\" -backend-config=\"kms_key_id=${aws_kms_key.terraform_state.arn}\""

    staging = "terraform init -backend-config=\"bucket=${aws_s3_bucket.terraform_state.bucket}\" -backend-config=\"key=environments/staging/terraform.tfstate\" -backend-config=\"region=${data.aws_region.current.name}\" -backend-config=\"dynamodb_table=${aws_dynamodb_table.terraform_state_lock.name}\" -backend-config=\"encrypt=true\" -backend-config=\"kms_key_id=${aws_kms_key.terraform_state.arn}\""

    prod = "terraform init -backend-config=\"bucket=${aws_s3_bucket.terraform_state.bucket}\" -backend-config=\"key=environments/prod/terraform.tfstate\" -backend-config=\"region=${data.aws_region.current.name}\" -backend-config=\"dynamodb_table=${aws_dynamodb_table.terraform_state_lock.name}\" -backend-config=\"encrypt=true\" -backend-config=\"kms_key_id=${aws_kms_key.terraform_state.arn}\""
  }
}

# Access logs bucket
output "access_logs_bucket_name" {
  description = "Name of the S3 bucket for access logs"
  value       = aws_s3_bucket.access_logs.bucket
}

# Summary information
output "setup_summary" {
  description = "Summary of the backend setup"
  value = {
    s3_bucket          = aws_s3_bucket.terraform_state.bucket
    dynamodb_table     = aws_dynamodb_table.terraform_state_lock.name
    kms_key_alias      = aws_kms_alias.terraform_state.name
    region             = data.aws_region.current.name
    encryption_enabled = var.enable_encryption
    versioning_enabled = var.enable_versioning
    access_logs_bucket = aws_s3_bucket.access_logs.bucket
  }
}