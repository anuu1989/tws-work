# ECS UI-Backend Architecture

This document explains how the UI and Backend services are connected within the same ECS cluster.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Internet Gateway                          │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                Application Load Balancer                    │
│                    (Port 80 HTTP)                          │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                  UI Service (ECS)                          │
│                 nginx:alpine                               │
│                 Port: 5174                                 │
│                 Tasks: 2                                   │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ Service Discovery
                      │ backend.whisper-ai-dev.local:8080
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                Backend Service (ECS)                       │
│                 httpd:alpine                               │
│                 Port: 8000                                 │
│                 Tasks: 2                                   │
└─────────────────────────────────────────────────────────────┘
```

## 🔗 Service Connectivity

### Service Discovery
- **Private DNS Namespace**: `whisper-ai-dev.local`
- **Backend Service URL**: `http://backend.whisper-ai-dev.local:8000`
- **UI Environment Variable**: `BACKEND_URL=http://backend.whisper-ai-dev.local:8000`

### Network Security
- **UI Security Group**: Allows inbound traffic from ALB on port 5174
- **Backend Security Group**: Allows inbound traffic from UI service on port 8000
- **Service-to-Service**: UI can reach Backend via private DNS

## 📋 Service Configuration

### UI Service
```json
{
  "name": "ui-container",
  "image": "nginx:alpine",
  "portMappings": [
    {
      "containerPort": 5174,
      "protocol": "tcp"
    }
  ],
  "environment": [
    {
      "name": "BACKEND_URL",
      "value": "http://backend.whisper-ai-dev.local:8000"
    },
    {
      "name": "PORT",
      "value": "5174"
    }
  ]
}
```

### Backend Service
```json
{
  "name": "backend-container",
  "image": "httpd:alpine",
  "portMappings": [
    {
      "containerPort": 8000,
      "protocol": "tcp"
    }
  ],
  "environment": [
    {
      "name": "PORT",
      "value": "8000"
    }
  ]
}
```

## 🛡️ Security Groups

### UI Service Security Group
- **Inbound**: Port 5174 from ALB Security Group
- **Outbound**: All traffic (for backend communication)

### Backend Service Security Group
- **Inbound**: Port 8000 from UI Service Security Group
- **Outbound**: All traffic (for external dependencies)

### ALB Security Group
- **Inbound**: Port 80 from Internet (0.0.0.0/0)
- **Outbound**: All traffic

## 🔄 Communication Flow

1. **External Request**: User → ALB (Port 80)
2. **Load Balancing**: ALB → UI Service (Port 5174)
3. **Service Discovery**: UI Service → Backend Service (via DNS)
4. **Backend Call**: UI → `backend.whisper-ai-dev.local:8000`
5. **Response**: Backend → UI → ALB → User

## 🚀 Deployment

### Infrastructure Deployment
```bash
cd infra
./deploy.sh
```

### Service URLs
- **Public UI**: `http://<alb-dns-name>`
- **Internal Backend**: `http://backend.whisper-ai-dev.local:8000`

## 🔧 Configuration Variables

| Variable | Description | Default | Usage |
|----------|-------------|---------|-------|
| `ui_port` | UI container port | 5174 | ALB target group |
| `backend_port` | Backend container port | 8000 | Service discovery |
| `project_name` | Project identifier | whisper-ai | DNS namespace |
| `environment` | Environment name | dev | DNS namespace |

## 📊 Monitoring

### CloudWatch Logs
- **Log Group**: `/ecs/whisper-ai-dev`
- **UI Logs**: Stream prefix `ui`
- **Backend Logs**: Stream prefix `backend`

### Health Checks
- **UI Health Check**: ALB → UI Service (Port 5174, Path `/`)
- **Backend Health Check**: Service Discovery health checks

## 🔍 Troubleshooting

### Common Issues

1. **UI Can't Reach Backend**
   ```bash
   # Check service discovery
   aws servicediscovery list-services
   
   # Check security groups
   aws ec2 describe-security-groups --group-names "*backend*"
   ```

2. **DNS Resolution Issues**
   ```bash
   # Test from UI container
   nslookup backend.whisper-ai-dev.local
   
   # Check namespace
   aws servicediscovery list-namespaces
   ```

3. **Port Connectivity**
   ```bash
   # Test from UI container
   telnet backend.whisper-ai-dev.local 8000
   
   # Check backend service
   curl http://backend.whisper-ai-dev.local:8000/health
   ```

### Debug Commands

```bash
# Get service details
aws ecs describe-services --cluster whisper-ai-dev-cluster --services ui-service backend-service

# Check task health
aws ecs list-tasks --cluster whisper-ai-dev-cluster --service-name backend-service

# View logs
aws logs get-log-events --log-group-name /ecs/whisper-ai-dev --log-stream-name backend/backend-container/task-id
```

## 🔄 Scaling

### Horizontal Scaling
```hcl
# Increase task count
resource "aws_ecs_service" "ui_service" {
  desired_count = 4  # Scale UI
}

resource "aws_ecs_service" "backend_service" {
  desired_count = 3  # Scale Backend
}
```

### Vertical Scaling
```hcl
# Increase resources
resource "aws_ecs_task_definition" "backend_service" {
  cpu    = "512"   # Increase CPU
  memory = "1024"  # Increase Memory
}
```

## 🔐 Security Best Practices

1. **Network Isolation**: Backend not accessible from internet
2. **Security Groups**: Restrictive inbound rules
3. **Service Discovery**: Private DNS resolution
4. **Encryption**: Enable encryption in transit
5. **IAM Roles**: Least privilege access

## 📚 Additional Resources

- [AWS ECS Service Discovery](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-discovery.html)
- [ECS Networking](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-networking.html)
- [ALB Target Groups](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-target-groups.html)