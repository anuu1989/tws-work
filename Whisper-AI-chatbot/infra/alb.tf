# Application Load Balancer
resource "aws_lb" "main" {
  name               = "${var.project_name}-${var.environment}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = aws_subnet.public[*].id

  enable_deletion_protection = false

  # Increase idle timeout for WebSocket connections (default is 60s)
  idle_timeout = 3600 # 1 hour - matches WebSocket connection lifetime

  tags = {
    Name = "${var.project_name}-${var.environment}-alb"
  }
}

# UI Target Group
resource "aws_lb_target_group" "ui_service" {
  name        = "${var.project_name}-${var.environment}-ui"
  port        = var.ui_port
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"

  health_check {
    enabled             = true
    healthy_threshold   = 2
    interval            = 35
    matcher             = "200"
    path                = "/"
    port                = "traffic-port"
    protocol            = "HTTP"
    timeout             = 30
    unhealthy_threshold = 5
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-ui-tg"
  }
}

# Backend Target Group
resource "aws_lb_target_group" "backend_service" {
  name        = "${var.project_name}-${var.environment}-be"
  port        = var.backend_port
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"

  # CRITICAL: Enable HTTP/1.1 for WebSocket upgrade support
  protocol_version = "HTTP1"

  health_check {
    enabled             = true
    healthy_threshold   = 2
    interval            = 35
    matcher             = "200"
    path                = "/api/v1/health"
    port                = "traffic-port"
    protocol            = "HTTP"
    timeout             = 30
    unhealthy_threshold = 5
  }

  # Enable sticky sessions for WebSocket connection affinity
  # This ensures clients maintain connections to the same backend task
  stickiness {
    type            = "lb_cookie"
    cookie_duration = 86400 # 24 hours
    enabled         = true  # Enable for WebSocket session consistency
  }

  # Connection draining for graceful shutdowns
  deregistration_delay = 30

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-tg"
  }
}

# HTTP Listener with conditional behavior
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = "80"
  protocol          = "HTTP"

  # Redirect to HTTPS if enabled and certificate is available, otherwise forward to UI
  default_action {
    type = var.enable_https && var.certificate_arn != "" ? "redirect" : "forward"

    dynamic "redirect" {
      for_each = var.enable_https && var.certificate_arn != "" ? [1] : []
      content {
        port        = "443"
        protocol    = "HTTPS"
        status_code = "HTTP_301"
      }
    }

    target_group_arn = var.enable_https && var.certificate_arn != "" ? null : aws_lb_target_group.ui_service.arn
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-http-listener"
  }
}

# HTTPS Listener with path-based routing (only if HTTPS is enabled and certificate is provided)
resource "aws_lb_listener" "https" {
  count             = var.enable_https && var.certificate_arn != "" ? 1 : 0
  load_balancer_arn = aws_lb.main.arn
  port              = "443"
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS-1-2-2017-01"
  certificate_arn   = var.certificate_arn

  # Default action forwards to UI
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.ui_service.arn
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-https-listener"
  }
}

# Backend API Listener Rule for HTTPS
resource "aws_lb_listener_rule" "backend_api_https" {
  count        = var.enable_https && var.certificate_arn != "" ? 1 : 0
  listener_arn = aws_lb_listener.https[0].arn
  priority     = 100

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_service.arn
  }

  condition {
    path_pattern {
      values = ["/api/*"]
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-rule-https"
  }
}

# Backend API Listener Rule for HTTP (when HTTPS is disabled)
resource "aws_lb_listener_rule" "backend_api_http" {
  count        = var.enable_https ? 0 : 1
  listener_arn = aws_lb_listener.http.arn
  priority     = 100

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_service.arn
  }

  condition {
    path_pattern {
      values = ["/api/*"]
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-rule-http"
  }
}

# WebSocket Listener Rule for HTTPS - Forward /ws/* to backend with WebSocket support
resource "aws_lb_listener_rule" "websocket_https" {
  count        = var.enable_https && var.certificate_arn != "" ? 1 : 0
  listener_arn = aws_lb_listener.https[0].arn
  priority     = 90 # Higher priority than /api/* to catch WebSocket upgrades first

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_service.arn
  }

  condition {
    path_pattern {
      values = ["/ws/*"]
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-websocket-rule-https"
  }
}

# WebSocket Listener Rule for HTTP (when HTTPS is disabled)
resource "aws_lb_listener_rule" "websocket_http" {
  count        = var.enable_https ? 0 : 1
  listener_arn = aws_lb_listener.http.arn
  priority     = 90 # Higher priority than /api/* to catch WebSocket upgrades first

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_service.arn
  }

  condition {
    path_pattern {
      values = ["/ws/*"]
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-websocket-rule-http"
  }
}

# Twilio path routing (HTTPS): forward /twilio/* to backend
resource "aws_lb_listener_rule" "backend_twilio_https" {
  count        = var.enable_https && var.certificate_arn != "" ? 1 : 0
  listener_arn = aws_lb_listener.backend_internal_https[0].arn
  priority     = 110

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_internal.arn
  }

  condition {
    path_pattern {
      values = ["/api/*"]
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-api-rule-https"
  }
}

# Twilio path routing (HTTP when HTTPS is disabled): forward /twilio/* to backend
resource "aws_lb_listener_rule" "backend_twilio_http" {
  count        = var.enable_https ? 0 : 1
  listener_arn = aws_lb_listener.backend_internal_http.arn
  priority     = 110

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_internal.arn
  }

  condition {
    path_pattern {
      values = ["/api/*"]
    }
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-api-rule-http"
  }
}

# Note: Rate limiting is handled by WAF instead of ALB listener rules
# ALB listener rules don't support dynamic rate limiting effectively

# Dedicated Backend Load Balancer (Internet-facing)
resource "aws_lb" "backend_internal" {
  name               = "${var.project_name}-${var.environment}-backend-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.backend_alb.id]
  subnets            = aws_subnet.public[*].id

  enable_deletion_protection = false

  # Increase idle timeout for WebSocket connections (default is 60s)
  idle_timeout = 3600 # 1 hour - matches WebSocket connection lifetime

  # Access logs for monitoring
  access_logs {
    bucket  = aws_s3_bucket.alb_logs.bucket
    prefix  = "backend-alb"
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-alb"
  }
}

# Backend Internal Target Group
resource "aws_lb_target_group" "backend_internal" {
  name        = "${var.project_name}-${var.environment}-be-int"
  port        = var.backend_port
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"

  # CRITICAL: Enable HTTP/1.1 for WebSocket upgrade support
  protocol_version = "HTTP1"

  health_check {
    enabled             = true
    healthy_threshold   = 2
    interval            = 35
    matcher             = "200"
    path                = "/api/v1/health"
    port                = "traffic-port"
    protocol            = "HTTP"
    timeout             = 30
    unhealthy_threshold = 5
  }

  # Enable sticky sessions for WebSocket connection affinity
  # This ensures clients maintain connections to the same backend task
  stickiness {
    type            = "lb_cookie"
    cookie_duration = 86400 # 24 hours
    enabled         = true  # Enable for WebSocket session consistency
  }

  # Connection draining
  deregistration_delay = 30

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-internal-tg"
  }
}

# Backend Internal HTTP Listener (always available for internal communication)
resource "aws_lb_listener" "backend_internal_http" {
  load_balancer_arn = aws_lb.backend_internal.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_internal.arn
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-internal-http"
  }
}

# Backend Internal HTTPS Listener (only if HTTPS is enabled and certificate is provided)
resource "aws_lb_listener" "backend_internal_https" {
  count             = var.enable_https && var.certificate_arn != "" ? 1 : 0
  load_balancer_arn = aws_lb.backend_internal.arn
  port              = "443"
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS-1-2-2017-01"
  certificate_arn   = var.certificate_arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend_internal.arn
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-internal-https"
  }
}

# S3 Bucket for ALB Access Logs
resource "aws_s3_bucket" "alb_logs" {
  bucket        = "${var.project_name}-${var.environment}-alb-logs-${random_string.bucket_suffix.result}"
  force_destroy = true

  tags = {
    Name = "${var.project_name}-${var.environment}-alb-logs"
  }
}

resource "aws_s3_bucket_versioning" "alb_logs" {
  bucket = aws_s3_bucket.alb_logs.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "alb_logs" {
  bucket = aws_s3_bucket.alb_logs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "alb_logs" {
  bucket = aws_s3_bucket.alb_logs.id

  rule {
    id     = "log_retention"
    status = "Enabled"

    filter {
      prefix = ""
    }

    expiration {
      days = 30
    }

    noncurrent_version_expiration {
      noncurrent_days = 7
    }
  }
}

resource "aws_s3_bucket_policy" "alb_logs" {
  bucket = aws_s3_bucket.alb_logs.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = "arn:aws:iam::${data.aws_elb_service_account.main.id}:root"
        }
        Action   = "s3:PutObject"
        Resource = "${aws_s3_bucket.alb_logs.arn}/*"
      },
      {
        Effect = "Allow"
        Principal = {
          Service = "delivery.logs.amazonaws.com"
        }
        Action   = "s3:PutObject"
        Resource = "${aws_s3_bucket.alb_logs.arn}/*"
        Condition = {
          StringEquals = {
            "s3:x-amz-acl" = "bucket-owner-full-control"
          }
        }
      }
    ]
  })
}

data "aws_elb_service_account" "main" {}

resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
}