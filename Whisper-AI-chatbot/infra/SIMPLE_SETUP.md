# Simple Local Development Setup

This configuration is optimized for local development with minimal complexity. All Route53, ACM, and HTTPS configurations are disabled by default.

## 🚀 **Quick Start**

### **1. Deploy Infrastructure**
```bash
cd infra
terraform init
terraform apply
```

### **2. Access Application**
```bash
# Get application URL
terraform output application_url
# Output: http://whisper-ai-dev-alb-xxxxx.ap-southeast-2.elb.amazonaws.com

# Test application
curl $(terraform output -raw application_url)
```

## 📋 **Current Configuration**

### **Enabled Services**:
- ✅ **Application Load Balancer** (HTTP only)
- ✅ **ECS Fargate Services** (Frontend & Backend)
- ✅ **VPC & Networking** (Public subnets)
- ✅ **DynamoDB Tables** (Users & Sessions)
- ✅ **CloudWatch Logging**
- ✅ **Service Discovery** (Internal communication)

### **Disabled Services**:
- ❌ **HTTPS/SSL** (No certificates required)
- ❌ **Route53** (No DNS management)
- ❌ **ACM Certificates** (No SSL certificates)
- ❌ **Domain Configuration** (Uses ALB DNS directly)

## 🔧 **Configuration Details**

### **Default Settings**:
```hcl
# terraform.tfvars
aws_region   = "ap-southeast-2"
project_name = "whisper-ai"
environment  = "dev"
ui_port      = 5174
backend_port = 8000

# HTTPS disabled
enable_https    = false
domain_name     = ""
subdomain       = ""
certificate_arn = ""
```

### **Infrastructure Components**:

| Component | Configuration | Access |
|-----------|---------------|---------|
| **Frontend** | ECS Fargate (Port 5174) | Via ALB HTTP |
| **Backend** | ECS Fargate (Port 8000) | Via Service Discovery |
| **Load Balancer** | HTTP only (Port 80) | Public internet |
| **Database** | DynamoDB | Internal access |
| **Networking** | Public subnets | Internet gateway |

## 🌐 **Access URLs**

### **After Deployment**:
```bash
# Primary application URL
terraform output application_url
# Example: http://whisper-ai-dev-alb-1234567890.ap-southeast-2.elb.amazonaws.com

# Backend service discovery (internal)
terraform output backend_service_discovery_url
# Example: http://backend.whisper-ai-dev.local:8000
```

## 🔍 **Testing Deployment**

### **Run Tests**:
```bash
# Run comprehensive deployment tests
./test-deployment.sh

# Test specific environment
./test-deployment.sh -e dev

# Test with custom timeout
./test-deployment.sh -t 600
```

### **Manual Testing**:
```bash
# Get ALB URL
ALB_URL=$(terraform output -raw application_url)

# Test frontend
curl -I $ALB_URL

# Test health endpoint (if available)
curl $ALB_URL/health

# Check ECS services
aws ecs describe-services --cluster whisper-ai-dev-cluster --services whisper-ai-dev-ui-service
```

## 💰 **Cost Optimization**

### **Estimated Monthly Costs**:
- **ALB**: ~$22/month
- **ECS Fargate**: ~$30/month (2 tasks each service)
- **DynamoDB**: ~$5/month (on-demand)
- **VPC**: Free tier eligible
- **CloudWatch**: ~$3/month
- **Total**: ~$60/month

### **Cost Savings vs Full Setup**:
- ❌ **No Route53 costs** ($0.50/month + queries)
- ❌ **No certificate costs** (ACM is free but saves complexity)
- ❌ **No additional HTTPS processing**

## 🛠️ **Development Workflow**

### **1. Code Changes**:
```bash
# Make changes to frontend/backend
git commit -am "Update feature"
git push origin main
```

### **2. CI/CD Deployment**:
```bash
# CircleCI automatically:
# 1. Builds Docker images
# 2. Pushes to ECR
# 3. Updates ECS services
# 4. Runs deployment tests
```

### **3. Manual Deployment**:
```bash
# If needed, deploy manually
cd infra
terraform apply
```

## 🔄 **Enabling HTTPS Later**

When ready for production with HTTPS:

### **1. Update Configuration**:
```hcl
# terraform.tfvars
enable_https    = true
domain_name     = "yourdomain.com"
subdomain       = "app"
certificate_arn = ""  # Auto-create or provide existing
```

### **2. Uncomment ACM Resources**:
Edit `infra/acm.tf` and uncomment the Route53 and ACM resources.

### **3. Deploy**:
```bash
terraform apply
```

## 🚨 **Troubleshooting**

### **Common Issues**:

#### 1. **ALB Not Responding**
```bash
# Check target group health
aws elbv2 describe-target-health --target-group-arn <target-group-arn>

# Check ECS service status
aws ecs describe-services --cluster whisper-ai-dev-cluster --services whisper-ai-dev-ui-service
```

#### 2. **Service Discovery Issues**
```bash
# Check service discovery namespace
aws servicediscovery list-namespaces

# Check backend service registration
aws servicediscovery list-services
```

#### 3. **Container Issues**
```bash
# Check container logs
aws logs describe-log-groups --log-group-name-prefix "/ecs/whisper-ai-dev"

# Get recent logs
aws logs tail /ecs/whisper-ai-dev --follow
```

## 📚 **Additional Resources**

- **Test Script**: `./test-deployment.sh` - Comprehensive deployment testing
- **CI/CD Script**: `./ci-deploy.sh` - Automated deployment script
- **Local Development**: `../LOCAL_DEVELOPMENT.md` - Local setup guide
- **HTTPS Setup**: `../HTTPS_SETUP.md` - Future HTTPS configuration

## 🎯 **Next Steps**

1. **Deploy**: Run `terraform apply`
2. **Test**: Use `./test-deployment.sh`
3. **Access**: Visit the ALB URL
4. **Develop**: Make changes and redeploy
5. **Scale**: Add HTTPS when ready for production