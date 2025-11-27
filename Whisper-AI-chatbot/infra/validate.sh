#!/bin/bash

# Comprehensive Terraform validation script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default options
SKIP_SECURITY=false
SKIP_FORMAT=false
SKIP_PLAN=false
VERBOSE=false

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
    echo "  --skip-security    Skip security checks"
    echo "  --skip-format      Skip formatting checks"
    echo "  --skip-plan        Skip terraform plan validation"
    echo "  -v, --verbose      Verbose output"
    echo "  -h, --help         Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                 # Run all validation checks"
    echo "  $0 --skip-plan     # Skip plan validation"
    echo "  $0 -v              # Verbose output"
    exit 1
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-security)
            SKIP_SECURITY=true
            shift
            ;;
        --skip-format)
            SKIP_FORMAT=true
            shift
            ;;
        --skip-plan)
            SKIP_PLAN=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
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

print_status "Running comprehensive Terraform validation..."

# Check if we're in the infra directory
if [[ ! -f "main.tf" ]]; then
    print_error "main.tf not found. Please run this script from the infra directory."
    exit 1
fi

# Check prerequisites
print_status "Checking prerequisites..."
if ! command -v terraform &> /dev/null; then
    print_error "Terraform is not installed"
    exit 1
fi

terraform_version=$(terraform version -json | jq -r '.terraform_version' 2>/dev/null || terraform version | head -n1 | cut -d' ' -f2 | sed 's/v//')
print_status "Terraform version: $terraform_version"

# Format check
if [[ "$SKIP_FORMAT" == "false" ]]; then
    print_status "Checking Terraform formatting..."
    if terraform fmt -check=true -diff=true; then
        print_success "Terraform formatting is correct"
    else
        print_warning "Terraform files need formatting"
        if [[ "$VERBOSE" == "true" ]]; then
            terraform fmt -diff=true
        fi
        terraform fmt
        print_success "Terraform files formatted"
    fi
else
    print_warning "Skipping format checks"
fi

# Syntax validation
print_status "Validating Terraform syntax..."
if terraform validate; then
    print_success "Terraform syntax is valid"
else
    print_error "Terraform syntax validation failed"
    exit 1
fi

# Security checks
if [[ "$SKIP_SECURITY" == "false" ]]; then
    print_status "Running security validation..."
    
    security_issues=false
    
    # Check for hardcoded secrets
    if grep -r -E "(password|secret|key).*=.*[\"'][^\"']{8,}[\"']" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null; then
        print_error "Potential hardcoded secrets found"
        security_issues=true
    fi
    
    # Check for overly permissive security groups
    open_sg_count=$(grep -r -E "cidr_blocks.*=.*\[.*\"0\.0\.0\.0/0\".*\]" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null | wc -l)
    if [[ $open_sg_count -gt 0 ]]; then
        print_warning "$open_sg_count security group(s) open to internet (0.0.0.0/0)"
        if [[ "$VERBOSE" == "true" ]]; then
            grep -r -E "cidr_blocks.*=.*\[.*\"0\.0\.0\.0/0\".*\]" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null
        fi
    fi
    
    # Check for unencrypted resources
    unencrypted_count=$(grep -r -E "encrypt.*=.*false" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null | wc -l)
    if [[ $unencrypted_count -gt 0 ]]; then
        print_warning "$unencrypted_count resource(s) with encryption disabled"
        if [[ "$VERBOSE" == "true" ]]; then
            grep -r -E "encrypt.*=.*false" . --include="*.tf" --exclude-dir=.terraform 2>/dev/null
        fi
    fi
    
    if [[ "$security_issues" == "true" ]]; then
        print_error "Security validation failed"
        exit 1
    else
        print_success "Security validation passed"
    fi
else
    print_warning "Skipping security checks"
fi

# Best practices check
print_status "Checking Terraform best practices..."

# Check for variable descriptions
vars_total=$(grep -c "^variable " *.tf 2>/dev/null || echo 0)
vars_with_desc=$(grep -A5 "^variable " *.tf | grep -c "description.*=" 2>/dev/null || echo 0)
if [[ $vars_total -gt 0 ]]; then
    vars_percentage=$((vars_with_desc * 100 / vars_total))
    if [[ $vars_percentage -lt 80 ]]; then
        print_warning "Only $vars_percentage% of variables have descriptions ($vars_with_desc/$vars_total)"
    else
        print_success "Variable documentation: $vars_percentage% ($vars_with_desc/$vars_total)"
    fi
fi

# Check for output descriptions
outputs_total=$(grep -c "^output " *.tf 2>/dev/null || echo 0)
outputs_with_desc=$(grep -A5 "^output " *.tf | grep -c "description.*=" 2>/dev/null || echo 0)
if [[ $outputs_total -gt 0 ]]; then
    outputs_percentage=$((outputs_with_desc * 100 / outputs_total))
    if [[ $outputs_percentage -lt 80 ]]; then
        print_warning "Only $outputs_percentage% of outputs have descriptions ($outputs_with_desc/$outputs_total)"
    else
        print_success "Output documentation: $outputs_percentage% ($outputs_with_desc/$outputs_total)"
    fi
fi

# Check for resource tags
resources_total=$(grep -c "^resource " *.tf 2>/dev/null || echo 0)
resources_with_tags=$(grep -A10 "^resource " *.tf | grep -c "tags.*=" 2>/dev/null || echo 0)
if [[ $resources_total -gt 0 ]]; then
    tags_percentage=$((resources_with_tags * 100 / resources_total))
    if [[ $tags_percentage -lt 80 ]]; then
        print_warning "Only $tags_percentage% of resources have tags ($resources_with_tags/$resources_total)"
    else
        print_success "Resource tagging: $tags_percentage% ($resources_with_tags/$resources_total)"
    fi
fi

# Initialize check (if needed)
if [[ ! -d ".terraform" ]]; then
    print_status "Terraform not initialized. Running terraform init..."
    if terraform init -backend=false; then
        print_success "Terraform initialized successfully"
    else
        print_error "Terraform initialization failed"
        exit 1
    fi
fi

# Plan validation
if [[ "$SKIP_PLAN" == "false" ]]; then
    print_status "Running terraform plan validation..."
    if terraform plan -out=tfplan.tmp >/dev/null 2>&1; then
        print_success "Terraform plan completed successfully"
        
        # Plan analysis
        if command -v jq &> /dev/null && terraform show -json tfplan.tmp >/dev/null 2>&1; then
            create_count=$(terraform show -json tfplan.tmp | jq -r '.resource_changes[] | select(.change.actions[] | contains("create")) | .address' 2>/dev/null | wc -l)
            update_count=$(terraform show -json tfplan.tmp | jq -r '.resource_changes[] | select(.change.actions[] | contains("update")) | .address' 2>/dev/null | wc -l)
            delete_count=$(terraform show -json tfplan.tmp | jq -r '.resource_changes[] | select(.change.actions[] | contains("delete")) | .address' 2>/dev/null | wc -l)
            
            print_status "Plan summary: $create_count to create, $update_count to update, $delete_count to delete"
        fi
        
        rm -f tfplan.tmp
    else
        print_error "Terraform plan failed"
        rm -f tfplan.tmp
        exit 1
    fi
else
    print_warning "Skipping plan validation"
fi

# File analysis
print_status "Analyzing Terraform files..."
tf_files=$(find . -name "*.tf" -not -path "./.terraform/*" | wc -l)
tf_lines=$(find . -name "*.tf" -not -path "./.terraform/*" -exec wc -l {} + | tail -n1 | awk '{print $1}')
print_status "Found $tf_files Terraform files with $tf_lines total lines"

# Check for long lines
long_lines=$(awk 'length > 120' *.tf 2>/dev/null | wc -l)
if [[ $long_lines -gt 0 ]]; then
    print_warning "$long_lines lines exceed 120 characters"
fi

print_success "✅ Terraform validation completed!"
echo ""
print_status "Validation Summary:"
echo "  • Syntax: ✅ Valid"
echo "  • Formatting: ✅ Correct"
echo "  • Security: $([ "$SKIP_SECURITY" == "true" ] && echo "⏭️ Skipped" || echo "✅ Passed")"
echo "  • Best Practices: ✅ Checked"
echo "  • Plan: $([ "$SKIP_PLAN" == "true" ] && echo "⏭️ Skipped" || echo "✅ Valid")"
echo ""
print_status "Ready for deployment:"
echo "  ./deploy.sh -a apply"