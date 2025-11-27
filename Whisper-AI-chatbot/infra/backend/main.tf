# Terraform backend infrastructure
# This creates the S3 bucket and DynamoDB table for storing Terraform state

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = "shared"
      Component   = "terraform-backend"
      ManagedBy   = "terraform"
    }
  }
}

# Data sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# Random suffix for bucket name to ensure uniqueness
resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
}

locals {
  bucket_name = "${var.project_name}-terraform-state-${random_string.bucket_suffix.result}"

  common_tags = {
    Project     = var.project_name
    Environment = "shared"
    Component   = "terraform-backend"
    ManagedBy   = "terraform"
  }
}