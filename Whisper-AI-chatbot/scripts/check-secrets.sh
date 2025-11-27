#!/bin/bash

# Manual secret detection script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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
    echo "Usage: $0 [OPTIONS] [PATH]"
    echo ""
    echo "Options:"
    echo "  -f, --fix           Fix detected issues automatically where possible"
    echo "  -v, --verbose       Verbose output"
    echo "  -q, --quiet         Quiet mode (errors only)"
    echo "  -u, --update        Update secrets baseline"
    echo "  -h, --help          Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                  # Scan current directory"
    echo "  $0 src/             # Scan specific directory"
    echo "  $0 -f               # Scan and fix issues"
    echo "  $0 -u               # Update baseline"
    exit 1
}

# Default values
FIX_ISSUES=false
VERBOSE=false
QUIET=false
UPDATE_BASELINE=false
SCAN_PATH="."

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -f|--fix)
            FIX_ISSUES=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -q|--quiet)
            QUIET=true
            shift
            ;;
        -u|--update)
            UPDATE_BASELINE=true
            shift
            ;;
        -h|--help)
            usage
            ;;
        -*)
            print_error "Unknown option: $1"
            usage
            ;;
        *)
            SCAN_PATH="$1"
            shift
            ;;
    esac
done

if [[ "$QUIET" == "false" ]]; then
    print_status "Starting secret detection scan..."
    print_status "Scan path: $SCAN_PATH"
    print_status "Fix issues: $FIX_ISSUES"
    print_status "Update baseline: $UPDATE_BASELINE"
fi

# Check if detect-secrets is installed
if ! command -v detect-secrets &> /dev/null; then
    print_error "detect-secrets is not installed. Run: pip install detect-secrets"
    exit 1
fi

# Update baseline if requested
if [[ "$UPDATE_BASELINE" == "true" ]]; then
    print_status "Updating secrets baseline..."
    detect-secrets scan --baseline .secrets.baseline --update "$SCAN_PATH"
    print_success "Baseline updated"
    exit 0
fi

# Run detect-secrets scan
print_status "Running detect-secrets scan..."
SECRETS_FOUND=false

if [[ -f ".secrets.baseline" ]]; then
    # Scan with baseline
    if detect-secrets scan --baseline .secrets.baseline "$SCAN_PATH" --force-use-all-plugins; then
        if [[ "$QUIET" == "false" ]]; then
            print_success "No new secrets detected"
        fi
    else
        SECRETS_FOUND=true
        print_error "New secrets detected!"
    fi
else
    # Scan without baseline
    if detect-secrets scan "$SCAN_PATH" --force-use-all-plugins; then
        if [[ "$QUIET" == "false" ]]; then
            print_success "No secrets detected"
        fi
    else
        SECRETS_FOUND=true
        print_error "Secrets detected!"
    fi
fi

# Additional pattern checks
print_status "Running additional pattern checks..."

# Check for common secret patterns
SECRET_PATTERNS=(
    "AKIA[0-9A-Z]{16}"                          # AWS Access Key
    "aws_secret_access_key.*=.*[A-Za-z0-9/+=]{40}"  # AWS Secret Key
    "password.*=.*['\"][^'\"]{8,}['\"]"         # Password assignments
    "token.*=.*['\"][^'\"]{20,}['\"]"           # Token assignments
    "api_key.*=.*['\"][^'\"]{20,}['\"]"         # API Key assignments
    "private_key.*=.*['\"][^'\"]{100,}['\"]"    # Private keys
    "-----BEGIN.*PRIVATE KEY-----"               # PEM private keys
    "ghp_[A-Za-z0-9]{36}"                       # GitHub Personal Access Token
    "ghs_[A-Za-z0-9]{36}"                       # GitHub App Token
    "sk-[A-Za-z0-9]{48}"                        # OpenAI API Key
)

PATTERN_FOUND=false

for pattern in "${SECRET_PATTERNS[@]}"; do
    if [[ "$VERBOSE" == "true" ]]; then
        print_status "Checking pattern: $pattern"
    fi
    
    if grep -r -E "$pattern" "$SCAN_PATH" --exclude-dir=.git --exclude-dir=node_modules --exclude="*.log" 2>/dev/null; then
        PATTERN_FOUND=true
        print_error "Found potential secret matching pattern: $pattern"
    fi
done

# Check for large files that might contain secrets
print_status "Checking for large files..."
find "$SCAN_PATH" -type f -size +1M -not -path "*/.*" -not -path "*/node_modules/*" -not -path "*/vendor/*" 2>/dev/null | while read -r file; do
    print_warning "Large file detected: $file ($(du -h "$file" | cut -f1))"
done

# Check for common secret file names
print_status "Checking for common secret file names..."
SECRET_FILES=(
    "*.pem"
    "*.key"
    "*.p12"
    "*.pfx"
    "*secret*"
    "*credential*"
    "*.env"
    ".aws/credentials"
    "id_rsa"
    "id_dsa"
    "id_ecdsa"
    "id_ed25519"
)

for pattern in "${SECRET_FILES[@]}"; do
    if find "$SCAN_PATH" -name "$pattern" -type f 2>/dev/null | grep -q .; then
        print_warning "Found files matching secret pattern: $pattern"
        if [[ "$VERBOSE" == "true" ]]; then
            find "$SCAN_PATH" -name "$pattern" -type f 2>/dev/null
        fi
    fi
done

# Fix issues if requested
if [[ "$FIX_ISSUES" == "true" ]]; then
    print_status "Attempting to fix detected issues..."
    
    # Remove trailing whitespace
    find "$SCAN_PATH" -name "*.tf" -o -name "*.yaml" -o -name "*.yml" -o -name "*.json" -o -name "*.sh" | \
        xargs sed -i 's/[[:space:]]*$//'
    
    # Fix line endings
    find "$SCAN_PATH" -name "*.tf" -o -name "*.yaml" -o -name "*.yml" -o -name "*.json" -o -name "*.sh" | \
        xargs -I {} sh -c 'if [[ ! -s "{}" || $(tail -c1 "{}") != "" ]]; then echo >> "{}"; fi'
    
    print_success "Fixed formatting issues"
fi

# Summary
if [[ "$QUIET" == "false" ]]; then
    echo ""
    print_status "Scan Summary:"
    if [[ "$SECRETS_FOUND" == "true" || "$PATTERN_FOUND" == "true" ]]; then
        print_error "❌ Secrets or sensitive data detected!"
        echo ""
        print_status "Recommended actions:"
        echo "1. Remove secrets from code and use environment variables"
        echo "2. Add false positives to .secrets.baseline"
        echo "3. Use AWS Secrets Manager or similar for production secrets"
        echo "4. Update .gitignore to exclude secret files"
        exit 1
    else
        print_success "✅ No secrets detected!"
    fi
fi