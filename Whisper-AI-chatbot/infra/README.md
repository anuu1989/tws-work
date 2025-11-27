# AWS Infrastructure with Terraform

This directory contains Terraform configuration for deploying a complete AWS infrastructure stack including ECS, ALB, DynamoDB, and VPC components.

## 🏗️ Architecture Overview

The infrastructure deploys the following AWS resources:

```
┌─────────────────────────────────────────────────────────────┐
│                        Internet Gateway                      │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Application Load Balancer                   │
│                    (Port 80 HTTP)                          │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    ECS Fargate Service                      │
│              (2 tasks across 2 AZs)                        │
│                   nginx:alpine                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    DynamoDB Tables                          │
│                 ┌─────────────────┐                        │
│                 │  Users Table    │                        │
│                 └─────────────────┘                        │
│                 ┌─────────────────┐                        │
│                 │ Sessions Table  │                        │
│                 └─────────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

### Infrastructure Components

- **VPC**: Custom VPC with public subnets across 2 availability zones
- **ECS Cluster**: Fargate-based cluster running UI and Backend services
- **UI Service**: Frontend application (nginx:alpine) accessible via ALB
- **Backend Service**: API service with optimized resource allocation:
  - **CPU**: 1024 (1 vCPU) - sufficient for concurrent audio processing and transcription
  - **Memory**: 2048 MB (2 GB) - sufficient for multiple concurrent 25MB audio files and NumPy/scipy operations
  - **Task Count**: 1 task (for WebSocket session consistency with in-memory state)
- **Service Discovery**: Private DNS namespace for service-to-service communication
- **Application Load Balancer**: Internet-facing ALB with sticky sessions enabled for WebSocket support
- **DynamoDB Tables**: Two tables for users and sessions data
- **Security Groups**: Layered security groups for ALB, UI, and Backend services
- **IAM Roles**: ECS execution roles with appropriate permissions
- **CloudWatch**: Log groups for ECS container logging

## 📁 File Structure

```
infra/
├── main.tf                     # Provider configuration and data sources
├── variables.tf                # Input variables with defaults
├── vpc.tf                      # VPC, subnets, IGW, and routing
├── security_groups.tf          # Security groups for ALB and ECS
├── ecs.tf                      # ECS cluster, task definition, and service
├── iam.tf                      # IAM roles and policies
├── alb.tf                      # Application Load Balancer configuration
├── dynamodb.tf                 # DynamoDB tables
├── outputs.tf                  # Output values
├── terraform.tfvars.example    # Example variables file
├── deploy.sh                   # Local deployment script
├── ci-deploy.sh               # CI/CD deployment script
├── .github-workflows-example.yml # GitHub Actions workflow template
└── README.md                   # This file
```

## 🚀 Quick Start

### Prerequisites

- **AWS CLI** configured with appropriate credentials
- **Terraform** >= 1.0 installed
- **Bash** shell (for deployment scripts)

### Local Deployment

1. **Clone and navigate to infra directory**
   ```bash
   cd infra
   ```

2. **Run the deployment script**
   ```bash
   ./deploy.sh
   ```
   
   The script will:
   - Check prerequisites
   - Create terraform.tfvars from example
   - Initialize Terraform
   - Run plan and apply with confirmation

3. **Access your application**
   ```bash
   # Get the ALB DNS name from outputs
   terraform output alb_dns_name
   ```

## 🛠️ Deployment Scripts

### Local Development Script (`deploy.sh`)

Enhanced interactive script with comprehensive validation and testing:

```bash
# Basic deployment (plan + apply with confirmation)
./deploy.sh

# Plan only
./deploy.sh -a plan

# Auto-approve apply
./deploy.sh -a apply -y

# Destroy infrastructure
./deploy.sh -a destroy -y

# Custom environment and region
./deploy.sh -e staging -r us-west-2

# Skip validation checks (faster deployment)
./deploy.sh --skip-validation

# Show help
./deploy.sh -h
```

**Script Options:**
- `-a, --action ACTION`: Action to perform (plan, apply, destroy) - default: apply
- `-y, --auto-approve`: Auto approve terraform apply/destroy
- `-e, --environment ENV`: Environment name - default: dev
- `-r, --region REGION`: AWS region - default: ap-southeast-2
- `--skip-validation`: Skip comprehensive validation checks
- `--skip-format`: Skip Terraform formatting checks
- `-h, --help`: Show help message

**Enhanced Features:**
- ✅ **Comprehensive Validation**: Security checks, best practices, formatting
- ✅ **Cost Estimation**: Monthly cost breakdown before deployment
- ✅ **AWS Environment Check**: Account verification and resource detection
- ✅ **Plan Analysis**: Resource change summary with counts
- ✅ **Post-deployment Info**: URLs, monitoring commands, cleanup instructions
- ✅ **Security Scanning**: Hardcoded secrets, open security groups detection
- ✅ **Best Practices**: Variable descriptions, resource tagging validation

### CI/CD Script (`ci-deploy.sh`)

Production-ready script with enterprise-grade validation and monitoring:

**Required Environment Variables:**
```bash
AWS_ACCESS_KEY_ID="your-access-key"
AWS_SECRET_ACCESS_KEY="your-secret-key"
TF_VAR_environment="dev"
TF_VAR_aws_region="ap-southeast-2"
```

**Optional Environment Variables:**
```bash
TF_VAR_project_name="sample-app"        # default: sample-app
TF_VAR_ui_port=3000                     # default: 3000
TF_VAR_backend_port=8080                # default: 8080
ACTION="apply"                          # default: apply
TERRAFORM_VERSION="1.6.0"              # default: 1.6.0
SKIP_VALIDATION="false"                 # default: false
ENABLE_COST_ESTIMATION="true"           # default: true
```

**Usage Examples:**
```bash
# Plan infrastructure
ACTION=plan ./ci-deploy.sh

# Deploy infrastructure
ACTION=apply ./ci-deploy.sh

# Destroy infrastructure
ACTION=destroy ./ci-deploy.sh

# Skip validation (faster CI)
SKIP_VALIDATION=true ACTION=apply ./ci-deploy.sh

# Show help
./ci-deploy.sh --help
```

**Enterprise CI Features:**
- ✅ **Strict Validation**: Enforced security policies, required tags, descriptions
- ✅ **Cost Control**: Environment-based cost limits and validation
- ✅ **Permission Verification**: AWS service permission testing
- ✅ **Post-deployment Validation**: Service health checks and connectivity tests
- ✅ **Compliance Checks**: Security groups, encryption, tagging standards
- ✅ **Automated Rollback**: Failure detection and cleanup procedures

## 🔧 Configuration

### Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `aws_region` | AWS region for deployment | `ap-southeast-2` | No |
| `project_name` | Name prefix for all resources | `sample-app` | No |
| `environment` | Environment name (dev/staging/prod) | `dev` | No |
| `ui_port` | Port for the UI container | `3000` | No |
| `backend_port` | Port for the backend container | `8080` | No |

### Customizing Variables

1. **Copy the example file:**
   ```bash
   cp terraform.tfvars.example terraform.tfvars
   ```

2. **Edit terraform.tfvars:**
   ```hcl
   aws_region     = "ap-southeast-2"
   project_name   = "my-app"
   environment    = "production"
   container_port = 8080
   ```

## 📊 Outputs

After successful deployment, the following outputs are available:

| Output | Description |
|--------|-------------|
| `alb_dns_name` | DNS name of the Application Load Balancer |
| `alb_zone_id` | Route53 zone ID of the ALB |
| `ecs_cluster_name` | Name of the ECS cluster |
| `backend_service_discovery_url` | Backend service discovery URL for UI connectivity |
| `ui_service_name` | Name of the UI ECS service |
| `backend_service_name` | Name of the backend ECS service |
| `dynamodb_users_table_name` | Name of the users DynamoDB table |
| `dynamodb_sessions_table_name` | Name of the sessions DynamoDB table |
| `vpc_id` | ID of the created VPC |

**View outputs:**
```bash
# All outputs
terraform output

# Specific output
terraform output alb_dns_name

# JSON format
terraform output -json
```

## 🔄 CI/CD Integration

### CircleCI Integration

The infrastructure is fully integrated with CircleCI for automated deployment and destruction.

**Deployment:**
- Automatically triggered on pushes to `main` branch
- Uses `ci-deploy.sh` script for deployment
- Includes post-deployment validation and testing

**Destruction:**
- Can be triggered via CircleCI API or Web UI
- Requires explicit `destroy-infrastructure: true` parameter
- Automatically prevents deployment jobs from running
- Only runs on protected branches (`main`, `develop`, `destroy-*`)

See [CircleCI Configuration](../.circleci/README.md) and [Destruction Guide](../docs/CIRCLECI_DESTROY.md) for details.

### GitHub Actions (Alternative)

1. **Copy the workflow template:**
   ```bash
   cp .github-workflows-example.yml ../.github/workflows/terraform.yml
   ```

2. **Configure repository secrets:**
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`

3. **Workflow triggers:**
   - **Pull Requests**: Runs `terraform plan`
   - **Push to main**: Runs `terraform apply`
   - **Manual dispatch**: Allows plan/apply/destroy actions

### Multi-Environment Support

The workflow supports deploying to multiple environments:

```yaml
strategy:
  matrix:
    environment: [dev, staging, prod]
```

Each environment can have different configurations:
- **dev**: ap-southeast-2 region
- **staging**: ap-southeast-2 region  
- **prod**: ap-southeast-1 region

## 🏷️ Resource Naming Convention

All resources follow a consistent naming pattern:
```
{project_name}-{environment}-{resource_type}
```

Examples:
- VPC: `sample-app-dev-vpc`
- ECS Cluster: `sample-app-dev-cluster`
- ALB: `sample-app-dev-alb`
- DynamoDB: `sample-app-dev-users`

## 🔒 Security Considerations

### Network Security
- **Public subnets**: Only for ALB and NAT gateways
- **Security groups**: Restrictive ingress rules
- **ALB**: Only accepts HTTP traffic on port 80
- **ECS**: Only accepts traffic from ALB security group
- **IP Allowlisting**: Optional IP-based access restrictions

### IAM Security
- **Least privilege**: ECS execution role has minimal required permissions
- **No hardcoded credentials**: Uses AWS provider authentication

### DynamoDB Security
- **Encryption**: Tables use AWS managed encryption
- **Access control**: Controlled via IAM roles

### IP Allowlisting

Restrict access to your application to specific IP addresses via CircleCI environment variables.

**Important:** IP allowlisting is managed exclusively through CircleCI. Local configuration is not supported.

**Quick Start:**
```bash
# Get your current IP
curl ifconfig.me

# Set CircleCI environment variables
circleci env set TF_VAR_enable_ip_allowlisting true --project your-project --org your-org
circleci env set ALLOWED_IP_ADDRESSES "203.0.113.50/32,198.51.100.0/24" --project your-project --org your-org

# Deploy
git push origin main
```

**Features:**
- ✅ **Security Group Level**: Network-layer filtering at ALB
- ✅ **WAF Level**: Application-layer filtering with IP sets
- ✅ **CircleCI Managed**: Update IPs without code changes
- ✅ **CIDR Support**: Single IPs or network ranges
- ✅ **Internal Access**: VPC traffic always allowed

**Common Commands:**
```bash
# View current IPs
circleci env get ALLOWED_IP_ADDRESSES --project your-project --org your-org

# Add more IPs (comma-separated)
circleci env set ALLOWED_IP_ADDRESSES "203.0.113.50/32,198.51.100.0/24,192.0.2.100/32" \
  --project your-project --org your-org

# Disable allowlisting
circleci env set TF_VAR_enable_ip_allowlisting false --project your-project --org your-org

# Deploy changes
git push origin main
```

**Documentation:**
- **Quick Start**: [../docs/CIRCLECI_IP_ALLOWLIST_QUICKSTART.md](../docs/CIRCLECI_IP_ALLOWLIST_QUICKSTART.md)
- **Complete Guide**: [../docs/CIRCLECI_IP_ALLOWLISTING.md](../docs/CIRCLECI_IP_ALLOWLISTING.md)
- **Monitoring**: Check WAF logs in CloudWatch for blocked requests

## 🧹 Cleanup

### Local Cleanup
```bash
# Interactive destroy
./deploy.sh -a destroy

# Auto-approve destroy
./deploy.sh -a destroy -y
```

### CI/CD Cleanup via CircleCI

The infrastructure can be destroyed via CircleCI pipeline. This is the recommended approach for production environments.

**Via CircleCI Web UI:**
1. Go to your CircleCI project
2. Click "Trigger Pipeline"
3. Add parameters:
   - `destroy-infrastructure`: `true`
   - `environment`: `dev` (or your target environment)
4. Click "Trigger Pipeline"

**Via CircleCI API:**
```bash
curl -X POST \
  https://circleci.com/api/v2/project/github/YOUR_ORG/YOUR_REPO/pipeline \
  -H "Circle-Token: YOUR_CIRCLE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "parameters": {
      "destroy-infrastructure": true,
      "environment": "dev"
    }
  }'
```

**Safety Features:**
- ✅ Only runs on `main`, `develop`, or `destroy-*` branches
- ✅ Requires explicit `destroy-infrastructure: true` parameter
- ✅ Automatically prevents deployment jobs from running
- ✅ Comprehensive warning messages before destruction

See [CircleCI Destruction Guide](../docs/CIRCLECI_DESTROY.md) for complete documentation.

### CI/CD Script Cleanup
```bash
ACTION=destroy ./ci-deploy.sh
```

### Manual Cleanup
```bash
terraform destroy -auto-approve
```

## 🐛 Troubleshooting

### Common Issues

1. **AWS Credentials Not Found**
   ```bash
   # Configure AWS CLI
   aws configure
   
   # Or set environment variables
   export AWS_ACCESS_KEY_ID="your-key"
   export AWS_SECRET_ACCESS_KEY="your-secret"
   ```

2. **Terraform Not Found**
   ```bash
   # Install Terraform (macOS)
   brew install terraform
   
   # Or download from https://terraform.io/downloads
   ```

3. **Permission Denied on Scripts**
   ```bash
   chmod +x deploy.sh ci-deploy.sh
   ```

4. **Resource Already Exists**
   ```bash
   # Import existing resource
   terraform import aws_vpc.main vpc-xxxxxxxxx
   
   # Or use different project_name/environment
   ```

### Debug Mode

Enable Terraform debug logging:
```bash
export TF_LOG=DEBUG
./deploy.sh -a plan
```

### State Management

For production environments, consider using remote state:

```hcl
terraform {
  backend "s3" {
    bucket = "your-terraform-state-bucket"
    key    = "infrastructure/terraform.tfstate"
    region = "ap-southeast-2"
  }
}
```

## 📚 Additional Resources

- [Terraform AWS Provider Documentation](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [AWS ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [AWS Application Load Balancer Documentation](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/)
- [AWS DynamoDB Documentation](https://docs.aws.amazon.com/dynamodb/)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `./deploy.sh -a plan`
5. Submit a pull request

## 📄 License

This infrastructure code is provided as-is for educational and development purposes.
## 🔗 
UI-Backend Connectivity

The infrastructure includes both UI and Backend services running in the same ECS cluster with secure service-to-service communication.

### Service Architecture
- **UI Service**: Publicly accessible via ALB, serves frontend application
- **Backend Service**: Private service accessible only from UI via service discovery
- **Service Discovery**: Uses AWS Cloud Map for DNS-based service discovery

### Communication Flow
1. **External**: Internet → ALB → UI Service (Port 3000)
2. **Internal**: UI Service → Backend Service (via `backend.project-env.local:8080`)

### Environment Variables
The UI container automatically receives:
```bash
BACKEND_URL=http://backend.whisper-ai-dev.local:8080
PORT=3000
```

### Security
- **UI Security Group**: Allows inbound from ALB only
- **Backend Security Group**: Allows inbound from UI service only
- **No Direct Internet Access**: Backend is not accessible from internet

### Documentation
- **Architecture Details**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **Configuration Examples**: [examples/ui-backend-config.md](examples/ui-backend-config.md)

### Testing Connectivity
```bash
# Get backend service URL
terraform output backend_service_discovery_url

# Test from UI container
curl http://backend.whisper-ai-dev.local:8080/health
```
##
# Validation Script (`validate.sh`)

Standalone comprehensive validation without deployment:

```bash
# Run all validation checks
./validate.sh

# Skip security checks
./validate.sh --skip-security

# Skip plan validation (faster)
./validate.sh --skip-plan

# Verbose output
./validate.sh -v

# Show help
./validate.sh -h
```

**Validation Features:**
- ✅ **Terraform Syntax**: Format and syntax validation
- ✅ **Security Analysis**: Secret detection, security group analysis
- ✅ **Best Practices**: Documentation, tagging, code quality
- ✅ **Plan Validation**: Resource change analysis
- ✅ **File Analysis**: Line length, file structure, complexity metrics

### Testing Script (`test-deployment.sh`)

Post-deployment testing and validation:

```bash
# Test default deployment
./test-deployment.sh

# Test specific environment
./test-deployment.sh -e staging

# Custom timeout
./test-deployment.sh -t 600

# Show help
./test-deployment.sh -h
```

**Testing Features:**
- ✅ **Service Health**: ECS cluster and service status validation
- ✅ **Connectivity**: ALB health checks and response testing
- ✅ **Database Access**: DynamoDB table accessibility
- ✅ **Service Discovery**: Internal service communication validation
- ✅ **Report Generation**: JSON test reports with timestamps

## 🔄 Complete Deployment Workflow

### Development Workflow
```bash
# 1. Validate infrastructure
./validate.sh

# 2. Deploy infrastructure
./deploy.sh -a apply

# 3. Test deployment
./test-deployment.sh

# 4. Monitor and iterate
aws logs tail /ecs/whisper-ai-dev --follow
```

### CI/CD Pipeline Workflow
```bash
# 1. Validate (strict mode)
SKIP_VALIDATION=false ./ci-deploy.sh plan

# 2. Deploy with validation
ACTION=apply ./ci-deploy.sh

# 3. Post-deployment testing
./test-deployment.sh -e $ENVIRONMENT

# 4. Generate reports
terraform output -json > deployment-outputs.json
```

### Emergency Procedures
```bash
# Quick rollback
./deploy.sh -a destroy -y

# Skip all validation (emergency only)
./deploy.sh --skip-validation --skip-format -a apply -y

# Force cleanup
terraform destroy -auto-approve
```## 🗄️ Re
mote State Backend

The infrastructure supports centralized state management using S3 and DynamoDB for team collaboration and production deployments.

### Backend Setup

#### 1. Deploy Backend Infrastructure
```bash
# Navigate to backend directory
cd infra/backend

# Setup backend resources
./setup-backend.sh -p whisper-ai -r ap-southeast-2 -y
```

#### 2. Migrate to Remote Backend
```bash
# Navigate back to main infra directory
cd ..

# Migrate existing state to remote backend
./scripts/migrate-to-remote-backend.sh -e dev
```

### Backend Features

- ✅ **S3 State Storage**: Centralized, versioned state files
- ✅ **DynamoDB Locking**: Prevents concurrent modifications
- ✅ **KMS Encryption**: State files encrypted at rest
- ✅ **Multi-Environment**: Separate state files per environment
- ✅ **Access Logging**: Complete audit trail
- ✅ **Lifecycle Policies**: Automatic cleanup of old versions

### Environment Configuration

The backend supports multiple environments with separate state files:

```bash
# Development
terraform init -backend-config=config/backend-dev.hcl

# Staging  
terraform init -backend-config=config/backend-staging.hcl

# Production
terraform init -backend-config=config/backend-prod.hcl
```

### Backend Resources Created

- **S3 Bucket**: `whisper-ai-terraform-state-xxxxxxxx`
- **DynamoDB Table**: `whisper-ai-terraform-state-lock`
- **KMS Key**: For encryption of state files
- **Access Logs Bucket**: For S3 access logging
- **CloudWatch Alarms**: For monitoring DynamoDB throttling

### Security Features

- **Encryption**: All data encrypted with customer-managed KMS keys
- **Access Control**: IAM policies prevent unauthorized access
- **Versioning**: Complete history of state changes
- **Public Access Block**: Prevents accidental exposure
- **Secure Transport**: HTTPS-only access enforced

### Backup and Recovery

- **S3 Versioning**: Automatic versioning of state files
- **Point-in-Time Recovery**: DynamoDB PITR enabled
- **Cross-Region Backup**: Optional replication
- **Lifecycle Management**: Automatic cleanup of old versions

For detailed backend documentation, see [backend/README.md](backend/README.md).