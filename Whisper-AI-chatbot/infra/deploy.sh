#!/bin/bash

# Terraform deployment script for local development
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
ACTION="apply"
AUTO_APPROVE=false
ENVIRONMENT="dev"
AWS_REGION="ap-southeast-2"
SKIP_VALIDATION=false
SKIP_FORMAT=false

# Function to print colored output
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
    echo "  -a, --action ACTION     Action to perform: plan, apply, destroy (default: apply)"
    echo "  -y, --auto-approve      Auto approve terraform apply/destroy"
    echo "  -e, --environment ENV   Environment name (default: dev)"
    echo "  -r, --region REGION     AWS region (default: ap-southeast-2)"
    echo "  --skip-validation       Skip validation checks"
    echo "  --skip-format          Skip formatting checks"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                      # Plan and apply with confirmation"
    echo "  $0 -a plan             # Only run terraform plan"
    echo "  $0 -a apply -y         # Apply without confirmation"
    echo "  $0 -a destroy -y       # Destroy infrastructure"
    exit 1
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -a|--action)
            ACTION="$2"
            shift 2
            ;;
        -y|--auto-approve)
            AUTO_APPROVE=true
            shift
            ;;
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -r|--region)
            AWS_REGION="$2"
            shift 2
            ;;
        --skip-validation)
            SKIP_VALIDATION=true
            shift
            ;;
        --skip-format)
            SKIP_FORMAT=true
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

# Validate action
if [[ ! "$ACTION" =~ ^(plan|apply|destroy)$ ]]; then
    print_error "Invalid action: $ACTION. Must be plan, apply, or destroy."
    exit 1
fi

print_status "Starting Terraform deployment..."
print_status "Action: $ACTION"
print_status "Environment: $ENVIRONMENT"
print_status "Region: $AWS_REGION"
print_status "Auto-approve: $AUTO_APPROVE"

# Check if we're in the infra directory
if [[ ! -f "main.tf" ]]; then
    print_error "main.tf not found. Please run this script from the infra directory."
    exit 1
fi

# Check prerequisites
print_status "Checking prerequisites..."

# Check if AWS CLI is installed and configured
if ! command -v aws &> /dev/null; then
    print_error "AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if Terraform is installed
if ! command -v terraform &> /dev/null; then
    print_error "Terraform is not installed. Please install it first."
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    print_error "AWS credentials not configured or invalid. Please run 'aws configure'."
    exit 1
fi

print_success "Prerequisites check passed"

# Function to run comprehensive validation
run_validation_checks() {
    if [[ "$SKIP_VALIDATION" == "true" ]]; then
        print_warning "Skipping validation checks as requested"
        return 0
    fi

    print_status "Running comprehensive validation checks..."

    # Check Terraform formatting
    if [[ "$SKIP_FORMAT" == "false" ]]; then
        print_status "Checking Terraform formatting..."
        if terraform fmt -check=true -diff=true; then
            print_success "Terraform formatting is correct"
        else
            print_warning "Terraform files need formatting. Running terraform fmt..."
            terraform fmt
            print_success "Terraform files formatted"
        fi
    fi

    # Validate Terraform syntax
    print_status "Validating Terraform syntax..."
    if terraform validate; then
        print_success "Terraform syntax is valid"
    else
        print_error "Terraform syntax validation failed"
        return 1
    fi

    # Check for potential security issues
    print_status "Running security checks..."
    run_security_checks

    # Check for best practices
    print_status "Checking Terraform best practices..."
    run_best_practice_checks

    print_success "All validation checks completed"
    return 0
}

# Function to run security checks
run_security_checks() {
    local security_issues=false

    # Check for hardcoded secrets
    if grep -r -E "(password|secret|key).*=.*[\"'][^\"']{8,}[\"']" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_error "Potential hardcoded secrets found in Terraform files"
        security_issues=true
    fi

    # Check for overly permissive security groups
    if grep -r -E "cidr_blocks.*=.*\[.*\"0\.0\.0\.0/0\".*\]" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_warning "Open security groups (0.0.0.0/0) found - ensure this is intentional"
    fi

    # Check for unencrypted resources
    if grep -r -E "encrypt.*=.*false" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_warning "Resources with encryption disabled found"
    fi

    # Check for missing tags
    local resources_without_tags=$(grep -r -E "resource \"aws_" . --include="*.tf" --exclude-dir=.terraform | grep -v "tags.*=" | wc -l)
    if [[ $resources_without_tags -gt 0 ]]; then
        print_warning "$resources_without_tags AWS resources found without tags"
    fi

    if [[ "$security_issues" == "true" ]]; then
        print_error "Security issues detected. Please review before proceeding."
        return 1
    fi

    print_success "Security checks passed"
    return 0
}

# Function to run best practice checks
run_best_practice_checks() {
    # Check for variable descriptions
    local vars_without_desc=$(grep -c "^variable " *.tf 2>/dev/null || echo 0)
    local vars_with_desc=$(grep -c "description.*=" *.tf 2>/dev/null || echo 0)
    
    if [[ $vars_without_desc -gt $vars_with_desc ]]; then
        print_warning "Some variables are missing descriptions"
    fi

    # Check for output descriptions
    local outputs_without_desc=$(grep -c "^output " *.tf 2>/dev/null || echo 0)
    local outputs_with_desc=$(grep -A5 "^output " *.tf | grep -c "description.*=" 2>/dev/null || echo 0)
    
    if [[ $outputs_without_desc -gt $outputs_with_desc ]]; then
        print_warning "Some outputs are missing descriptions"
    fi

    # Check for long lines
    if awk 'length > 120' *.tf 2>/dev/null | grep -q .; then
        print_warning "Long lines (>120 chars) found in Terraform files"
    fi

    # Check for deprecated syntax
    if grep -r -E "\$\{.*\}" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_warning "Old interpolation syntax found - consider updating to Terraform 0.12+ syntax"
    fi

    print_success "Best practice checks completed"
    return 0
}

# Function to check AWS account and region
check_aws_environment() {
    print_status "Checking AWS environment..."
    
    # Get current AWS account and region
    local aws_account=$(aws sts get-caller-identity --query Account --output text 2>/dev/null)
    local aws_region_current=$(aws configure get region 2>/dev/null || echo "not-set")
    
    print_status "AWS Account: $aws_account"
    print_status "AWS Region: $aws_region_current"
    
    # Warn if region mismatch
    if [[ "$aws_region_current" != "$AWS_REGION" ]]; then
        print_warning "AWS CLI region ($aws_region_current) differs from deployment region ($AWS_REGION)"
        print_status "Using deployment region: $AWS_REGION"
    fi

    # Check for existing resources
    print_status "Checking for existing resources..."
    local existing_cluster=$(aws ecs describe-clusters --clusters "${var_project_name:-sample-app}-${ENVIRONMENT}-cluster" --region "$AWS_REGION" --query 'clusters[0].status' --output text 2>/dev/null || echo "NONE")
    
    if [[ "$existing_cluster" == "ACTIVE" ]]; then
        print_warning "ECS cluster already exists in this region"
    fi

    print_success "AWS environment check completed"
}

# Function to estimate costs
estimate_costs() {
    print_status "Estimating infrastructure costs..."
    
    echo "Estimated monthly costs (ap-southeast-2):"
    echo "  • ECS Fargate (4 tasks, 0.25 vCPU, 0.5 GB): ~\$25-30"
    echo "  • Application Load Balancer: ~\$22"

    echo "  • CloudWatch Logs: ~\$1-3"
    echo "  • Service Discovery: ~\$1"
    echo "  • Data Transfer: ~\$5-10 (depends on usage)"
    echo "  ----------------------------------------"
    echo "  • Total estimated: ~\$50-70 per month"
    echo ""
    print_warning "Costs may vary based on actual usage and AWS pricing changes"
}

# Create terraform.tfvars if it doesn't exist
if [[ ! -f "terraform.tfvars" ]]; then
    print_warning "terraform.tfvars not found. Creating from example..."
    if [[ -f "terraform.tfvars.example" ]]; then
        cp terraform.tfvars.example terraform.tfvars
        # Update with provided values
        sed -i.bak "s/environment.*=.*/environment = \"$ENVIRONMENT\"/" terraform.tfvars
        sed -i.bak "s/aws_region.*=.*/aws_region = \"$AWS_REGION\"/" terraform.tfvars
        rm terraform.tfvars.bak
        print_success "Created terraform.tfvars with environment: $ENVIRONMENT, region: $AWS_REGION"
    else
        print_error "terraform.tfvars.example not found"
        exit 1
    fi
fi

# Initialize Terraform
print_status "Initializing Terraform..."

# Check if backend config exists for the environment
BACKEND_CONFIG="config/backend-${ENVIRONMENT}.hcl"
if [[ -f "$BACKEND_CONFIG" ]]; then
    print_status "Using remote backend configuration: $BACKEND_CONFIG"
    if terraform init -backend-config="$BACKEND_CONFIG"; then
        print_success "Terraform initialized with remote backend"
    else
        print_error "Terraform initialization with remote backend failed"
        exit 1
    fi
else
    print_warning "No remote backend config found, using local backend"
    if terraform init; then
        print_success "Terraform initialized with local backend"
    else
        print_error "Terraform initialization failed"
        exit 1
    fi
fi

# Run comprehensive validation
if ! run_validation_checks; then
    print_error "Validation checks failed"
    exit 1
fi

# Check AWS environment
check_aws_environment

# Show cost estimates
if [[ "$ACTION" == "apply" ]]; then
    estimate_costs
fi

# Execute the requested action
case $ACTION in
    plan)
        print_status "Running terraform plan..."
        terraform plan
        ;;
    apply)
        print_status "Running terraform plan..."
        if terraform plan -out=tfplan; then
            print_success "Terraform plan completed successfully"
        else
            print_error "Terraform plan failed"
            exit 1
        fi
        
        # Show plan summary
        print_status "Plan Summary:"
        terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions[] | contains("create")) | .address' 2>/dev/null | wc -l | xargs -I {} echo "  Resources to create: {}"
        terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions[] | contains("update")) | .address' 2>/dev/null | wc -l | xargs -I {} echo "  Resources to update: {}"
        terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions[] | contains("delete")) | .address' 2>/dev/null | wc -l | xargs -I {} echo "  Resources to delete: {}"
        
        if [[ "$AUTO_APPROVE" == "true" ]]; then
            print_status "Applying changes automatically..."
            terraform apply tfplan
        else
            print_status "Applying changes (requires confirmation)..."
            terraform apply tfplan
        fi
        
        if [[ $? -eq 0 ]]; then
            print_success "Infrastructure deployed successfully!"
            echo ""
            print_status "Deployment Summary:"
            terraform output
            echo ""
            print_status "Next Steps:"
            echo "  1. Access your UI: http://$(terraform output -raw alb_dns_name 2>/dev/null || echo 'ALB_DNS_NAME')"
            echo "  2. Backend URL: $(terraform output -raw backend_service_discovery_url 2>/dev/null || echo 'BACKEND_URL')"
            echo "  3. Monitor logs: aws logs tail /ecs/$(terraform output -raw ecs_cluster_name | cut -d'-' -f1-2 2>/dev/null || echo 'PROJECT-ENV') --follow"
            echo ""
            print_status "Cleanup: Run './deploy.sh -a destroy' to remove all resources"
        else
            print_error "Terraform apply failed"
            rm -f tfplan
            exit 1
        fi
        
        # Clean up plan file
        rm -f tfplan
        ;;
    destroy)
        print_warning "This will destroy all infrastructure!"
        
        if [[ "$AUTO_APPROVE" == "true" ]]; then
            print_status "Destroying infrastructure automatically..."
            terraform destroy -auto-approve
        else
            print_status "Destroying infrastructure (requires confirmation)..."
            terraform destroy
        fi
        
        if [[ $? -eq 0 ]]; then
            print_success "Infrastructure destroyed successfully!"
        else
            print_error "Terraform destroy failed"
            exit 1
        fi
        ;;
esac

print_success "Script completed successfully!"