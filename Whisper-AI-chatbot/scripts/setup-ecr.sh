#!/bin/bash

# ECR repository setup script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
AWS_REGION="ap-southeast-2"
PROJECT_NAME="whisper-ai"

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -r, --region REGION     AWS region (default: ap-southeast-2)"
    echo "  -p, --project PROJECT   Project name (default: whisper-ai)"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                      # Create ECR repos in default region"
    echo "  $0 -r us-west-2        # Create ECR repos in us-west-2"
    echo "  $0 -p my-project       # Use custom project name"
    exit 1
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -r|--region)
            AWS_REGION="$2"
            shift 2
            ;;
        -p|--project)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -h|--help)
            usage
            ;;
        *)
            print_error "Unknown option: $1"
            usage
            ;;
    esac
done

print_status "Setting up ECR repositories..."
print_status "Region: $AWS_REGION"
print_status "Project: $PROJECT_NAME"

# Check prerequisites
print_status "Checking prerequisites..."

if ! command -v aws &> /dev/null; then
    print_error "AWS CLI is not installed"
    exit 1
fi

if ! aws sts get-caller-identity &> /dev/null; then
    print_error "AWS credentials not configured"
    exit 1
fi

print_success "Prerequisites check passed"

# Function to create ECR repository
create_ecr_repo() {
    local repo_name="$1"
    local description="$2"
    
    print_status "Creating ECR repository: $repo_name"
    
    # Check if repository already exists
    if aws ecr describe-repositories --repository-names "$repo_name" --region "$AWS_REGION" >/dev/null 2>&1; then
        print_warning "Repository $repo_name already exists"
        return 0
    fi
    
    # Create repository
    aws ecr create-repository \
        --repository-name "$repo_name" \
        --image-scanning-configuration scanOnPush=true \
        --encryption-configuration encryptionType=AES256 \
        --region "$AWS_REGION" \
        --tags Key=Project,Value="$PROJECT_NAME" Key=Component,Value="container-registry" \
        >/dev/null
    
    if [[ $? -eq 0 ]]; then
        print_success "Created repository: $repo_name"
    else
        print_error "Failed to create repository: $repo_name"
        return 1
    fi
    
    # Set lifecycle policy
    print_status "Setting lifecycle policy for $repo_name"
    
    cat > /tmp/lifecycle-policy.json << EOF
{
    "rules": [
        {
            "rulePriority": 1,
            "description": "Keep last 10 production images",
            "selection": {
                "tagStatus": "tagged",
                "tagPrefixList": ["latest", "v"],
                "countType": "imageCountMoreThan",
                "countNumber": 10
            },
            "action": {
                "type": "expire"
            }
        },
        {
            "rulePriority": 2,
            "description": "Keep last 5 development images",
            "selection": {
                "tagStatus": "tagged",
                "tagPrefixList": ["develop", "dev"],
                "countType": "imageCountMoreThan",
                "countNumber": 5
            },
            "action": {
                "type": "expire"
            }
        },
        {
            "rulePriority": 3,
            "description": "Delete untagged images older than 1 day",
            "selection": {
                "tagStatus": "untagged",
                "countType": "sinceImagePushed",
                "countUnit": "days",
                "countNumber": 1
            },
            "action": {
                "type": "expire"
            }
        }
    ]
}
EOF
    
    aws ecr put-lifecycle-policy \
        --repository-name "$repo_name" \
        --lifecycle-policy-text file:///tmp/lifecycle-policy.json \
        --region "$AWS_REGION" \
        >/dev/null
    
    rm /tmp/lifecycle-policy.json
    
    print_success "Lifecycle policy set for $repo_name"
}

# Function to set repository permissions
set_repo_permissions() {
    local repo_name="$1"
    
    print_status "Setting repository permissions for $repo_name"
    
    # Get current AWS account ID
    local account_id=$(aws sts get-caller-identity --query Account --output text)
    
    cat > /tmp/repo-policy.json << EOF
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "AllowPushPull",
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::${account_id}:root"
            },
            "Action": [
                "ecr:GetDownloadUrlForLayer",
                "ecr:BatchGetImage",
                "ecr:BatchCheckLayerAvailability",
                "ecr:PutImage",
                "ecr:InitiateLayerUpload",
                "ecr:UploadLayerPart",
                "ecr:CompleteLayerUpload"
            ]
        }
    ]
}
EOF
    
    aws ecr set-repository-policy \
        --repository-name "$repo_name" \
        --policy-text file:///tmp/repo-policy.json \
        --region "$AWS_REGION" \
        >/dev/null
    
    rm /tmp/repo-policy.json
    
    print_success "Repository permissions set for $repo_name"
}

# Create ECR repositories
create_ecr_repo "${PROJECT_NAME}-frontend" "Frontend application container repository"
create_ecr_repo "${PROJECT_NAME}-backend" "Backend API container repository"

# Set repository permissions
set_repo_permissions "${PROJECT_NAME}-frontend"
set_repo_permissions "${PROJECT_NAME}-backend"

# Get repository URIs
print_status "Getting repository information..."

FRONTEND_URI=$(aws ecr describe-repositories --repository-names "${PROJECT_NAME}-frontend" --region "$AWS_REGION" --query 'repositories[0].repositoryUri' --output text)
BACKEND_URI=$(aws ecr describe-repositories --repository-names "${PROJECT_NAME}-backend" --region "$AWS_REGION" --query 'repositories[0].repositoryUri' --output text)

print_success "ECR repositories created successfully!"
echo ""
print_status "Repository Information:"
echo "  Frontend: $FRONTEND_URI"
echo "  Backend:  $BACKEND_URI"
echo ""
print_status "CircleCI Environment Variables:"
echo "  AWS_ECR_REGISTRY: ${FRONTEND_URI%/*}"
echo "  AWS_ECR_REGISTRY_ID: $(echo $FRONTEND_URI | cut -d'.' -f1)"
echo "  AWS_DEFAULT_REGION: $AWS_REGION"
echo ""
print_status "Next Steps:"
echo "1. Add the above environment variables to your CircleCI project"
echo "2. Add AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY to CircleCI"
echo "3. Push your code to trigger the CI/CD pipeline"
echo ""
print_status "Test ECR access:"
echo "  aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin ${FRONTEND_URI%/*}"