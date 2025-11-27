# 🚀 CI/CD Pipeline Documentation

This document provides comprehensive information about the CircleCI pipeline for building, testing, and deploying the Whisper AI application.

## 🏗️ Architecture Overview

The CI/CD pipeline follows a modern containerized approach with the following components:

```
┌─────────────────────────────────────────────────────────────┐
│                    GitHub Repository                         │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │    Frontend     │  │     Backend     │                  │
│  │   (React App)   │  │  (Express API)  │                  │
│  └─────────────────┘  └─────────────────┘                  │
└─────────────────┬───────────────┬───────────────────────────┘
                  │               │
                  ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│                    CircleCI Pipeline                        │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │ Build & Test    │  │ Security Scan   │                  │
│  │ • Dependencies  │  │ • npm audit     │                  │
│  │ • Unit Tests    │  │ • Snyk scan     │                  │
│  │ • Code Quality  │  │ • Lint checks   │                  │
│  └─────────────────┘  └─────────────────┘                  │
│                  │               │                          │
│                  ▼               ▼                          │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │ Docker Build    │  │ Push to ECR     │                  │
│  │ • Multi-stage   │  │ • Tag images    │                  │
│  │ • Optimization  │  │ • Lifecycle     │                  │
│  └─────────────────┘  └─────────────────┘                  │
└─────────────────┬───────────────┬───────────────────────────┘
                  │               │
                  ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│                    AWS Infrastructure                       │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │      ECR        │  │      ECS        │                  │
│  │ • Frontend Repo │  │ • UI Service    │                  │
│  │ • Backend Repo  │  │ • API Service   │                  │
│  └─────────────────┘  └─────────────────┘                  │
│                  │               │                          │
│                  ▼               ▼                          │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │      ALB        │  │   DynamoDB      │                  │
│  │ • Load Balancer │  │ • Users Table   │                  │
│  │ • Health Checks │  │ • Sessions      │                  │
│  └─────────────────┘  └─────────────────┘                  │
└─────────────────────────────────────────────────────────────┘
```

## 📋 Pipeline Stages

### Stage 1: Build and Test

#### Frontend Build (`frontend-build-test`)
```yaml
- Checkout code
- Restore npm cache
- Install dependencies (npm ci)
- Run ESLint for code quality
- Execute unit tests with coverage
- Build React application
- Persist build artifacts
```

#### Backend Build (`backend-build-test`)
```yaml
- Checkout code
- Restore npm cache
- Install dependencies (npm ci)
- Run ESLint for code quality
- Execute unit tests with coverage
- Build Express application
- Persist build artifacts
```

### Stage 2: Security Analysis

#### Security Scan (`security-scan`)
```yaml
- Install security tools (audit-ci, snyk)
- Run npm audit for vulnerabilities
- Execute Snyk security analysis
- Generate security reports
- Fail build on critical issues
```

### Stage 3: Container Build

#### Frontend Docker Build (`frontend-docker-build`)
```yaml
- Setup Docker environment
- Configure AWS CLI
- Build multi-stage Docker image
- Tag with branch-specific tags
- Push to ECR repository
```

#### Backend Docker Build (`backend-docker-build`)
```yaml
- Setup Docker environment
- Configure AWS CLI
- Build multi-stage Docker image
- Tag with branch-specific tags
- Push to ECR repository
```

### Stage 4: Infrastructure Deployment

#### Deploy Infrastructure (`deploy-infrastructure`)
```yaml
- Check if destroy is enabled (skip if true)
- Install Terraform
- Run infrastructure validation
- Deploy AWS resources
- Execute post-deployment tests
- Generate deployment reports
- Update ECS services with latest images
- Wait for deployment completion
```

**Note**: This job automatically skips when `destroy-infrastructure: true` to prevent conflicts.

#### Destroy Infrastructure (`destroy-infrastructure`)
```yaml
⚠️ WARNING: Permanently deletes all infrastructure!
- Verify remote backend configuration
- Display comprehensive destruction warning
- Run terraform destroy via ci-deploy.sh
- Confirm destruction completion
```

**Safety Features:**
- Only runs on `main`, `develop`, or `destroy-*` branches
- Requires explicit `destroy-infrastructure: true` parameter
- Automatically prevents deployment jobs from running
- See [Infrastructure Destruction Guide](./CIRCLECI_DESTROY.md) for details

## 🔧 Configuration Details

### Environment Variables

#### Required Variables
| Variable | Description | Example |
|----------|-------------|---------|
| `AWS_ACCESS_KEY_ID` | AWS access key for ECR/ECS | `AKIA...` |
| `AWS_SECRET_ACCESS_KEY` | AWS secret access key | `wJal...` |
| `AWS_DEFAULT_REGION` | AWS deployment region | `ap-southeast-2` |
| `AWS_ECR_REGISTRY` | ECR registry URL | `123456789.dkr.ecr.ap-southeast-2.amazonaws.com` |
| `AWS_ECR_REGISTRY_ID` | ECR registry ID | `123456789` |

#### Optional Variables
| Variable | Description | Default |
|----------|-------------|---------|
| `SNYK_TOKEN` | Snyk authentication token | - |
| `SLACK_WEBHOOK_URL` | Slack notifications | - |

### Branch Strategy

The pipeline uses GitFlow branching strategy:

#### Feature Branches (`feature/*`)
- **Triggers**: Build and test only
- **Actions**: Code quality checks, unit tests, security scans
- **Deployment**: None

#### Develop Branch
- **Triggers**: Build, test, and push Docker images
- **Actions**: Full pipeline except infrastructure deployment
- **Deployment**: Development environment (optional)
- **Destruction**: Can trigger infrastructure destruction

#### Main Branch
- **Triggers**: Full pipeline including infrastructure
- **Actions**: Complete CI/CD workflow
- **Deployment**: Production environment
- **Destruction**: Can trigger infrastructure destruction

#### Destroy Branches (`destroy-*`)
- **Purpose**: Safe infrastructure destruction
- **Triggers**: Infrastructure destruction workflow only
- **Example**: `destroy-dev`, `destroy-staging`

### Docker Image Tagging

Images are tagged based on the branch and commit:

```bash
# Main branch
whisper-ai-frontend:latest
whisper-ai-frontend:${CIRCLE_SHA1}

# Develop branch
whisper-ai-frontend:develop
whisper-ai-frontend:${CIRCLE_SHA1}

# Feature branches
whisper-ai-frontend:${CIRCLE_SHA1:0:7}
```

## 🚀 Setup Instructions

### 1. Prerequisites

Ensure you have:
- AWS account with appropriate permissions
- CircleCI account connected to GitHub
- Docker Hub account (optional)

### 2. AWS Setup

#### Create ECR Repositories
```bash
# Run the ECR setup script
./scripts/setup-ecr.sh -r ap-southeast-2 -p whisper-ai
```

#### IAM Permissions
Create an IAM user with the following policy:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ecr:*",
                "ecs:UpdateService",
                "ecs:DescribeServices",
                "ecs:DescribeClusters",
                "ecs:ListTasks",
                "ecs:DescribeTaskDefinition",
                "ecs:RegisterTaskDefinition"
            ],
            "Resource": "*"
        }
    ]
}
```

### 3. CircleCI Configuration

#### Project Setup
1. **Connect Repository**: Link your GitHub repo to CircleCI
2. **Configure Environment Variables**: Add AWS credentials and settings
3. **Set Up Contexts**: Create contexts for different environments

#### Environment Variables Setup
```bash
# In CircleCI project settings, add:
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_DEFAULT_REGION=ap-southeast-2
AWS_ECR_REGISTRY=123456789.dkr.ecr.ap-southeast-2.amazonaws.com
AWS_ECR_REGISTRY_ID=123456789
```

### 4. Repository Structure

Ensure your repository has the following structure:
```
├── .circleci/
│   ├── config.yml
│   └── README.md
├── frontend/
│   ├── src/
│   ├── package.json
│   ├── Dockerfile
│   └── .dockerignore
├── backend/
│   ├── src/
│   ├── package.json
│   ├── Dockerfile
│   └── .dockerignore
├── infra/
│   ├── *.tf files
│   ├── deploy.sh
│   └── ci-deploy.sh
└── scripts/
    └── setup-ecr.sh
```

## 🔍 Monitoring and Debugging

### Build Monitoring

#### CircleCI Dashboard
- Monitor build status and duration
- View detailed logs for each job
- Track success/failure rates

#### GitHub Integration
- Automatic status checks on PRs
- Branch protection rules
- Deployment status updates

### Debugging Common Issues

#### Build Failures
```bash
# Check dependency issues
npm audit --audit-level moderate

# Verify Docker build locally
docker build -t test-image frontend/

# Test CircleCI config locally
circleci config validate
circleci local execute --job frontend-build-test
```

#### ECR Authentication Issues
```bash
# Test ECR login
aws ecr get-login-password --region ap-southeast-2 | \
  docker login --username AWS --password-stdin $ECR_REGISTRY

# Verify repository exists
aws ecr describe-repositories --repository-names whisper-ai-frontend
```

#### ECS Deployment Issues
```bash
# Check service status
aws ecs describe-services --cluster whisper-ai-dev-cluster \
  --services whisper-ai-dev-ui-service

# View service events
aws ecs describe-services --cluster whisper-ai-dev-cluster \
  --services whisper-ai-dev-ui-service \
  --query 'services[0].events'
```

### Performance Optimization

#### Build Speed Optimization
- **Dependency Caching**: Cache npm modules between builds
- **Docker Layer Caching**: Reuse Docker layers when possible
- **Parallel Jobs**: Run frontend and backend builds in parallel

#### Resource Usage
- **Executor Size**: Use appropriate executor sizes for jobs
- **Concurrent Builds**: Limit concurrent builds to avoid resource contention

## 🗑️ Infrastructure Destruction

The pipeline includes a dedicated workflow for destroying infrastructure via CircleCI.

### Triggering Destruction

**Via CircleCI Web UI:**
1. Go to your CircleCI project
2. Click "Trigger Pipeline"
3. Add parameters:
   - `destroy-infrastructure`: `true`
   - `environment`: `dev` (or target environment)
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

### Safety Features

- ✅ **Branch Protection**: Only runs on `main`, `develop`, or `destroy-*` branches
- ✅ **Explicit Parameter**: Requires `destroy-infrastructure: true` to be set
- ✅ **Automatic Prevention**: Deploy and Docker build jobs are automatically skipped
- ✅ **Comprehensive Warnings**: Clear messages about what will be destroyed

### What Gets Destroyed

When the destroy workflow runs, it permanently deletes:
- ECS Clusters and Services
- Application Load Balancers
- VPC, Subnets, Security Groups
- DynamoDB Tables
- S3 Buckets
- CloudWatch Log Groups
- Route53 DNS Records (if configured)
- All other AWS resources created by Terraform

**⚠️ WARNING**: This action cannot be undone!

For complete documentation, see [Infrastructure Destruction Guide](./CIRCLECI_DESTROY.md).

## 🔄 Deployment Strategies

### Blue-Green Deployment

For zero-downtime deployments:

```yaml
# Update ECS service with new task definition
aws ecs update-service \
  --cluster whisper-ai-prod-cluster \
  --service whisper-ai-prod-ui-service \
  --task-definition whisper-ai-prod-ui:NEW_REVISION

# Wait for deployment to complete
aws ecs wait services-stable \
  --cluster whisper-ai-prod-cluster \
  --services whisper-ai-prod-ui-service
```

### Rollback Strategy

If deployment fails:

```bash
# Get previous task definition
PREVIOUS_TASK_DEF=$(aws ecs describe-services \
  --cluster whisper-ai-prod-cluster \
  --services whisper-ai-prod-ui-service \
  --query 'services[0].deployments[1].taskDefinition' \
  --output text)

# Rollback to previous version
aws ecs update-service \
  --cluster whisper-ai-prod-cluster \
  --service whisper-ai-prod-ui-service \
  --task-definition $PREVIOUS_TASK_DEF
```

## 📊 Metrics and Reporting

### Build Metrics
- Build duration and success rates
- Test coverage reports
- Security vulnerability counts
- Docker image sizes

### Deployment Metrics
- Deployment frequency
- Lead time for changes
- Mean time to recovery
- Change failure rate

### Monitoring Tools
- **CircleCI Insights**: Build performance analytics
- **AWS CloudWatch**: Infrastructure monitoring
- **Snyk**: Security vulnerability tracking

## 🔐 Security Best Practices

### Secrets Management
- Use CircleCI contexts for sensitive data
- Rotate AWS credentials regularly
- Implement least-privilege access

### Container Security
- Scan images for vulnerabilities
- Use minimal base images
- Run containers as non-root users

### Infrastructure Security
- Enable ECR image scanning
- Use VPC endpoints for private communication
- Implement proper IAM roles and policies

## 📚 Additional Resources

- [CircleCI Documentation](https://circleci.com/docs/)
- [AWS ECR Best Practices](https://docs.aws.amazon.com/AmazonECR/latest/userguide/best-practices.html)
- [AWS ECS Deployment Guide](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-types.html)
- [Docker Multi-stage Builds](https://docs.docker.com/develop/dev-best-practices/)
- [Infrastructure Destruction Guide](./CIRCLECI_DESTROY.md)
- [CircleCI Configuration](../.circleci/README.md)
- [Infrastructure Documentation](../infra/README.md)

## 🤝 Contributing

When contributing to the CI/CD pipeline:

1. **Test Locally**: Validate changes using local Docker builds
2. **Feature Branches**: Use feature branches for pipeline changes
3. **Documentation**: Update this documentation for any changes
4. **Security**: Follow security best practices for any new integrations