#!/bin/bash

# Terraform Validation Script
# This script validates Terraform configuration without requiring AWS credentials

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🔧 Terraform Configuration Validation${NC}"
echo "======================================"

cd infra

# Check if terraform is installed
if ! command -v terraform >/dev/null 2>&1; then
    echo -e "${RED}✗ Terraform is not installed${NC}"
    echo "Please install Terraform and try again."
    exit 1
fi

echo -e "${YELLOW}Checking Terraform version...${NC}"
terraform version

echo -e "\n${YELLOW}Formatting Terraform files...${NC}"
if terraform fmt -check -diff; then
    echo -e "${GREEN}✓ All files are properly formatted${NC}"
else
    echo -e "${YELLOW}⚠ Some files need formatting. Running terraform fmt...${NC}"
    terraform fmt
    echo -e "${GREEN}✓ Files formatted${NC}"
fi

echo -e "\n${YELLOW}Validating Terraform configuration syntax...${NC}"

# Check if there's a backend configuration that might cause issues
backend_files=$(find . -name "*.tf" -exec grep -l "backend.*\"s3\"" {} \; 2>/dev/null || true)
if [ -n "$backend_files" ]; then
    echo -e "${YELLOW}⚠ Found S3 backend configuration. Temporarily disabling for validation...${NC}"
    for file in $backend_files; do
        if [ -f "$file" ]; then
            mv "$file" "$file.bak"
        fi
    done
fi

# Initialize without backend for validation
if terraform init >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Terraform initialization successful${NC}"
else
    echo -e "${RED}✗ Terraform initialization failed${NC}"
    # Restore backend files
    for file in *.tf.bak; do
        if [ -f "$file" ]; then
            mv "$file" "${file%.bak}"
        fi
    done 2>/dev/null || true
    exit 1
fi

# Validate configuration
if terraform validate; then
    echo -e "${GREEN}✓ Terraform configuration is valid${NC}"
else
    echo -e "${RED}✗ Terraform configuration has errors${NC}"
    rm -f backend_override.tf
    exit 1
fi

# Clean up
for file in *.tf.bak; do
    if [ -f "$file" ]; then
        mv "$file" "${file%.bak}"
    fi
done 2>/dev/null || true
rm -rf .terraform

echo -e "\n${GREEN}🎉 All validations passed!${NC}"
echo ""
echo "Next steps:"
echo "1. Configure AWS credentials"
echo "2. Run 'terraform init' to initialize with remote backend"
echo "3. Run 'terraform plan' to see planned changes"
echo "4. Run 'terraform apply' to deploy infrastructure"