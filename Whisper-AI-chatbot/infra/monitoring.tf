# CloudWatch Dashboard for Security Monitoring
resource "aws_cloudwatch_dashboard" "security_dashboard" {
  dashboard_name = "${var.project_name}-${var.environment}-security-dashboard"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6

        properties = {
          metrics = [
            ["AWS/ApplicationELB", "RequestCount", "LoadBalancer", aws_lb.backend_internal.arn_suffix],
            [".", "TargetResponseTime", ".", "."],
            [".", "HTTPCode_Target_4XX_Count", ".", "."],
            [".", "HTTPCode_Target_5XX_Count", ".", "."]
          ]
          view    = "timeSeries"
          stacked = false
          region  = var.aws_region
          title   = "Backend ALB Metrics"
          period  = 300
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 12
        height = 6

        properties = {
          metrics = [
            ["AWS/ApplicationELB", "RequestCount", "LoadBalancer", aws_lb.main.arn_suffix],
            [".", "TargetResponseTime", ".", "."],
            [".", "HTTPCode_Target_4XX_Count", ".", "."],
            [".", "HTTPCode_Target_5XX_Count", ".", "."]
          ]
          view    = "timeSeries"
          stacked = false
          region  = var.aws_region
          title   = "Frontend ALB Metrics"
          period  = 300
        }
      },
      {
        type   = "log"
        x      = 0
        y      = 12
        width  = 24
        height = 6

        properties = {
          query = join("\n", [
            "SOURCE '/ecs/${var.project_name}-${var.environment}'",
            "| fields @timestamp, @message",
            "| filter @message like /SECURITY_AUDIT/",
            "| sort @timestamp desc",
            "| limit 100"
          ])
          region = var.aws_region
          title  = "Security Audit Logs"
        }
      },
      {
        type   = "log"
        x      = 0
        y      = 18
        width  = 24
        height = 6

        properties = {
          query = var.enable_advanced_security ? join("\n", [
            "SOURCE '/aws/vpc/flowlogs-${var.project_name}-${var.environment}'",
            "| fields @timestamp, srcaddr, dstaddr, srcport, dstport, protocol, action",
            "| filter action = \"REJECT\"",
            "| sort @timestamp desc",
            "| limit 100"
            ]) : join("\n", [
            "# VPC Flow Logs not enabled",
            "# Set enable_advanced_security = true to enable VPC Flow Logs monitoring",
            "fields @timestamp",
            "| limit 1"
          ])
          region = var.aws_region
          title  = var.enable_advanced_security ? "Rejected Network Traffic" : "VPC Flow Logs (Disabled)"
        }
      }
    ]
  })
}

# CloudWatch Log Insights queries for security monitoring
resource "aws_cloudwatch_query_definition" "failed_auth_attempts" {
  name = "${var.project_name}-${var.environment}-failed-auth-attempts"

  log_group_names = [
    aws_cloudwatch_log_group.ecs.name
  ]

  query_string = <<EOF
fields @timestamp, @message
| filter @message like /authentication_failure/
| stats count() by bin(5m)
| sort @timestamp desc
EOF
}

resource "aws_cloudwatch_query_definition" "suspicious_activity" {
  name = "${var.project_name}-${var.environment}-suspicious-activity"

  log_group_names = [
    aws_cloudwatch_log_group.ecs.name
  ]

  query_string = <<EOF
fields @timestamp, @message
| filter @message like /suspicious_activity/
| parse @message /client_ip": "(?<client_ip>[^"]+)/
| stats count() by client_ip
| sort count desc
EOF
}

resource "aws_cloudwatch_query_definition" "rate_limit_violations" {
  name = "${var.project_name}-${var.environment}-rate-limit-violations"

  log_group_names = [
    aws_cloudwatch_log_group.ecs.name
  ]

  query_string = <<EOF
fields @timestamp, @message
| filter @message like /rate_limit_exceeded/
| parse @message /client_ip": "(?<client_ip>[^"]+)/
| stats count() by client_ip, bin(5m)
| sort @timestamp desc
EOF
}

# Log-based metric filter for authentication failures
resource "aws_cloudwatch_log_metric_filter" "failed_auth_metric" {
  name           = "${var.project_name}-${var.environment}-failed-auth-metric"
  log_group_name = aws_cloudwatch_log_group.ecs.name
  pattern        = "[timestamp, request_id, level=\"ERROR\", message=\"authentication_failure\", ...]"

  metric_transformation {
    name      = "AuthenticationFailures"
    namespace = "CustomApp/Security"
    value     = "1"
  }
}

# CloudWatch alarm based on log metric filter (works immediately)
resource "aws_cloudwatch_metric_alarm" "failed_auth_rate_log_based" {
  alarm_name          = "${var.project_name}-${var.environment}-failed-auth-rate"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "AuthenticationFailures"
  namespace           = "CustomApp/Security"
  period              = "300"
  statistic           = "Sum"
  threshold           = "10"
  alarm_description   = "High rate of authentication failures detected in logs"
  alarm_actions       = [aws_sns_topic.security_alerts.arn]
  treat_missing_data  = "notBreaching"

  tags = {
    Name = "${var.project_name}-${var.environment}-failed-auth-rate-alarm"
  }
}

# Additional CloudWatch Alarms for security monitoring (custom metrics)
# Note: This alarm will be created after the application starts publishing metrics
# You can enable it by setting create_custom_metric_alarms = true in your variables
resource "aws_cloudwatch_metric_alarm" "failed_auth_rate_custom" {
  count = var.create_custom_metric_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-failed-auth-rate-custom"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  threshold           = "10"
  alarm_description   = "High rate of authentication failures (custom metrics)"
  alarm_actions       = [aws_sns_topic.security_alerts.arn]
  treat_missing_data  = "notBreaching"

  metric_query {
    id = "m1"
    metric {
      metric_name = "authentication_failure"
      namespace   = "CustomApp/Security"
      period      = 300
      stat        = "Sum"
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-failed-auth-rate-custom-alarm"
  }
}

resource "aws_cloudwatch_metric_alarm" "ddos_protection" {
  alarm_name          = "${var.project_name}-${var.environment}-ddos-protection"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "RequestCount"
  namespace           = "AWS/ApplicationELB"
  period              = "60"
  statistic           = "Sum"
  threshold           = "2000"
  alarm_description   = "Potential DDoS attack detected"
  alarm_actions       = [aws_sns_topic.security_alerts.arn]

  dimensions = {
    LoadBalancer = aws_lb.backend_internal.arn_suffix
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-ddos-protection-alarm"
  }
}

# Note: WAF configuration is handled in waf.tf
# The main WAF Web ACL already includes rate limiting and managed rule sets