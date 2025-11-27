#!/bin/bash

# Script to migrate existing Terraform state to remote backend
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
ENVIRONMENT="dev"
BACKUP_STATE=true
FORCE_COPY=false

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
    echo "  -e, --environment ENV   Environment (dev, staging, prod) - default: dev"
    echo "  --no-backup            Skip state backup"
    echo "  --force-copy           Force copy state even if remote exists"
    echo "  -h, --help             Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                     # Migrate to dev environment"
    echo "  $0 -e staging          # Migrate to staging environment"
    echo "  $0 --no-backup        # Skip backup creation"
    exit 1
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --no-backup)
            BACKUP_STATE=false
            shift
            ;;
        --force-copy)
            FORCE_COPY=true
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

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(dev|staging|prod)$ ]]; then
    print_error "Invalid environment: $ENVIRONMENT. Must be dev, staging, or prod."
    exit 1
fi

print_status "Migrating Terraform state to remote backend..."
print_status "Environment: $ENVIRONMENT"
print_status "Backup state: $BACKUP_STATE"

# Check if we're in the infra directory
if [[ ! -f "main.tf" ]]; then
    print_error "main.tf not found. Please run this script from the infra directory."
    exit 1
fi

# Check if backend config exists
BACKEND_CONFIG="config/backend-${ENVIRONMENT}.hcl"
if [[ ! -f "$BACKEND_CONFIG" ]]; then
    print_error "Backend config not found: $BACKEND_CONFIG"
    print_status "Please run the backend setup first:"
    print_status "  cd backend && ./setup-backend.sh"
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

# Backup existing state if it exists
if [[ "$BACKUP_STATE" == "true" && -f "terraform.tfstate" ]]; then
    BACKUP_FILE="terraform.tfstate.backup.$(date +%Y%m%d-%H%M%S)"
    print_status "Creating backup of existing state: $BACKUP_FILE"
    cp terraform.tfstate "$BACKUP_FILE"
    print_success "State backed up to: $BACKUP_FILE"
fi

# Check current backend configuration
print_status "Checking current backend configuration..."
if terraform init -backend=false >/dev/null 2>&1; then
    print_status "Current backend: Local"
else
    print_warning "Unable to determine current backend"
fi

# Initialize with remote backend
print_status "Initializing with remote backend configuration..."
print_status "Using config: $BACKEND_CONFIG"

# Show backend config
print_status "Backend configuration:"
cat "$BACKEND_CONFIG" | sed 's/^/  /'

echo ""
read -p "Do you want to proceed with the migration? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_status "Migration cancelled"
    exit 0
fi

# Perform the migration
print_status "Migrating state to remote backend..."

if [[ "$FORCE_COPY" == "true" ]]; then
    terraform init -backend-config="$BACKEND_CONFIG" -force-copy
else
    terraform init -backend-config="$BACKEND_CONFIG" -migrate-state
fi

if [[ $? -eq 0 ]]; then
    print_success "State migration completed successfully!"
    
    # Verify the migration
    print_status "Verifying migration..."
    if terraform state list >/dev/null 2>&1; then
        print_success "Remote state is accessible and contains resources"
        
        # Show state info
        RESOURCE_COUNT=$(terraform state list | wc -l)
        print_status "Resources in state: $RESOURCE_COUNT"
        
        # Test a plan to ensure everything works
        print_status "Testing terraform plan with remote state..."
        if terraform plan -detailed-exitcode >/dev/null 2>&1; then
            print_success "Terraform plan successful with remote state"
        else
            print_warning "Terraform plan shows changes - this may be expected"
        fi
        
    else
        print_error "Unable to access remote state"
        exit 1
    fi
    
    # Clean up local state files (optional)
    echo ""
    read -p "Do you want to remove local state files? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "Removing local state files..."
        rm -f terraform.tfstate terraform.tfstate.backup
        print_success "Local state files removed"
    else
        print_status "Local state files preserved"
    fi
    
    echo ""
    print_success "✅ Migration to remote backend completed!"
    echo ""
    print_status "Summary:"
    echo "  Environment: $ENVIRONMENT"
    echo "  Backend Config: $BACKEND_CONFIG"
    echo "  Resources: $RESOURCE_COUNT"
    echo ""
    print_status "Next steps:"
    echo "1. Verify your infrastructure: terraform plan"
    echo "2. Share backend config with your team"
    echo "3. Update CI/CD pipelines to use remote backend"
    echo ""
    print_warning "Important: All team members must use the same backend configuration!"
    
else
    print_error "State migration failed"
    exit 1
fi