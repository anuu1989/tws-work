# ACM and Route53 configurations for custom domains
# This file configures HTTPS with custom domain names

# Local variables for domain configuration
locals {
  frontend_domain_name = var.subdomain != "" && var.domain_name != "" ? "${var.subdomain}.${var.domain_name}" : var.domain_name
  backend_domain_name  = var.backend_subdomain != "" && var.domain_name != "" ? "${var.backend_subdomain}.${var.domain_name}" : var.domain_name
  use_existing_cert    = var.certificate_arn != ""
  certificate_arn      = var.certificate_arn
}

# Route53 Hosted Zone Data Source
data "aws_route53_zone" "main" {
  count = var.enable_https && var.domain_name != "" && var.certificate_arn != "" ? 1 : 0
  name  = var.domain_name
}

# DNS A record pointing frontend to main ALB
resource "aws_route53_record" "frontend" {
  count   = var.enable_https && var.domain_name != "" && var.certificate_arn != "" ? 1 : 0
  zone_id = data.aws_route53_zone.main[0].zone_id
  name    = local.frontend_domain_name
  type    = "A"

  alias {
    name                   = aws_lb.main.dns_name
    zone_id                = aws_lb.main.zone_id
    evaluate_target_health = true
  }

  depends_on = [aws_lb.main]
}

# DNS A record pointing backend to backend ALB
resource "aws_route53_record" "backend" {
  count   = var.enable_https && var.domain_name != "" && var.certificate_arn != "" ? 1 : 0
  zone_id = data.aws_route53_zone.main[0].zone_id
  name    = local.backend_domain_name
  type    = "A"

  alias {
    name                   = aws_lb.backend_internal.dns_name
    zone_id                = aws_lb.backend_internal.zone_id
    evaluate_target_health = true
  }

  depends_on = [aws_lb.backend_internal]
}