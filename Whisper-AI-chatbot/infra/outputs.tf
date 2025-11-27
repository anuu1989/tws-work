output "frontend_alb_dns_name" {
  description = "DNS name of the frontend load balancer"
  value       = aws_lb.main.dns_name
}

output "alb_zone_id" {
  description = "Zone ID of the load balancer"
  value       = aws_lb.main.zone_id
}

output "ecs_cluster_name" {
  description = "Name of the ECS cluster"
  value       = aws_ecs_cluster.main.name
}

output "backend_service_discovery_url" {
  description = "Backend service discovery URL"
  value       = "http://backend.${var.project_name}-${var.environment}.local:${var.backend_port}"
}

output "conversations_s3_bucket_name" {
  description = "Name of the S3 bucket for storing conversations"
  value       = aws_s3_bucket.conversations.bucket
}

output "conversations_s3_bucket_arn" {
  description = "ARN of the S3 bucket for storing conversations"
  value       = aws_s3_bucket.conversations.arn
}

output "ui_service_name" {
  description = "Name of the UI ECS service"
  value       = aws_ecs_service.ui_service.name
}

output "backend_service_name" {
  description = "Name of the backend ECS service"
  value       = aws_ecs_service.backend_service.name
}

output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}

output "application_url" {
  description = "Primary URL of the application"
  value = var.enable_https && var.certificate_arn != "" && var.domain_name != "" ? (
    "https://${local.frontend_domain_name}"
    ) : var.enable_https && var.certificate_arn != "" ? (
    "https://${aws_lb.main.dns_name}"
    ) : (
    "http://${aws_lb.main.dns_name}"
  )
}

output "backend_internal_alb_dns_name" {
  description = "DNS name of the internal backend load balancer"
  value       = aws_lb.backend_internal.dns_name
}

output "backend_internal_alb_zone_id" {
  description = "Zone ID of the internal backend load balancer"
  value       = aws_lb.backend_internal.zone_id
}

output "backend_api_url" {
  description = "Backend API URL (public)"
  value = var.enable_https && var.certificate_arn != "" && var.domain_name != "" ? (
    "https://${local.backend_domain_name}"
    ) : var.enable_https && var.certificate_arn != "" ? (
    "https://${aws_lb.backend_internal.dns_name}"
    ) : (
    "http://${aws_lb.backend_internal.dns_name}"
  )
}

output "backend_internal_api_url" {
  description = "Backend API URL (internal)"
  value       = "http://${aws_lb.backend_internal.dns_name}"
}

output "waf_web_acl_arn" {
  description = "ARN of the WAF Web ACL"
  value       = aws_wafv2_web_acl.main.arn
}

output "cloudwatch_dashboard_url" {
  description = "URL to the CloudWatch dashboard"
  value = join("", [
    "https://${var.aws_region}.console.aws.amazon.com/cloudwatch/home",
    "?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.security_dashboard.dashboard_name}"
  ])
}

output "domain_configuration" {
  description = "Domain configuration status"
  value = {
    domain_name = var.domain_name
    frontend_url = var.enable_https && var.certificate_arn != "" && var.domain_name != "" ? (
      "https://${local.frontend_domain_name}"
      ) : (
      "Using ALB DNS"
    )
    backend_url = var.enable_https && var.certificate_arn != "" && var.domain_name != "" ? (
      "https://${local.backend_domain_name}"
      ) : (
      "Using ALB DNS"
    )
    https_enabled   = var.enable_https
    certificate_arn = var.certificate_arn
  }
}

output "https_status" {
  description = "HTTPS configuration status"
  value = var.enable_https && var.certificate_arn != "" ? (
    "HTTPS enabled with SSL certificate"
    ) : (
    "HTTPS disabled - using HTTP only for development"
  )
}

output "security_features" {
  description = "Enabled security features"
  value = {
    waf_enabled           = true
    rate_limiting         = true
    geo_blocking          = true
    ssl_termination       = var.enable_https && var.certificate_arn != ""
    security_groups       = "Configured with least privilege"
    access_logs           = true
    cloudwatch_monitoring = true
  }
}



