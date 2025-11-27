# Variables for Terraform backend configuration

variable "aws_region" {
  description = "AWS region for the backend resources"
  type        = string
  default     = "ap-southeast-2"
}

variable "project_name" {
  description = "Name of the project (used for resource naming)"
  type        = string
  default     = "whisper-ai"
}

variable "enable_versioning" {
  description = "Enable versioning on the S3 bucket"
  type        = bool
  default     = true
}

variable "enable_encryption" {
  description = "Enable server-side encryption on the S3 bucket"
  type        = bool
  default     = true
}

variable "enable_public_access_block" {
  description = "Enable public access block on the S3 bucket"
  type        = bool
  default     = true
}

variable "lifecycle_expiration_days" {
  description = "Number of days after which to expire old versions"
  type        = number
  default     = 90
}

variable "lifecycle_noncurrent_expiration_days" {
  description = "Number of days after which to expire non-current versions"
  type        = number
  default     = 30
}

variable "dynamodb_billing_mode" {
  description = "Billing mode for DynamoDB table (PAY_PER_REQUEST or PROVISIONED)"
  type        = string
  default     = "PAY_PER_REQUEST"
}

variable "dynamodb_read_capacity" {
  description = "Read capacity units for DynamoDB table (only used if billing_mode is PROVISIONED)"
  type        = number
  default     = 5
}

variable "dynamodb_write_capacity" {
  description = "Write capacity units for DynamoDB table (only used if billing_mode is PROVISIONED)"
  type        = number
  default     = 5
}

variable "enable_point_in_time_recovery" {
  description = "Enable point-in-time recovery for DynamoDB table"
  type        = bool
  default     = true
}

variable "allowed_account_ids" {
  description = "List of AWS account IDs allowed to access the backend resources"
  type        = list(string)
  default     = []
}

variable "kms_key_deletion_window" {
  description = "Number of days to retain KMS key after deletion"
  type        = number
  default     = 7
}