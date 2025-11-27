#!/bin/bash

# Setup CircleCI Environment Variables for Ngrok Integration
# This script helps you configure the required environment variables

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

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -t, --token TOKEN        Ngrok authentication token"
    echo "  -a, --access-key KEY     AWS access key ID"
    echo "  -s, --secret-key KEY     AWS secret access key"
    echo "  -r, --region REGION      AWS region (default: ap-southeast-2)"
    echo "  -e, --ecr-id ID          AWS ECR registry ID"
    echo "  -p, --project PROJECT    CircleCI project name"
    echo "  -o, --org ORG            CircleCI organization name"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 --token your_token --access-key AKIA... --secret-key wJal... --ecr-id 123456789"
    echo "  $0 --token your_token --access-key AKIA... --secret-key wJal... --ecr-id 123456789 --project your-project --org your-org"
}

# Default values
NGROK_TOKEN=""
AWS_ACCESS_KEY=""
AWS_SECRET_KEY=""
AWS_REGION="ap-southeast-2"
ECR_ID=""
PROJECT_NAME=""
ORG_NAME=""

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -t|--token)
            NGROK_TOKEN="$2"
            shift 2
            ;;
        -a|--access-key)
            AWS_ACCESS_KEY="$2"
            shift 2
            ;;
        -s|--secret-key)
            AWS_SECRET_KEY="$2"
            shift 2
            ;;
        -r|--region)
            AWS_REGION="$2"
            shift 2
            ;;
        -e|--ecr-id)
            ECR_ID="$2"
            shift 2
            ;;
        -p|--project)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -o|--org)
            ORG_NAME="$2"
            shift 2
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

print_status "CircleCI Environment Variables Setup for Ngrok Integration"
echo "=================================================================="

# Check if CircleCI CLI is installed
if ! command -v circleci &> /dev/null; then
    print_error "CircleCI CLI is not installed"
    print_status "Please install it first:"
    echo "  curl -fLSs https://circleci.com/install-cli.sh | sudo bash"
    echo "  or"
    echo "  brew install circleci"
    exit 1
fi

# Check if user is logged in to CircleCI
if ! circleci whoami &> /dev/null; then
    print_error "Not logged in to CircleCI"
    print_status "Please log in first:"
    echo "  circleci auth login"
    exit 1
fi

# Get project and org if not provided
if [ -z "$PROJECT_NAME" ] || [ -z "$ORG_NAME" ]; then
    print_status "Getting project information..."
    
    # List projects to help user identify the correct one
    echo ""
    print_status "Available projects:"
    circleci project list | head -10
    
    echo ""
    if [ -z "$PROJECT_NAME" ]; then
        read -p "Enter your CircleCI project name: " PROJECT_NAME
    fi
    
    if [ -z "$ORG_NAME" ]; then
        read -p "Enter your CircleCI organization name: " ORG_NAME
    fi
fi

# Validate required parameters
if [ -z "$NGROK_TOKEN" ]; then
    print_error "Ngrok token is required"
    echo "Get your token from: https://dashboard.ngrok.com/get-started/your-authtoken"
    exit 1
fi

if [ -z "$AWS_ACCESS_KEY" ]; then
    print_error "AWS access key is required"
    exit 1
fi

if [ -z "$AWS_SECRET_KEY" ]; then
    print_error "AWS secret key is required"
    exit 1
fi

if [ -z "$ECR_ID" ]; then
    print_error "AWS ECR registry ID is required"
    exit 1
fi

print_status "Configuration:"
echo "  Project: $PROJECT_NAME"
echo "  Organization: $ORG_NAME"
echo "  AWS Region: $AWS_REGION"
echo "  ECR ID: $ECR_ID"
echo "  Ngrok Token: ${NGROK_TOKEN:0:10}..."
echo ""

# Confirm before proceeding
read -p "Do you want to set these environment variables? (y/N): " confirm
if [[ ! $confirm =~ ^[Yy]$ ]]; then
    print_status "Cancelled"
    exit 0
fi

print_status "Setting environment variables..."

# Set environment variables
set_env_var() {
    local key="$1"
    local value="$2"
    local description="$3"
    
    print_status "Setting $key..."
    if circleci env set "$key" "$value" --project "$PROJECT_NAME" --org "$ORG_NAME"; then
        print_success "$key set successfully"
    else
        print_error "Failed to set $key"
        return 1
    fi
}

# Set all environment variables
set_env_var "NGROK_AUTHTOKEN" "$NGROK_TOKEN" "Ngrok authentication token"
set_env_var "AWS_ACCESS_KEY_ID" "$AWS_ACCESS_KEY" "AWS access key ID"
set_env_var "AWS_SECRET_ACCESS_KEY" "$AWS_SECRET_KEY" "AWS secret access key"
set_env_var "AWS_DEFAULT_REGION" "$AWS_REGION" "AWS region"
set_env_var "AWS_ECR_REGISTRY_ID" "$ECR_ID" "AWS ECR registry ID"

print_success "All environment variables set successfully!"

echo ""
print_status "Next steps:"
echo "1. Push your changes to the main branch"
echo "2. The ngrok service will be automatically deployed"
echo "3. Check the CircleCI pipeline logs for the public URL"
echo "4. Test your tunnel: curl https://xxxxx.ngrok.io/api/v1/health"

echo ""
print_status "To verify your environment variables:"
echo "  circleci env list --project $PROJECT_NAME --org $ORG_NAME"

echo ""
print_status "To remove environment variables:"
echo "  circleci env unset VARIABLE_NAME --project $PROJECT_NAME --org $ORG_NAME"

print_success "Setup completed successfully!"
