# ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-${var.environment}-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-cluster"
  }
}

# Service Discovery Namespace
resource "aws_service_discovery_private_dns_namespace" "main" {
  name        = "${var.project_name}-${var.environment}.local"
  description = "Private DNS namespace for service discovery"
  vpc         = aws_vpc.main.id

  tags = {
    Name = "${var.project_name}-${var.environment}-namespace"
  }
}

# Backend Service Discovery
resource "aws_service_discovery_service" "backend" {
  name = "backend"

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id

    dns_records {
      ttl  = 10
      type = "A"
    }

    routing_policy = "MULTIVALUE"
  }

  health_check_custom_config {
    failure_threshold = 1
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-discovery"
  }
}

# Backend Task Definition
resource "aws_ecs_task_definition" "backend_service" {
  family                   = "${var.project_name}-${var.environment}-backend"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "1024" # 1 vCPU - sufficient for concurrent audio processing and transcription
  memory                   = "2048" # 2 GB - sufficient for multiple concurrent 25MB audio files and NumPy/scipy operations
  execution_role_arn       = aws_iam_role.ecs_execution_role.arn
  task_role_arn            = aws_iam_role.ecs_task_role.arn

  container_definitions = jsonencode([
    {
      name  = "backend-container"
      image = "${var.ecr_registry}/whisper-ai-backend:${var.image_tag}"
      portMappings = [
        {
          containerPort = var.backend_port
          protocol      = "tcp"
        }
      ]
      essential = true
      environment = [
        {
          name  = "PORT"
          value = tostring(var.backend_port)
        },
        {
          name  = "ADDITIONAL_CORS_ORIGINS"
          value = var.enable_https && var.certificate_arn != "" && var.domain_name != "" ? "https://${var.subdomain}.${var.domain_name}" : (var.enable_https && var.certificate_arn != "" ? "https://${aws_lb.main.dns_name}" : "http://${aws_lb.main.dns_name}")
        },
        {
          name  = "SERVICE_DISCOVERY_URL"
          value = "http://backend.${var.project_name}-${var.environment}.local:${var.backend_port}"
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "backend"
        }
      }
    }
  ])

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-task"
  }
}

# Backend ECS Service
resource "aws_ecs_service" "backend_service" {
  name            = "${var.project_name}-${var.environment}-backend-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.backend_service.arn
  desired_count   = 1 # Single task with increased resources for optimal performance
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.backend_service.id]
    assign_public_ip = false
  }

  # Connect to both public and internal load balancers
  load_balancer {
    target_group_arn = aws_lb_target_group.backend_service.arn
    container_name   = "backend-container"
    container_port   = var.backend_port
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.backend_internal.arn
    container_name   = "backend-container"
    container_port   = var.backend_port
  }

  service_registries {
    registry_arn = aws_service_discovery_service.backend.arn
  }

  # Deployment configuration is handled by ECS service defaults
  # For zero-downtime deployments, ECS will automatically manage rolling updates

  depends_on = [
    aws_lb_listener.http,
    aws_lb_listener.backend_internal_http
  ]

  tags = {
    Name = "${var.project_name}-${var.environment}-backend-service"
  }
}

# UI Task Definition
resource "aws_ecs_task_definition" "ui_service" {
  family                   = "${var.project_name}-${var.environment}-ui"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_execution_role.arn
  task_role_arn            = aws_iam_role.ecs_task_role.arn

  container_definitions = jsonencode([
    {
      name  = "ui-container"
      image = "${var.ecr_registry}/whisper-ai-frontend:${var.image_tag}"
      portMappings = [
        {
          containerPort = var.ui_port
          protocol      = "tcp"
        }
      ]
      essential = true
      environment = [
        {
          name  = "VITE_BACKEND_URL"
          value = var.enable_https && var.certificate_arn != "" && var.domain_name != "" ? "https://${var.backend_subdomain}.${var.domain_name}" : (var.enable_https ? "https://${aws_lb.backend_internal.dns_name}" : "http://${aws_lb.backend_internal.dns_name}")
        },
        {
          name  = "PORT"
          value = tostring(var.ui_port)
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ui"
        }
      }
    }
  ])

  tags = {
    Name = "${var.project_name}-${var.environment}-ui-task"
  }
}

# UI ECS Service
resource "aws_ecs_service" "ui_service" {
  name            = "${var.project_name}-${var.environment}-ui-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.ui_service.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.ui_service.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.ui_service.arn
    container_name   = "ui-container"
    container_port   = var.ui_port
  }

  depends_on = [aws_lb_listener.http]

  tags = {
    Name = "${var.project_name}-${var.environment}-ui-service"
  }
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "ecs" {
  name              = "/ecs/${var.project_name}-${var.environment}"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-${var.environment}-logs"
  }
}
