# DynamoDB table for Terraform state locking

resource "aws_dynamodb_table" "terraform_state_lock" {
  name         = "${var.project_name}-terraform-state-lock"
  billing_mode = var.dynamodb_billing_mode
  hash_key     = "LockID"

  # Only set read/write capacity if using PROVISIONED billing mode
  read_capacity  = var.dynamodb_billing_mode == "PROVISIONED" ? var.dynamodb_read_capacity : null
  write_capacity = var.dynamodb_billing_mode == "PROVISIONED" ? var.dynamodb_write_capacity : null

  attribute {
    name = "LockID"
    type = "S"
  }

  # Enable point-in-time recovery
  point_in_time_recovery {
    enabled = var.enable_point_in_time_recovery
  }

  # Server-side encryption
  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.terraform_state.arn
  }

  tags = merge(local.common_tags, {
    Name        = "${var.project_name}-terraform-state-lock"
    Description = "DynamoDB table for Terraform state locking"
  })

  lifecycle {
    prevent_destroy = true
  }
}

# CloudWatch alarms for DynamoDB monitoring
resource "aws_cloudwatch_metric_alarm" "dynamodb_read_throttle" {
  alarm_name          = "${var.project_name}-terraform-state-lock-read-throttle"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "ReadThrottledEvents"
  namespace           = "AWS/DynamoDB"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors DynamoDB read throttle events"
  alarm_actions       = []

  dimensions = {
    TableName = aws_dynamodb_table.terraform_state_lock.name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "dynamodb_write_throttle" {
  alarm_name          = "${var.project_name}-terraform-state-lock-write-throttle"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "WriteThrottledEvents"
  namespace           = "AWS/DynamoDB"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors DynamoDB write throttle events"
  alarm_actions       = []

  dimensions = {
    TableName = aws_dynamodb_table.terraform_state_lock.name
  }

  tags = local.common_tags
}

# DynamoDB table backup (optional)
resource "aws_dynamodb_table_item" "terraform_state_lock_readme" {
  table_name = aws_dynamodb_table.terraform_state_lock.name
  hash_key   = aws_dynamodb_table.terraform_state_lock.hash_key

  item = jsonencode({
    LockID = {
      S = "README"
    }
    Info = {
      S = "This table is used for Terraform state locking. Do not modify manually."
    }
    CreatedBy = {
      S = "terraform"
    }
    CreatedAt = {
      S = timestamp()
    }
  })

  lifecycle {
    ignore_changes = [item]
  }
}