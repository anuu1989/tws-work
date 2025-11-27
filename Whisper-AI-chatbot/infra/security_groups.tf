# ALB Security Group (Public) - with IP allowlisting
resource "aws_security_group" "alb" {
  name_prefix = "${var.project_name}-${var.environment}-alb-"
  vpc_id      = aws_vpc.main.id

  # HTTP ingress - conditional on IP allowlisting
  # Combines user IPs with Twilio IPs when allowlisting is enabled
  ingress {
    from_port = 80
    to_port   = 80
    protocol  = "tcp"
    cidr_blocks = var.enable_ip_allowlisting && length(var.allowed_ip_addresses) > 0 ? concat(
      var.allowed_ip_addresses,
      var.twilio_ip_addresses
    ) : ["0.0.0.0/0"]
    description = var.enable_ip_allowlisting ? "HTTP traffic from allowed IPs and Twilio" : "HTTP traffic from anywhere"
  }

  # HTTPS ingress - conditional on IP allowlisting
  # Combines user IPs with Twilio IPs when allowlisting is enabled
  ingress {
    from_port = 443
    to_port   = 443
    protocol  = "tcp"
    cidr_blocks = var.enable_ip_allowlisting && length(var.allowed_ip_addresses) > 0 ? concat(
      var.allowed_ip_addresses,
      var.twilio_ip_addresses
    ) : ["0.0.0.0/0"]
    description = var.enable_ip_allowlisting ? "HTTPS traffic from allowed IPs and Twilio" : "HTTPS traffic from anywhere"
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
    description = "All outbound traffic"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-alb-sg"
  }
}

# Backend ALB Security Group (Internet-facing) - with IP allowlisting
resource "aws_security_group" "backend_alb" {
  name_prefix = "${var.project_name}-${var.environment}-backend-alb-"
  vpc_id      = aws_vpc.main.id

  # HTTP from internet - conditional on IP allowlisting
  # Combines user IPs with Twilio IPs when allowlisting is enabled
  ingress {
    from_port = 80
    to_port   = 80
    protocol  = "tcp"
    cidr_blocks = var.enable_ip_allowlisting && length(var.allowed_ip_addresses) > 0 ? concat(
      var.allowed_ip_addresses,
      var.twilio_ip_addresses
    ) : ["0.0.0.0/0"]
    description = var.enable_ip_allowlisting ? "HTTP from allowed IPs and Twilio" : "HTTP from internet"
  }

  # HTTPS from internet - conditional on IP allowlisting
  # Combines user IPs with Twilio IPs when allowlisting is enabled
  ingress {
    from_port = 443
    to_port   = 443
    protocol  = "tcp"
    cidr_blocks = var.enable_ip_allowlisting && length(var.allowed_ip_addresses) > 0 ? concat(
      var.allowed_ip_addresses,
      var.twilio_ip_addresses
    ) : ["0.0.0.0/0"]
    description = var.enable_ip_allowlisting ? "HTTPS from allowed IPs and Twilio" : "HTTPS from internet"
  }

  # Always allow from VPC (internal communication)
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.main.cidr_block]
    description = "HTTP from VPC"
  }

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.main.cidr_block]
    description = "HTTPS from VPC"
  }

  # Always allow from UI service (internal communication)
  ingress {
    from_port       = 80
    to_port         = 80
    protocol        = "tcp"
    security_groups = [aws_security_group.ui_service.id]
    description     = "HTTP from UI service"
  }

  ingress {
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    security_groups = [aws_security_group.ui_service.id]
    description     = "HTTPS from UI service"
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
    description = "All outbound traffic"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-alb-sg"
  }
}

# UI Service Security Group
resource "aws_security_group" "ui_service" {
  name_prefix = "${var.project_name}-${var.environment}-ui-"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = var.ui_port
    to_port         = var.ui_port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-ui-sg"
  }
}

# Backend Service Security Group (Enhanced Security)
resource "aws_security_group" "backend_service" {
  name_prefix = "${var.project_name}-${var.environment}-backend-"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = var.backend_port
    to_port         = var.backend_port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
    description     = "HTTP from public ALB"
  }

  ingress {
    from_port       = var.backend_port
    to_port         = var.backend_port
    protocol        = "tcp"
    security_groups = [aws_security_group.backend_alb.id]
    description     = "HTTP from backend ALB"
  }

  ingress {
    from_port       = var.backend_port
    to_port         = var.backend_port
    protocol        = "tcp"
    security_groups = [aws_security_group.ui_service.id]
    description     = "HTTP from UI service"
  }

  # Restricted egress rules for better security
  egress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTPS outbound (for API calls to Groq, OpenAI, Anthropic)"
  }

  egress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTP outbound (for health checks and redirects)"
  }

  egress {
    from_port   = 53
    to_port     = 53
    protocol    = "udp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "DNS resolution (for api.groq.com, etc.)"
  }

  egress {
    from_port   = 53
    to_port     = 53
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "DNS resolution TCP (for api.groq.com, etc.)"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-sg"
  }
}

# ECS Security Group (Legacy - keeping for compatibility)
resource "aws_security_group" "ecs" {
  name_prefix = "${var.project_name}-${var.environment}-ecs-"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = var.ui_port
    to_port         = var.ui_port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-ecs-sg"
  }
}

# (ngrok SG removed)
