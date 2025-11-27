#!/bin/bash

# Test script for pre-commit hooks
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[FAIL]${NC} $1"
}

# Test counter
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

# Function to run a test
run_test() {
    local test_name="$1"
    local test_command="$2"
    local should_pass="$3"  # true if test should pass, false if should fail
    
    TESTS_RUN=$((TESTS_RUN + 1))
    print_status "Running test: $test_name"
    
    if eval "$test_command" >/dev/null 2>&1; then
        if [[ "$should_pass" == "true" ]]; then
            print_success "$test_name"
            TESTS_PASSED=$((TESTS_PASSED + 1))
        else
            print_error "$test_name (expected to fail but passed)"
            TESTS_FAILED=$((TESTS_FAILED + 1))
        fi
    else
        if [[ "$should_pass" == "false" ]]; then
            print_success "$test_name (correctly failed)"
            TESTS_PASSED=$((TESTS_PASSED + 1))
        else
            print_error "$test_name (expected to pass but failed)"
            TESTS_FAILED=$((TESTS_FAILED + 1))
        fi
    fi
}

# Function to create test file and test hook
test_hook_with_file() {
    local hook_name="$1"
    local test_file="$2"
    local test_content="$3"
    local should_pass="$4"
    
    # Create test file
    echo "$test_content" > "$test_file"
    
    # Test the hook
    run_test "$hook_name with $test_file" ".git/hooks/$hook_name" "$should_pass"
    
    # Clean up
    rm -f "$test_file"
}

print_status "Testing pre-commit hooks..."

# Check if hooks exist
if [[ ! -f ".git/hooks/pre-commit" ]]; then
    print_error "Pre-commit hook not found. Run ./scripts/setup-pre-commit.sh first"
    exit 1
fi

echo "========================================"
echo "Testing Secret Detection"
echo "========================================"

# Test 1: AWS Access Key detection
test_hook_with_file "check-secrets.sh" "test-aws.tf" \
    'variable "access_key" { default = "AKIAIOSFODNN7EXAMPLE" }' \
    "false"

# Test 2: Valid file should pass
test_hook_with_file "check-secrets.sh" "test-valid.tf" \
    'variable "region" { default = "us-west-2" }' \
    "true"

# Test 3: GitHub token detection
test_hook_with_file "check-secrets.sh" "test-github.yml" \
    'token: ghp_1234567890123456789012345678901234567890' \
    "false"

echo "========================================"
echo "Testing AWS Credentials Detection"
echo "========================================"

# Test 4: AWS credentials file
test_hook_with_file "check-aws-credentials.sh" "test-creds" \
    '[default]
aws_access_key_id = AKIAIOSFODNN7EXAMPLE
aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY' \
    "false"

# Test 5: Valid AWS config
test_hook_with_file "check-aws-credentials.sh" "test-config" \
    '[default]
region = us-west-2
output = json' \
    "true"

echo "========================================"
echo "Testing Private Key Detection"
echo "========================================"

# Test 6: Private key detection
test_hook_with_file "check-private-keys.sh" "test-key.pem" \
    '-----BEGIN PRIVATE KEY-----
MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7VJTUt9Us8cKB
-----END PRIVATE KEY-----' \
    "false"

# Test 7: Public key (should pass with warning)
test_hook_with_file "check-private-keys.sh" "test-pub.key" \
    'ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQC7VJTUt9Us8cKB user@host' \
    "true"

echo "========================================"
echo "Testing Large File Detection"
echo "========================================"

# Test 8: Large file detection
print_status "Creating large test file..."
dd if=/dev/zero of=test-large.bin bs=1024 count=1100 2>/dev/null
run_test "Large file detection" ".git/hooks/check-large-files.sh" "false"
rm -f test-large.bin

# Test 9: Normal file size
test_hook_with_file "check-large-files.sh" "test-small.txt" \
    'This is a small file' \
    "true"

echo "========================================"
echo "Testing Terraform Validation"
echo "========================================"

if command -v terraform &> /dev/null; then
    # Test 10: Valid Terraform
    test_hook_with_file "check-terraform.sh" "test-valid.tf" \
        'resource "aws_instance" "example" {
  ami           = "ami-12345678"
  instance_type = "t2.micro"
  
  tags = {
    Name = "example"
  }
}' \
        "true"
    
    # Test 11: Invalid Terraform syntax
    test_hook_with_file "check-terraform.sh" "test-invalid.tf" \
        'resource "aws_instance" "example" {
  ami = "ami-12345678"
  instance_type = "t2.micro"
  # Missing closing brace' \
        "false"
else
    print_warning "Terraform not installed, skipping Terraform tests"
fi

echo "========================================"
echo "Testing YAML/JSON Syntax"
echo "========================================"

# Test 12: Valid YAML
test_hook_with_file "check-syntax.sh" "test-valid.yaml" \
    'name: test
version: 1.0
config:
  enabled: true' \
    "true"

# Test 13: Invalid YAML
test_hook_with_file "check-syntax.sh" "test-invalid.yaml" \
    'name: test
  version: 1.0
 config:
enabled: true' \
    "false"

# Test 14: Valid JSON
test_hook_with_file "check-syntax.sh" "test-valid.json" \
    '{"name": "test", "version": "1.0"}' \
    "true"

# Test 15: Invalid JSON
test_hook_with_file "check-syntax.sh" "test-invalid.json" \
    '{"name": "test", "version": 1.0,}' \
    "false"

echo "========================================"
echo "Testing Shell Script Validation"
echo "========================================"

# Test 16: Valid shell script
test_hook_with_file "check-shell-scripts.sh" "test-valid.sh" \
    '#!/bin/bash
set -e
echo "Hello World"' \
    "true"

# Test 17: Invalid shell script
test_hook_with_file "check-shell-scripts.sh" "test-invalid.sh" \
    '#!/bin/bash
if [ $1 == "test" ]; then
  echo "Missing fi"' \
    "false"

echo "========================================"
echo "Testing Whitespace Checks"
echo "========================================"

# Test 18: File with trailing whitespace
test_hook_with_file "check-whitespace.sh" "test-whitespace.txt" \
    'Line with trailing spaces   
Another line' \
    "false"

# Test 19: Clean file
test_hook_with_file "check-whitespace.sh" "test-clean.txt" \
    'Clean line
Another clean line' \
    "true"

echo "========================================"
echo "Testing Complete Pre-commit Hook"
echo "========================================"

# Test 20: Complete pre-commit hook with clean files
mkdir -p test-dir
echo 'resource "aws_instance" "test" { ami = "ami-12345" }' > test-dir/main.tf
echo '{"valid": "json"}' > test-dir/config.json
echo 'valid: yaml' > test-dir/config.yaml

git add test-dir/
run_test "Complete pre-commit with clean files" ".git/hooks/pre-commit" "true"
git reset HEAD test-dir/
rm -rf test-dir

# Test 21: Complete pre-commit hook with secrets
mkdir -p test-dir-secret
echo 'aws_key = "AKIAIOSFODNN7EXAMPLE"' > test-dir-secret/secret.tf
git add test-dir-secret/
run_test "Complete pre-commit with secrets" ".git/hooks/pre-commit" "false"
git reset HEAD test-dir-secret/
rm -rf test-dir-secret

echo "========================================"
echo "Test Results"
echo "========================================"

print_status "Tests completed!"
echo "Total tests run: $TESTS_RUN"
print_success "Tests passed: $TESTS_PASSED"
print_error "Tests failed: $TESTS_FAILED"

if [[ $TESTS_FAILED -eq 0 ]]; then
    echo ""
    print_success "🎉 All tests passed! Pre-commit hooks are working correctly."
    exit 0
else
    echo ""
    print_error "❌ Some tests failed. Please check the hook configuration."
    exit 1
fi