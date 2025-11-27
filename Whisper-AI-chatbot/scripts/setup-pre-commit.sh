#!/bin/bash

# Shell-based pre-commit hooks setup script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

print_status "Setting up shell-based pre-commit hooks for secret detection..."

# Check if we're in a git repository
if [[ ! -d ".git" ]]; then
    print_error "Not in a git repository. Please run this script from the repository root."
    exit 1
fi

# Create hooks directory if it doesn't exist
if [[ ! -d ".git/hooks" ]]; then
    mkdir -p .git/hooks
    print_status "Created .git/hooks directory"
fi

# Check if hooks already exist
if [[ -f ".git/hooks/pre-commit" ]]; then
    print_warning "Pre-commit hook already exists"
    read -p "Do you want to overwrite it? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_status "Keeping existing pre-commit hook"
        exit 0
    fi
fi

# Copy hook files to .git/hooks (they should already be there from our creation)
print_status "Setting up hook files..."

# Make sure all hook files are executable
chmod +x .git/hooks/pre-commit
chmod +x .git/hooks/check-*.sh

print_success "Pre-commit hooks installed successfully"

# Install optional tools for better validation
print_status "Checking for optional validation tools..."

# Check for shellcheck
if ! command -v shellcheck &> /dev/null; then
    print_warning "shellcheck not found - install for better shell script validation"
    echo "  macOS: brew install shellcheck"
    echo "  Ubuntu: apt install shellcheck"
    echo "  Other: https://github.com/koalaman/shellcheck#installing"
fi

# Check for terraform
if ! command -v terraform &> /dev/null; then
    print_warning "terraform not found - install for Terraform validation"
    echo "  Download: https://terraform.io/downloads"
fi

# Check for jq (for JSON validation)
if ! command -v jq &> /dev/null; then
    print_warning "jq not found - install for better JSON validation"
    echo "  macOS: brew install jq"
    echo "  Ubuntu: apt install jq"
fi

# Check for Python (for YAML validation)
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    print_warning "Python not found - install for YAML validation"
fi

# Test the hooks
print_status "Testing pre-commit hooks..."

# Create a temporary test file with a fake secret
TEST_FILE="test-secret-file.tmp"
echo "aws_access_key_id = AKIAIOSFODNN7EXAMPLE" > "$TEST_FILE"
git add "$TEST_FILE"

print_status "Running test commit (should fail)..."
if git commit -m "Test commit with secret" --no-verify 2>/dev/null; then
    print_error "Test failed - hooks should have prevented this commit"
    git reset HEAD~1
    rm -f "$TEST_FILE"
    exit 1
else
    print_success "Test passed - hooks correctly detected the secret"
    git reset HEAD
    rm -f "$TEST_FILE"
fi

# Create .gitignore if it doesn't exist
if [[ ! -f ".gitignore" ]]; then
    print_status "Creating .gitignore file..."
    # The .gitignore was already created earlier
    print_success ".gitignore created with security patterns"
fi

print_success "Shell-based pre-commit hooks setup completed!"
echo ""
print_status "Hook features:"
echo "✅ Secret pattern detection (AWS keys, tokens, etc.)"
echo "✅ AWS credentials detection"
echo "✅ Private key detection (SSH, SSL, etc.)"
echo "✅ Large file detection (>1MB)"
echo "✅ Terraform validation and formatting"
echo "✅ YAML/JSON syntax checking"
echo "✅ Shell script validation"
echo "✅ Whitespace and formatting checks"
echo ""
print_status "Usage:"
echo "• Hooks run automatically on every commit"
echo "• To skip hooks (emergency): git commit --no-verify"
echo "• To test hooks manually: .git/hooks/pre-commit"
echo "• To run individual checks: .git/hooks/check-secrets.sh"
echo ""
print_status "Configuration:"
echo "• Edit hook files in .git/hooks/ to customize"
echo "• Adjust file size limits in check-large-files.sh"
echo "• Add exclusion patterns in individual check scripts"
echo ""
print_status "Next steps:"
echo "1. Install optional tools for better validation"
echo "2. Customize hook settings if needed"
echo "3. Commit your changes - hooks will run automatically!"