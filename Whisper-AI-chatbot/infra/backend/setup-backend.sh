#!/bin/bash

# Terraform backend setup script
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
AUTO_APPROVE=false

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
    echo "  -y, --auto-approve      Auto approve terraform apply"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                      # Setup backend with defaults"
    echo "  $0 -r us-west-2        # Setup in us-west-2 region"
    echo "  $0 -p my-project -y    # Auto-approve setup"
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
        -y|--auto-approve)
            AUTO_APPROVE=true
            shift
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

print_status "Setting up Terraform backend infrastructure..."
print_status "Region: $AWS_REGION"
print_status "Project: $PROJECT_NAME"
print_status "Auto-approve: $AUTO_APPROVE"

# Check if we're in the backend directory
if [[ ! -f "main.tf" ]]; then
    print_error "main.tf not found. Please run this script from the infra/backend directory."
    exit 1
fi

# Check prerequisites
print_status "Checking prerequisites..."

if ! command -v terraform &> /dev/null; then
    print_error "Terraform is not installed"
    exit 1
fi

if ! command -v aws &> /dev/null; then
    print_error "AWS CLI is not installed"
    exit 1
fi

if ! aws sts get-caller-identity &> /dev/null; then
    print_error "AWS credentials not configured"
    exit 1
fi

print_success "Prerequisites check passed"

# Create terraform.tfvars if it doesn't exist
if [[ ! -f "terraform.tfvars" ]]; then
    print_warning "terraform.tfvars not found. Creating from example..."
    if [[ -f "terraform.tfvars.example" ]]; then
        cp terraform.tfvars.example terraform.tfvars
        # Update with provided values
        sed -i.bak "s/aws_region.*=.*/aws_region = \"$AWS_REGION\"/" terraform.tfvars
        sed -i.bak "s/project_name.*=.*/project_name = \"$PROJECT_NAME\"/" terraform.tfvars
        rm terraform.tfvars.bak 2>/dev/null || true
        print_success "Created terraform.tfvars"
    else
        print_error "terraform.tfvars.example not found"
        exit 1
    fi
fi

# Initialize Terraform
print_status "Initializing Terraform..."
if terraform init; then
    print_success "Terraform initialized successfully"
else
    print_error "Terraform initialization failed"
    exit 1
fi

# Validate Terraform configuration
print_status "Validating Terraform configuration..."
if terraform validate; then
    print_success "Terraform configuration is valid"
else
    print_error "Terraform configuration validation failed"
    exit 1
fi

# Plan the deployment
print_status "Planning Terraform deployment..."
if terraform plan -out=tfplan; then
    print_success "Terraform plan completed successfully"
else
    print_error "Terraform plan failed"
    exit 1
fi

# Apply the configuration
if [[ "$AUTO_APPROVE" == "true" ]]; then
    print_status "Applying Terraform configuration automatically..."
    terraform apply tfplan
else
    print_status "Applying Terraform configuration (requires confirmation)..."
    terraform apply tfplan
fi

if [[ $? -eq 0 ]]; then
    print_success "Backend infrastructure deployed successfully!"
    
    # Clean up plan file
    rm -f tfplan
    
    # Get outputs
    print_status "Backend Configuration:"
    terraform output -json > backend-config.json
    
    S3_BUCKET=$(terraform output -raw s3_bucket_name)
    DYNAMODB_TABLE=$(terraform output -raw dynamodb_table_name)
    KMS_KEY_ARN=$(terraform output -raw kms_key_arn)
    
    echo ""
    print_status "Backend Resources Created:"
    echo "  S3 Bucket: $S3_BUCKET"
    echo "  DynamoDB Table: $DYNAMODB_TABLE"
    echo "  KMS Key: $KMS_KEY_ARN"
    echo ""
    
    # Generate backend configuration files
    print_status "Generating backend configuration files..."
    
    # Create backend config for different environments
    mkdir -p ../config
    
    # Development environment
    cat > ../config/backend-dev.hcl << EOF
bucket         = "$S3_BUCKET"
key            = "environments/dev/terraform.tfstate"
region         = "$AWS_REGION"
dynamodb_table = "$DYNAMODB_TABLE"
encrypt        = true
kms_key_id     = "$KMS_KEY_ARN"
EOF
    
    # Staging environment
    cat > ../config/backend-staging.hcl << EOF
bucket         = "$S3_BUCKET"
key            = "environments/staging/terraform.tfstate"
region         = "$AWS_REGION"
dynamodb_table = "$DYNAMODB_TABLE"
encrypt        = true
kms_key_id     = "$KMS_KEY_ARN"
EOF
    
    # Production environment
    cat > ../config/backend-prod.hcl << EOF
bucket         = "$S3_BUCKET"
key            = "environments/prod/terraform.tfstate"
region         = "$AWS_REGION"
dynamodb_table = "$DYNAMODB_TABLE"
encrypt        = true
kms_key_id     = "$KMS_KEY_ARN"
EOF
    
    print_success "Backend configuration files created in ../config/"
    
    echo ""
    print_status "Next Steps:"
    echo "1. Navigate to the main infrastructure directory: cd .."
    echo "2. Initialize with remote backend:"
    echo "   terraform init -backend-config=config/backend-dev.hcl"
    echo "3. Migrate existing state (if any): terraform init -migrate-state"
    echo ""
    print_status "For different environments:"
    echo "  Dev:     terraform init -backend-config=config/backend-dev.hcl"
    echo "  Staging: terraform init -backend-config=config/backend-staging.hcl"
    echo "  Prod:    terraform init -backend-config=config/backend-prod.hcl"
    echo ""
    print_warning "Important: Keep the backend-config.json file secure and backed up!"
    
else
    print_error "Terraform apply failed"
    rm -f tfplan
    exit 1
fi