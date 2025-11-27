# CircleCI Configuration

This directory contains the CircleCI configuration for building, testing, and deploying the Whisper AI application.

## 🏗️ Pipeline Overview

The CircleCI pipeline consists of the following stages:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Build & Test   │    │ Security Scan   │    │ Docker Build    │
│                 │    │                 │    │                 │
│ • Frontend      │───▶│ • Audit         │───▶│ • Frontend      │
│ • Backend       │    │ • Snyk          │    │ • Backend       │
│ • Unit Tests    │    │ • Lint          │    │ • Push to ECR   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                        │
┌─────────────────┐    ┌─────────────────┐             │
│ Update Services │◀───│ Deploy Infra    │◀────────────┘
│                 │    │                 │
│ • ECS Update    │    │ • Terraform     │
│ • Health Check  │    │ • Validation    │
│ • Monitoring    │    │ • Testing       │
└─────────────────┘    └─────────────────┘
```

## 📋 Jobs Description

### Build and Test Jobs

#### `frontend-build-test`

- Installs Node.js dependencies
- Runs ESLint for code quality
- Executes unit tests with coverage
- Builds the React application
- Caches dependencies for faster builds

#### `backend-build-test`

- Installs Node.js dependencies
- Runs ESLint for code quality
- Executes unit tests with coverage
- Builds the Express application
- Caches dependencies for faster builds

#### `security-scan`

- Runs npm audit for vulnerability scanning
- Uses audit-ci for CI-friendly security checks
- Integrates with Snyk for advanced security analysis
- Fails the build if critical vulnerabilities are found

### Docker Jobs

#### `frontend-docker-build`

- Builds multi-stage Docker image for frontend
- Tags images based on branch (latest, develop, commit SHA)
- Pushes images to AWS ECR
- Uses Docker layer caching for efficiency
- **Automatically skipped** when `destroy-infrastructure: true`

#### `backend-docker-build`

- Builds multi-stage Docker image for backend
- Tags images based on branch (latest, develop, commit SHA)
- Pushes images to AWS ECR
- Uses Docker layer caching for efficiency
- **Automatically skipped** when `destroy-infrastructure: true`

### Deployment Jobs

#### `deploy-infrastructure`

- Installs Terraform
- Runs infrastructure validation
- Deploys AWS resources using Terraform
- Runs post-deployment tests
- Only runs on main branch
- **Automatically skipped** when `destroy-infrastructure: true`

#### `destroy-infrastructure`

- ⚠️ **WARNING**: Permanently deletes all infrastructure resources
- Verifies remote backend configuration
- Displays comprehensive destruction warning
- Runs `terraform destroy` via `ci-deploy.sh`
- Only runs on `main`, `develop`, or `destroy-*` branches
- Requires explicit `destroy-infrastructure: true` parameter
- See [Infrastructure Destruction Guide](../docs/CIRCLECI_DESTROY.md) for details

#### `update-services`

- Updates ECS services with new Docker images
- Waits for deployment completion
- Verifies service health
- Runs on main and develop branches

## 🔧 Configuration

### Environment Variables

Set these in your CircleCI project settings:

#### Required Variables

```bash
AWS_ACCESS_KEY_ID          # AWS access key for ECR and ECS
AWS_SECRET_ACCESS_KEY      # AWS secret key
AWS_DEFAULT_REGION         # AWS region (e.g., ap-southeast-2)
AWS_ECR_REGISTRY_ID        # AWS Account ID (12-digit number)
```

**Note**: The ECR registry URL is automatically constructed as `${AWS_ECR_REGISTRY_ID}.dkr.ecr.${AWS_DEFAULT_REGION}.amazonaws.com`

#### Optional Variables

```bash
SNYK_TOKEN                # Snyk authentication token
SLACK_WEBHOOK_URL         # Slack notifications
```

### Branch Configuration

The pipeline behaves differently based on the branch:

- **Feature branches** (`feature/*`): Build and test only
- **Develop branch**: Build, test, and push Docker images
- **Main branch**: Full pipeline including infrastructure deployment

### Parameters

The pipeline supports the following parameters:

```yaml
parameters:
  build-frontend:
    type: boolean
    default: true
  build-backend:
    type: boolean
    default: true
  deploy-infrastructure:
    type: boolean
    default: true
  destroy-infrastructure:
    type: boolean
    default: false
  environment:
    type: string
    default: "dev"
```

**Important Notes:**
- When `destroy-infrastructure: true`, Docker build and deploy jobs are automatically skipped to prevent conflicts
- Build and test jobs will still run even when destroying (useful for validation)
- The destroy workflow only runs on `main`, `develop`, or `destroy-*` branches

## 🚀 Setup Instructions

### 1. ECR Repository Setup

Run the ECR setup script to create repositories:

```bash
./scripts/setup-ecr.sh -r ap-southeast-2 -p whisper-ai
```

This will create:

- `whisper-ai-frontend` ECR repository
- `whisper-ai-backend` ECR repository
- Lifecycle policies for image cleanup
- Repository permissions

### 2. CircleCI Project Setup

1. **Connect Repository**: Link your GitHub repository to CircleCI
2. **Set Environment Variables**: Add the required environment variables
3. **Configure Contexts**: Set up contexts for different environments

### 3. AWS Permissions

Ensure your AWS user/role has the following permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecs:UpdateService",
        "ecs:DescribeServices",
        "ecs:DescribeClusters",
        "ecs:ListTasks"
      ],
      "Resource": "*"
    }
  ]
}
```

## 🔄 Workflows

### Main Workflow: `build-and-deploy`

Triggered on:

- Push to `main`, `develop`, or `feature/*` branches
- Pull requests to `main` branch

Workflow steps:

1. **Parallel Build**: Frontend and backend build/test + security scan
2. **Docker Build**: Build and push images (develop/main only)
3. **Infrastructure**: Deploy infrastructure (main only, optional)
4. **Service Update**: Update ECS services with new images

### Nightly Workflow: `nightly-security`

Triggered daily at 2 AM UTC on the main branch:

- Runs comprehensive security scans
- Updates dependency vulnerability database
- Sends notifications for new vulnerabilities

### Destroy Workflow: `destroy-infrastructure-workflow`

⚠️ **WARNING**: This workflow permanently deletes all infrastructure!

Triggered when:
- `destroy-infrastructure: true` parameter is explicitly set
- Only runs on `main`, `develop`, or `destroy-*` branches

Workflow steps:
1. **Verification**: Checks remote backend configuration
2. **Warning**: Displays comprehensive destruction warning
3. **Destruction**: Runs `terraform destroy` via `ci-deploy.sh`
4. **Completion**: Confirms destruction completion

**Safety Features:**
- ✅ Automatic prevention of deploy jobs when destroying
- ✅ Branch protection (only specific branches)
- ✅ Explicit parameter required
- ✅ Comprehensive warning messages

See [Infrastructure Destruction Guide](../docs/CIRCLECI_DESTROY.md) for complete documentation.

## 📊 Monitoring and Notifications

### Build Status

Monitor build status through:

- CircleCI dashboard
- GitHub status checks
- Slack notifications (if configured)

### Deployment Verification

After deployment, verify:

- ECS service health in AWS console
- Application accessibility via ALB DNS
- CloudWatch logs for any errors

### Rollback Procedure

If deployment fails:

1. Check CircleCI logs for error details
2. Rollback ECS service to previous task definition
3. Fix issues and redeploy

```bash
# Manual rollback example
aws ecs update-service \
  --cluster whisper-ai-dev-cluster \
  --service whisper-ai-dev-ui-service \
  --task-definition whisper-ai-dev-ui:PREVIOUS_REVISION
```

## 🧪 Testing

### Local Testing

Test the pipeline components locally:

```bash
# Frontend tests
cd frontend
npm test

# Backend tests
cd backend
npm test

# Docker build test
docker build -t test-frontend frontend/
docker build -t test-backend backend/
```

### Pipeline Testing

Test pipeline changes:

1. Create a feature branch
2. Push changes to trigger build
3. Verify all jobs complete successfully
4. Merge to develop for integration testing

## 🔍 Troubleshooting

### Common Issues

#### ECR Authentication Errors

```bash
# Re-authenticate with ECR
aws ecr get-login-password --region ap-southeast-2 | \
  docker login --username AWS --password-stdin <registry-url>
```

#### ECS Service Update Failures

- Check service logs in CloudWatch
- Verify task definition is valid
- Ensure sufficient cluster capacity

#### Build Failures

- Check dependency versions
- Verify test configurations
- Review security scan results

### Debug Commands

```bash
# Check ECR repositories
aws ecr describe-repositories --region ap-southeast-2

# Check ECS services
aws ecs describe-services --cluster whisper-ai-dev-cluster

# View CircleCI job logs
circleci local execute --job frontend-build-test
```

## 🗑️ Infrastructure Destruction

For complete documentation on destroying infrastructure via CircleCI, see:

- [Infrastructure Destruction Guide](../docs/CIRCLECI_DESTROY.md)

**Quick Example:**
```bash
# Via CircleCI API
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

## 📚 Additional Resources

- [CircleCI Documentation](https://circleci.com/docs/)
- [AWS ECR Documentation](https://docs.aws.amazon.com/ecr/)
- [AWS ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Infrastructure Destruction Guide](../docs/CIRCLECI_DESTROY.md)
