#!/bin/bash

# Terraform deployment script for CI/CD environments
set -e

# Colors for output (if terminal supports it)
if [[ -t 1 ]]; then
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[1;33m'
    BLUE='\033[0;34m'
    NC='\033[0m'
else
    RED=''
    GREEN=''
    YELLOW=''
    BLUE=''
    NC=''
fi

# Required environment variables
REQUIRED_VARS=(
    "AWS_ACCESS_KEY_ID"
    "AWS_SECRET_ACCESS_KEY"
    "TF_VAR_environment"
    "TF_VAR_aws_region"
)

# Optional environment variables with defaults (HTTPS-first configuration)
TF_VAR_project_name=${TF_VAR_project_name:-"whisper-ai"}
TF_VAR_ui_port=${TF_VAR_ui_port:-5174}
TF_VAR_backend_port=${TF_VAR_backend_port:-8000}
TF_VAR_enable_https=${TF_VAR_enable_https:-true}
TF_VAR_domain_name=${TF_VAR_domain_name:-"heywhisper.net"}
TF_VAR_subdomain=${TF_VAR_subdomain:-"app"}
TF_VAR_backend_subdomain=${TF_VAR_backend_subdomain:-"backend"}
TF_VAR_certificate_arn=${TF_VAR_certificate_arn:-"arn:aws:acm:ap-southeast-2:682356775509:certificate/e9ab6891-8047-4da9-91db-25f414e18c6c"}
ACTION=${ACTION:-"apply"}
TERRAFORM_VERSION=${TERRAFORM_VERSION:-"1.6.0"}
SKIP_VALIDATION=${SKIP_VALIDATION:-false}
ENABLE_COST_ESTIMATION=${ENABLE_COST_ESTIMATION:-true}

# Function to print colored output
print_status() {
    echo -e "${BLUE}[CI-INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[CI-SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[CI-WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[CI-ERROR]${NC} $1"
}

# Function to check required environment variables
check_required_vars() {
    print_status "Checking required environment variables..."
    
    local missing_vars=()
    for var in "${REQUIRED_VARS[@]}"; do
        if [[ -z "${!var}" ]]; then
            missing_vars+=("$var")
        fi
    done
    
    if [[ ${#missing_vars[@]} -gt 0 ]]; then
        print_error "Missing required environment variables:"
        for var in "${missing_vars[@]}"; do
            echo "  - $var"
        done
        exit 1
    fi
    
    print_success "All required environment variables are set"
}

# Function to install Terraform if not present
install_terraform() {
    if command -v terraform &> /dev/null; then
        local current_version=$(terraform version -json | jq -r '.terraform_version')
        print_status "Terraform $current_version is already installed"
        return 0
    fi
    
    print_status "Installing Terraform $TERRAFORM_VERSION..."
    
    # Detect OS and architecture
    local os=$(uname -s | tr '[:upper:]' '[:lower:]')
    local arch=$(uname -m)
    
    case $arch in
        x86_64) arch="amd64" ;;
        aarch64|arm64) arch="arm64" ;;
        *) 
            print_error "Unsupported architecture: $arch"
            exit 1
            ;;
    esac
    
    # Download and install Terraform
    local tf_url="https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_${os}_${arch}.zip"
    
    curl -fsSL "$tf_url" -o terraform.zip
    unzip -q terraform.zip
    chmod +x terraform
    sudo mv terraform /usr/local/bin/
    rm terraform.zip
    
    print_success "Terraform $TERRAFORM_VERSION installed successfully"
}

# Function to setup AWS credentials
setup_aws_credentials() {
    print_status "Setting up AWS credentials..."
    
    # Create AWS credentials directory
    mkdir -p ~/.aws
    
    # Create credentials file
    cat > ~/.aws/credentials << EOF
[default]
aws_access_key_id = ${AWS_ACCESS_KEY_ID}
aws_secret_access_key = ${AWS_SECRET_ACCESS_KEY}
EOF
    
    # Create config file
    cat > ~/.aws/config << EOF
[default]
region = ${TF_VAR_aws_region}
output = json
EOF
    
    # Test AWS credentials
    if aws sts get-caller-identity &> /dev/null; then
        print_success "AWS credentials configured successfully"
    else
        print_error "Failed to configure AWS credentials"
        exit 1
    fi
}

# Function to create terraform.tfvars
create_tfvars() {
    print_status "Creating terraform.tfvars..."
    
    cat > terraform.tfvars << EOF
# Basic Configuration
aws_region     = "${TF_VAR_aws_region}"
project_name   = "${TF_VAR_project_name}"
environment    = "${TF_VAR_environment}"
ui_port        = ${TF_VAR_ui_port}
backend_port   = ${TF_VAR_backend_port}

# HTTPS Configuration (enabled by default)
enable_https      = ${TF_VAR_enable_https}
domain_name       = "${TF_VAR_domain_name}"
subdomain         = "${TF_VAR_subdomain}"
backend_subdomain = "${TF_VAR_backend_subdomain}"
certificate_arn   = "${TF_VAR_certificate_arn}"

EOF
    
    print_success "terraform.tfvars created with all configuration variables"
    
    # Validate HTTPS configuration
    if [[ "$TF_VAR_enable_https" == "true" ]]; then
        print_status "HTTPS is enabled (default configuration)"
        print_status "Frontend URL: https://${TF_VAR_subdomain}.${TF_VAR_domain_name}"
        print_status "Backend URL: https://${TF_VAR_backend_subdomain}.${TF_VAR_domain_name}"
        
        if [[ "$TF_VAR_domain_name" == *".local" ]]; then
            print_warning "HTTPS is enabled but domain ends with .local - this may not work with public certificates"
            print_warning "Consider using enable_https=false for .local domains"
        fi
        
        if [[ -n "$TF_VAR_certificate_arn" ]]; then
            print_status "Using existing certificate: ${TF_VAR_certificate_arn:0:50}..."
        else
            print_warning "No certificate ARN provided - auto-certificate creation may be required"
        fi
    else
        print_warning "HTTPS is disabled - using HTTP and ALB DNS names"
    fi
}

# Function to run comprehensive validation in CI
run_ci_validation() {
    if [[ "$SKIP_VALIDATION" == "true" ]]; then
        print_warning "Skipping validation checks as requested"
        return 0
    fi

    print_status "Running CI/CD validation checks..."

    # Check and auto-fix Terraform formatting
    print_status "Checking Terraform formatting..."
    if terraform fmt -check=true -diff=true; then
        print_success "Terraform formatting is correct"
    else
        print_warning "Terraform files need formatting - auto-fixing..."
        terraform fmt -recursive
        print_success "Terraform formatting has been automatically corrected"
    fi

    # Validate Terraform syntax
    print_status "Validating Terraform syntax..."
    if terraform validate; then
        print_success "Terraform syntax is valid"
    else
        print_error "Terraform syntax validation failed"
        return 1
    fi

    # Security checks
    print_status "Running security validation..."
    run_ci_security_checks

    # Check for CI/CD specific issues
    print_status "Running CI/CD specific checks..."
    run_ci_specific_checks

    # HTTPS-specific validation
    print_status "Running HTTPS configuration validation..."
    run_https_validation

    print_success "All CI/CD validation checks completed"
    return 0
}

# Function to run security checks in CI
run_ci_security_checks() {
    local security_issues=false

    # Check for hardcoded secrets (more strict in CI)
    if grep -r -E "(AKIA|aws_secret_access_key|password|secret|key).*=.*[\"'][^\"']{8,}[\"']" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_error "Potential hardcoded secrets found in Terraform files"
        security_issues=true
    fi

    # Check for overly permissive security groups
    if grep -r -E "cidr_blocks.*=.*\[.*\"0\.0\.0\.0/0\".*\]" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_error "Open security groups (0.0.0.0/0) found - this is not allowed in CI/CD"
        security_issues=true
    fi

    # Check for unencrypted resources
    if grep -r -E "encrypt.*=.*false" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_error "Resources with encryption disabled found - not allowed in CI/CD"
        security_issues=true
    fi

    if [[ "$security_issues" == "true" ]]; then
        print_error "Security validation failed"
        return 1
    fi

    print_success "Security validation passed"
    return 0
}

# Function to validate HTTPS configuration
run_https_validation() {
    if [[ "$TF_VAR_enable_https" == "true" ]]; then
        print_status "Validating HTTPS configuration..."
        
        # Check if Route53 hosted zone exists
        if [[ -n "$TF_VAR_domain_name" && "$TF_VAR_domain_name" != *".local" ]]; then
            print_status "Checking Route53 hosted zone for $TF_VAR_domain_name..."
            if aws route53 list-hosted-zones --query "HostedZones[?Name=='${TF_VAR_domain_name}.']" --output text | grep -q "$TF_VAR_domain_name"; then
                print_success "Route53 hosted zone found for $TF_VAR_domain_name"
            else
                print_error "Route53 hosted zone not found for $TF_VAR_domain_name"
                print_error "Please create the hosted zone before deploying with HTTPS"
                return 1
            fi
        fi
        
        # Check ACM certificate if provided
        if [[ -n "$TF_VAR_certificate_arn" ]]; then
            print_status "Validating ACM certificate..."
            local cert_status=$(aws acm describe-certificate --certificate-arn "$TF_VAR_certificate_arn" --region "${TF_VAR_aws_region}" --query 'Certificate.Status' --output text 2>/dev/null || echo "NOT_FOUND")
            
            if [[ "$cert_status" == "ISSUED" ]]; then
                print_success "ACM certificate is valid and issued"
            elif [[ "$cert_status" == "PENDING_VALIDATION" ]]; then
                print_warning "ACM certificate is pending validation"
                print_warning "Deployment may fail if certificate is not validated"
            else
                print_error "ACM certificate is not valid. Status: $cert_status"
                return 1
            fi
        fi
        
        print_success "HTTPS configuration validation passed"
    else
        print_status "HTTPS is disabled - skipping HTTPS validation"
    fi
    
    return 0
}

# Function to run CI-specific checks
run_ci_specific_checks() {
    # Check for required tags
    local resources_without_tags=$(grep -r -E "resource \"aws_" . --include="*.tf" --exclude-dir=.terraform | grep -v "tags.*=" | wc -l)
    if [[ $resources_without_tags -gt 0 ]]; then
        print_error "$resources_without_tags AWS resources found without tags - required in CI/CD"
        return 1
    fi

    # Check for variable descriptions
    local vars_without_desc=$(grep -c "^variable " *.tf 2>/dev/null || echo 0)
    local vars_with_desc=$(grep -c "description.*=" *.tf 2>/dev/null || echo 0)
    
    if [[ $vars_without_desc -gt $vars_with_desc ]]; then
        print_error "All variables must have descriptions in CI/CD"
        return 1
    fi

    # Check for output descriptions
    local outputs_without_desc=$(grep -c "^output " *.tf 2>/dev/null || echo 0)
    local outputs_with_desc=$(grep -A5 "^output " *.tf | grep -c "description.*=" 2>/dev/null || echo 0)
    
    if [[ $outputs_without_desc -gt $outputs_with_desc ]]; then
        print_error "All outputs must have descriptions in CI/CD"
        return 1
    fi

    print_success "CI/CD specific checks passed"
    return 0
}

# Function to estimate and validate costs
estimate_and_validate_costs() {
    if [[ "$ENABLE_COST_ESTIMATION" != "true" ]]; then
        return 0
    fi

    print_status "Estimating infrastructure costs..."
    
    # Calculate estimated monthly costs
    local fargate_cost=30
    local alb_cost=22
    local cloudwatch_cost=3
    local service_discovery_cost=1
    local data_transfer_cost=10
    
    local total_cost=$((fargate_cost + alb_cost + cloudwatch_cost + service_discovery_cost + data_transfer_cost))
    
    print_status "Estimated monthly costs:"
    echo "  • ECS Fargate: \$${fargate_cost}"
    echo "  • Application Load Balancer: \$${alb_cost}"

    echo "  • CloudWatch: \$${cloudwatch_cost}"
    echo "  • Service Discovery: \$${service_discovery_cost}"
    echo "  • Data Transfer: \$${data_transfer_cost}"
    echo "  ----------------------------------------"
    echo "  • Total estimated: \$${total_cost}"
    
    # Cost validation for different environments
    case "${TF_VAR_environment}" in
        "dev"|"development")
            if [[ $total_cost -gt 100 ]]; then
                print_warning "Development environment cost exceeds \$100/month"
            fi
            ;;
        "staging"|"stage")
            if [[ $total_cost -gt 200 ]]; then
                print_warning "Staging environment cost exceeds \$200/month"
            fi
            ;;
        "prod"|"production")
            if [[ $total_cost -gt 500 ]]; then
                print_error "Production environment cost exceeds \$500/month - requires approval"
                return 1
            fi
            ;;
    esac
    
    print_success "Cost estimation completed"
    return 0
}

# Function to check AWS environment and permissions
check_aws_environment_ci() {
    print_status "Checking AWS environment and permissions..."
    
    # Get current AWS account and region
    local aws_account=$(aws sts get-caller-identity --query Account --output text 2>/dev/null)
    local aws_user=$(aws sts get-caller-identity --query Arn --output text 2>/dev/null)
    
    print_status "AWS Account: $aws_account"
    print_status "AWS User/Role: $aws_user"
    print_status "AWS Region: ${TF_VAR_aws_region}"
    
    # Check required permissions
    print_status "Checking AWS permissions..."
    
    # Test ECS permissions
    if aws ecs list-clusters --region "${TF_VAR_aws_region}" >/dev/null 2>&1; then
        print_success "ECS permissions verified"
    else
        print_error "Missing ECS permissions"
        return 1
    fi
    
    # Test EC2 permissions
    if aws ec2 describe-vpcs --region "${TF_VAR_aws_region}" >/dev/null 2>&1; then
        print_success "EC2 permissions verified"
    else
        print_error "Missing EC2 permissions"
        return 1
    fi
    
    
    print_success "AWS environment check completed"
    return 0
}

# Function to run terraform commands
run_terraform() {
    local action=$1
    
    print_status "Initializing Terraform with remote backend..."
    
    # Check if backend config exists for the environment
    BACKEND_CONFIG="config/backend-${TF_VAR_environment}.hcl"
    if [[ -f "$BACKEND_CONFIG" ]]; then
        print_status "Using remote backend configuration: $BACKEND_CONFIG"
        terraform init -input=false -backend-config="$BACKEND_CONFIG"
    else
        print_error "Remote backend configuration not found: $BACKEND_CONFIG"
        print_error "CI/CD deployments require remote state backend for consistency and collaboration"
        print_status "Available backend configs:"
        ls -la config/backend-*.hcl 2>/dev/null || echo "  No backend configs found"
        print_status "Please ensure the backend infrastructure is deployed and config files exist"
        return 1
    fi
    
    # Run comprehensive validation
    if ! run_ci_validation; then
        print_error "CI/CD validation failed"
        return 1
    fi
    
    # Check AWS environment
    if ! check_aws_environment_ci; then
        print_error "AWS environment check failed"
        return 1
    fi
    
    # Estimate costs
    if ! estimate_and_validate_costs; then
        print_error "Cost validation failed"
        return 1
    fi
    
    case $action in
        plan)
            print_status "Running terraform plan..."
            if terraform plan -input=false -detailed-exitcode -out=tfplan; then
                print_success "Terraform plan completed successfully"
                
                # Generate plan summary
                print_status "Plan Summary:"
                terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions[] | contains("create")) | .address' 2>/dev/null | wc -l | xargs -I {} echo "  Resources to create: {}"
                terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions[] | contains("update")) | .address' 2>/dev/null | wc -l | xargs -I {} echo "  Resources to update: {}"
                terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions[] | contains("delete")) | .address' 2>/dev/null | wc -l | xargs -I {} echo "  Resources to delete: {}"
            else
                print_error "Terraform plan failed"
                return 1
            fi
            ;;
        apply)
            print_status "Running terraform plan..."
            if terraform plan -input=false -out=tfplan; then
                print_success "Terraform plan completed successfully"
            else
                print_error "Terraform plan failed"
                return 1
            fi
            
            print_status "Applying Terraform changes..."
            if terraform apply -input=false -auto-approve tfplan; then
                print_success "Terraform apply completed successfully"
                
                print_status "Terraform outputs:"
                terraform output -json > terraform-outputs.json
                terraform output
                
                # Post-deployment validation
                print_status "Running post-deployment validation..."
                run_post_deployment_checks
            else
                print_error "Terraform apply failed"
                return 1
            fi
            ;;
        destroy)
            print_warning "Destroying infrastructure..."
            if terraform destroy -input=false -auto-approve; then
                print_success "Infrastructure destroyed successfully"
            else
                print_error "Terraform destroy failed"
                return 1
            fi
            ;;
        *)
            print_error "Invalid action: $action"
            return 1
            ;;
    esac
}

# Function to run post-deployment checks
run_post_deployment_checks() {
    print_status "Running post-deployment validation..."
    
    # Check if ECS cluster is active
    local cluster_name="${TF_VAR_project_name}-${TF_VAR_environment}-cluster"
    local cluster_status=$(aws ecs describe-clusters --clusters "$cluster_name" --region "${TF_VAR_aws_region}" --query 'clusters[0].status' --output text 2>/dev/null || echo "NONE")
    
    if [[ "$cluster_status" == "ACTIVE" ]]; then
        print_success "ECS cluster is active"
    else
        print_error "ECS cluster is not active: $cluster_status"
        return 1
    fi
    
    # Check if services are running
    local ui_service="${TF_VAR_project_name}-${TF_VAR_environment}-ui-service"
    local backend_service="${TF_VAR_project_name}-${TF_VAR_environment}-backend-service"
    
    local ui_running=$(aws ecs describe-services --cluster "$cluster_name" --services "$ui_service" --region "${TF_VAR_aws_region}" --query 'services[0].runningCount' --output text 2>/dev/null || echo "0")
    local backend_running=$(aws ecs describe-services --cluster "$cluster_name" --services "$backend_service" --region "${TF_VAR_aws_region}" --query 'services[0].runningCount' --output text 2>/dev/null || echo "0")
    
    if [[ "$ui_running" -gt 0 ]]; then
        print_success "UI service is running ($ui_running tasks)"
    else
        print_error "UI service is not running"
        return 1
    fi
    
    if [[ "$backend_running" -gt 0 ]]; then
        print_success "Backend service is running ($backend_running tasks)"
    else
        print_error "Backend service is not running"
        return 1
    fi
    
    # Check ALB health and URLs
    local alb_dns=$(terraform output -raw frontend_alb_dns_name 2>/dev/null || echo "")
    local backend_alb_dns=$(terraform output -raw backend_internal_alb_dns_name 2>/dev/null || echo "")
    
    if [[ -n "$alb_dns" ]]; then
        print_status "Frontend ALB DNS: $alb_dns"
    fi
    
    if [[ -n "$backend_alb_dns" ]]; then
        print_status "Backend ALB DNS: $backend_alb_dns"
    fi
    
    # Check application URLs
    local app_url=$(terraform output -raw application_url 2>/dev/null || echo "")
    local backend_url=$(terraform output -raw backend_api_url 2>/dev/null || echo "")
    
    if [[ -n "$app_url" ]]; then
        print_status "Application URL: $app_url"
        
        # Test HTTPS endpoint if enabled
        if [[ "$TF_VAR_enable_https" == "true" && "$app_url" == https://* ]]; then
            print_status "Testing HTTPS endpoint..."
            if curl -s -I --max-time 30 "$app_url" | grep -q "HTTP/"; then
                print_success "HTTPS endpoint is responding"
            else
                print_warning "HTTPS endpoint test failed (may need DNS propagation time)"
            fi
        fi
    fi
    
    if [[ -n "$backend_url" ]]; then
        print_status "Backend API URL: $backend_url"
        
        # Test backend health endpoint
        if [[ "$backend_url" == https://* || "$backend_url" == http://* ]]; then
            local health_url="${backend_url}/api/v1/health"
            print_status "Testing backend health endpoint..."
            if curl -s -I --max-time 30 "$health_url" | grep -q "HTTP/"; then
                print_success "Backend health endpoint is responding"
            else
                print_warning "Backend health endpoint test failed (services may still be starting)"
            fi
        fi
    fi
    
    print_success "Post-deployment validation completed"
    return 0
}

# Function to cleanup sensitive files
cleanup() {
    print_status "Cleaning up sensitive files..."
    
    # Remove AWS credentials
    rm -rf ~/.aws
    
    # Remove Terraform state files (if not using remote state)
    if [[ -f "terraform.tfstate" ]]; then
        print_warning "Local state file found. Consider using remote state for CI/CD."
    fi
    
    # Remove plan files
    rm -f tfplan
    
    print_success "Cleanup completed"
}

# Main execution
main() {
    print_status "Starting CI/CD Terraform deployment..."
    print_status "Action: $ACTION"
    print_status "Environment: $TF_VAR_environment"
    print_status "Region: $TF_VAR_aws_region"
    print_status "Project: $TF_VAR_project_name"
    
    # Check if we're in the correct directory
    if [[ ! -f "main.tf" ]]; then
        print_error "main.tf not found. Please ensure the script runs from the infra directory."
        exit 1
    fi
    
    # Setup trap for cleanup
    trap cleanup EXIT
    
    # Execute deployment steps
    check_required_vars
    install_terraform
    setup_aws_credentials
    create_tfvars
    run_terraform "$ACTION"
    
    print_success "CI/CD deployment completed successfully!"
}

# Show usage if help is requested
if [[ "$1" == "--help" || "$1" == "-h" ]]; then
    echo "CI/CD Terraform Deployment Script"
    echo ""
    echo "Required Environment Variables:"
    echo "  AWS_ACCESS_KEY_ID       - AWS access key"
    echo "  AWS_SECRET_ACCESS_KEY   - AWS secret key"
    echo "  TF_VAR_environment      - Environment name (e.g., dev, staging, prod)"
    echo "  TF_VAR_aws_region       - AWS region (e.g., ap-southeast-2)"
    echo ""
    echo "Optional Environment Variables:"
    echo "  TF_VAR_project_name     - Project name (default: whisper-ai)"
    echo "  TF_VAR_ui_port          - UI container port (default: 5174)"
    echo "  TF_VAR_backend_port     - Backend container port (default: 8000)"
    echo "  TF_VAR_enable_https     - Enable HTTPS (default: true)"
    echo "  TF_VAR_domain_name      - Domain name (default: heywhisper.net)"
    echo "  TF_VAR_subdomain        - Frontend subdomain (default: app)"
    echo "  TF_VAR_backend_subdomain - Backend subdomain (default: backend)"
    echo "  TF_VAR_certificate_arn  - ACM certificate ARN (default: pre-configured)"
    echo "  ACTION                  - Action to perform: plan, apply, destroy (default: apply)"
    echo "  TERRAFORM_VERSION       - Terraform version to install (default: 1.6.0)"
    echo "  SKIP_VALIDATION         - Skip validation checks (default: false)"
    echo "  ENABLE_COST_ESTIMATION  - Enable cost estimation (default: true)"
    echo ""
    echo "Examples:"
    echo "  # Deploy with default HTTPS configuration (heywhisper.net)"
    echo "  ACTION=apply ./ci-deploy.sh"
    echo ""
    echo "  # Deploy with custom domain"
    echo "  TF_VAR_domain_name=mydomain.com ACTION=apply ./ci-deploy.sh"
    echo ""
    echo "  # Deploy without HTTPS (development)"
    echo "  TF_VAR_enable_https=false TF_VAR_domain_name='' ACTION=apply ./ci-deploy.sh"
    echo ""
    echo "  # Plan deployment"
    echo "  ACTION=plan ./ci-deploy.sh"
    echo ""
    echo "  # Destroy infrastructure"
    echo "  ACTION=destroy ./ci-deploy.sh"
    exit 0
fi

# Run main function
main