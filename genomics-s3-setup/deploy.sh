#!/bin/bash

# Comprehensive Deployment Script for Genomics S3 Infrastructure
# This script handles template upload and deployment of nested stacks

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# Debug logging function
debug_log() {
    if [ "$DEBUG" = "true" ]; then
        echo -e "${CYAN}[DEBUG]${NC} $1" >&2
    fi
}

# Print command function
print_command() {
    if [ "$DEBUG" = "true" ]; then
        echo -e "${MAGENTA}[COMMAND]${NC} $1" >&2
    fi
}

# Default Configuration
MASTER_STACK_NAME="genomics-s3-master"
REPLICATION_STACK_NAME="genomics-s3-replication-destination"
MAIN_REGION="ap-southeast-2"  # Sydney (Primary)
REPLICATION_REGION="ap-southeast-4"  # Melbourne (Secondary)
BUCKET_NAME_PREFIX="genomics-data-bucket"
BUCKET_COUNT=1
ENABLE_REPLICATION="true"
ENABLE_FILE_GATEWAY="false"
FILE_GATEWAY_VPC_ID=""
FILE_GATEWAY_SUBNET_ID=""
FILE_GATEWAY_KEY_PAIR=""
TEMPLATE_BUCKET_NAME=""
ENVIRONMENT="np"  # np or prod
VPC_ID=""
ON_PREMISES_CIDR_BLOCK=""
DEPLOY_MODE="full"  # full, upload-only, deploy-only
SKIP_UPLOAD=false
SKIP_DEPLOY=false
DESTROY=false
DEBUG="${DEBUG:-false}"  # Enable debug logging

# Function to display usage
show_usage() {
    cat << EOF
${GREEN}Genomics S3 Infrastructure Deployment Script${NC}
${BLUE}============================================${NC}

Usage: $0 [OPTIONS]

Options:
    -h, --help                          Show this help message
    --debug                             Enable debug logging (shows commands and detailed logs)
    
    --destroy, --delete                  Destroy/delete all stacks (master stack and replication stacks)
                                        WARNING: This will delete all resources including S3 buckets!
    
    -u, --upload-only                   Upload templates to S3 only (skip deployment)
    -d, --deploy-only                   Deploy only (skip template upload)
    -f, --full                          Full deployment: upload + deploy (default)
    
    -b, --template-bucket BUCKET        S3 bucket name for storing CloudFormation templates
                                        (required for nested stacks, will be created if doesn't exist)
    
    -n, --bucket-name PREFIX             Prefix for S3 bucket names (buckets will be named: {prefix}-1, {prefix}-2, etc.)
                                        (default: genomics-data-bucket)
    
    --bucket-count COUNT                 Number of S3 buckets to create (1-10)
                                        (default: 1)
    
    -s, --stack-name NAME               Custom name for the master stack
                                        (default: genomics-s3-master)
    
    --enable-replication                 Enable cross-region replication (default)
    --disable-replication               Disable cross-region replication
    
    --enable-file-gateway               Enable File Gateway infrastructure
    --file-gateway-vpc VPC_ID           Existing VPC ID for File Gateway (optional)
    --file-gateway-subnet SUBNET_ID     Subnet ID for File Gateway (optional)
    --file-gateway-key-pair KEY_NAME    EC2 Key Pair name for File Gateway instance
    
    -e, --environment ENV               Environment identifier (np or prod)
                                        (default: np)
    
    -p, --region-primary REGION         Primary AWS region
                                        (default: ap-southeast-2 - Sydney)
    
    -r, --region-replication REGION     Replication/secondary AWS region
                                        (default: ap-southeast-4 - Melbourne)
    
    --vpc-id VPC_ID                      VPC ID for S3 VPC Interface Endpoint security group
                                        (optional - for on-premises Storage Gateway)
    
    --on-premises-cidr CIDR              CIDR block for on-premises Storage Gateway network
                                        (optional - default allows all traffic, e.g., 10.0.0.0/16)

Environment Variables:
    TEMPLATE_BUCKET_NAME                 Template bucket name (overrides -b option)
    BUCKET_NAME_PREFIX                   Bucket name prefix (overrides -n option)
    BUCKET_COUNT                         Number of buckets to create (overrides --bucket-count option)
    ENABLE_REPLICATION                   Enable/disable replication (overrides flags)
    REPLICATION_REGION                   Replication region (overrides -r option)

Examples:
    # Full deployment with template bucket
    $0 --template-bucket my-templates-bucket
    
    # Upload templates only
    $0 --upload-only --template-bucket my-templates-bucket
    
    # Deploy only (templates already uploaded)
    $0 --deploy-only --template-bucket my-templates-bucket
    
    # Custom bucket and stack names
    $0 -b my-templates -n my-genomics-bucket -s my-stack-name
    
    # Deploy without replication
    $0 -b my-templates --disable-replication
    
    # Using environment variables
    export TEMPLATE_BUCKET_NAME=my-templates
    $0
    
    # Destroy all stacks
    $0 --destroy
    
    # Destroy with custom stack name
    $0 --destroy --stack-name my-custom-stack

EOF
}

# Parse command-line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_usage
            exit 0
            ;;
        --debug)
            DEBUG="true"
            set -x  # Enable bash trace mode
            shift
            ;;
        --destroy|--delete)
            DESTROY=true
            shift
            ;;
        -u|--upload-only)
            DEPLOY_MODE="upload-only"
            SKIP_DEPLOY=true
            shift
            ;;
        -d|--deploy-only)
            DEPLOY_MODE="deploy-only"
            SKIP_UPLOAD=true
            shift
            ;;
        -f|--full)
            DEPLOY_MODE="full"
            SKIP_UPLOAD=false
            SKIP_DEPLOY=false
            shift
            ;;
        -b|--template-bucket)
            TEMPLATE_BUCKET_NAME="$2"
            shift 2
            ;;
        -n|--bucket-name)
            BUCKET_NAME_PREFIX="$2"
            shift 2
            ;;
        --bucket-count)
            BUCKET_COUNT="$2"
            shift 2
            ;;
        -s|--stack-name)
            MASTER_STACK_NAME="$2"
            shift 2
            ;;
        --enable-replication)
            ENABLE_REPLICATION="true"
            shift
            ;;
        --disable-replication)
            ENABLE_REPLICATION="false"
            shift
            ;;
        --enable-file-gateway)
            ENABLE_FILE_GATEWAY="true"
            shift
            ;;
        --file-gateway-vpc)
            FILE_GATEWAY_VPC_ID="$2"
            shift 2
            ;;
        --file-gateway-subnet)
            FILE_GATEWAY_SUBNET_ID="$2"
            shift 2
            ;;
        --file-gateway-key-pair)
            FILE_GATEWAY_KEY_PAIR="$2"
            shift 2
            ;;
        -e|--environment)
            ENVIRONMENT="$2"
            if [ "$ENVIRONMENT" != "np" ] && [ "$ENVIRONMENT" != "prod" ]; then
                echo -e "${RED}Error: Environment must be 'np' or 'prod'${NC}" >&2
                exit 1
            fi
            shift 2
            ;;
        -p|--region-primary)
            MAIN_REGION="$2"
            shift 2
            ;;
        -r|--region-replication)
            REPLICATION_REGION="$2"
            shift 2
            ;;
        --vpc-id)
            VPC_ID="$2"
            shift 2
            ;;
        --on-premises-cidr)
            ON_PREMISES_CIDR_BLOCK="$2"
            shift 2
            ;;
        *)
            echo -e "${RED}Error: Unknown option: $1${NC}"
            show_usage
            exit 1
            ;;
    esac
done

# Override with environment variables if set
[ -n "$TEMPLATE_BUCKET_NAME" ] || TEMPLATE_BUCKET_NAME="${TEMPLATE_BUCKET_NAME}"

# Enable debug if DEBUG environment variable is set
if [ "${DEBUG}" = "true" ] || [ "${DEBUG}" = "1" ]; then
    DEBUG="true"
    debug_log "Debug mode enabled"
fi

# Print configuration in debug mode
debug_log "=== Configuration ==="
debug_log "MASTER_STACK_NAME: ${MASTER_STACK_NAME}"
debug_log "REPLICATION_STACK_NAME: ${REPLICATION_STACK_NAME}"
debug_log "MAIN_REGION: ${MAIN_REGION}"
debug_log "REPLICATION_REGION: ${REPLICATION_REGION}"
debug_log "BUCKET_NAME_PREFIX: ${BUCKET_NAME_PREFIX}"
debug_log "BUCKET_COUNT: ${BUCKET_COUNT}"
debug_log "ENABLE_REPLICATION: ${ENABLE_REPLICATION}"
debug_log "ENABLE_FILE_GATEWAY: ${ENABLE_FILE_GATEWAY}"
debug_log "FILE_GATEWAY_VPC_ID: ${FILE_GATEWAY_VPC_ID}"
debug_log "FILE_GATEWAY_SUBNET_ID: ${FILE_GATEWAY_SUBNET_ID}"
debug_log "FILE_GATEWAY_KEY_PAIR: ${FILE_GATEWAY_KEY_PAIR}"
debug_log "TEMPLATE_BUCKET_NAME: ${TEMPLATE_BUCKET_NAME}"
debug_log "ENVIRONMENT: ${ENVIRONMENT}"
debug_log "VPC_ID: ${VPC_ID}"
debug_log "ON_PREMISES_CIDR_BLOCK: ${ON_PREMISES_CIDR_BLOCK}"
debug_log "DEPLOY_MODE: ${DEPLOY_MODE}"
debug_log "SKIP_UPLOAD: ${SKIP_UPLOAD}"
debug_log "SKIP_DEPLOY: ${SKIP_DEPLOY}"
debug_log "Current directory: $(pwd)"
debug_log "AWS Account ID: $(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo 'Not available')"
debug_log "===================="
[ -n "$BUCKET_NAME_PREFIX" ] || BUCKET_NAME_PREFIX="${BUCKET_NAME_PREFIX:-genomics-data-bucket}"
[ -n "$BUCKET_COUNT" ] || BUCKET_COUNT="${BUCKET_COUNT:-1}"

# Validate bucket count
if ! [[ "$BUCKET_COUNT" =~ ^[0-9]+$ ]] || [ "$BUCKET_COUNT" -lt 1 ] || [ "$BUCKET_COUNT" -gt 10 ]; then
    echo -e "${RED}Error: BucketCount must be between 1 and 10${NC}"
    exit 1
fi
[ -n "$ENABLE_REPLICATION" ] || ENABLE_REPLICATION="${ENABLE_REPLICATION:-true}"
[ -n "$REPLICATION_REGION" ] || REPLICATION_REGION="${REPLICATION_REGION:-ap-southeast-4}"

# Validate regions
if [ "$MAIN_REGION" != "ap-southeast-2" ]; then
    echo -e "${YELLOW}Warning: Primary region is not ap-southeast-2 (Sydney)${NC}"
fi

if [ "$REPLICATION_REGION" != "ap-southeast-4" ]; then
    echo -e "${YELLOW}Warning: Replication region is not ap-southeast-4 (Melbourne)${NC}"
fi

# Display banner
echo -e "${GREEN}Genomics S3 Infrastructure Deployment Script${NC}"
echo -e "${BLUE}============================================${NC}"
echo ""
echo "Configuration:"
echo "  Primary Region:        ${MAIN_REGION} (Sydney)"
echo "  Replication Region:    ${REPLICATION_REGION} (Melbourne)"
echo "  Bucket Name Prefix:   ${BUCKET_NAME_PREFIX}"
echo "  Bucket Count:         ${BUCKET_COUNT}"
echo "  Master Stack Name:    ${MASTER_STACK_NAME}"
echo "  Environment:          ${ENVIRONMENT}"
echo "  Replication:          ${ENABLE_REPLICATION}"
echo "  File Gateway:         ${ENABLE_FILE_GATEWAY}"
echo "  Mode:                 ${DEPLOY_MODE}"
if [ -n "$TEMPLATE_BUCKET_NAME" ]; then
    echo "  Template Bucket:      ${TEMPLATE_BUCKET_NAME}"
else
    echo "  Template Bucket:      ${YELLOW}Not specified${NC}"
fi
echo ""

# Get AWS Account ID
echo "Checking AWS credentials..."
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
if [ -z "$ACCOUNT_ID" ]; then
    echo -e "${RED}Error: AWS CLI not configured or no credentials found${NC}"
    echo "Please configure AWS CLI: aws configure"
    exit 1
fi
echo -e "${GREEN}AWS Account ID: ${ACCOUNT_ID}${NC}"
echo ""

# Function: Upload templates to S3
upload_templates() {
    if [ -z "$TEMPLATE_BUCKET_NAME" ]; then
        echo -e "${YELLOW}Template bucket name required for upload.${NC}"
        read -p "Enter template bucket name: " TEMPLATE_BUCKET_NAME
        if [ -z "$TEMPLATE_BUCKET_NAME" ]; then
            echo -e "${RED}Error: Template bucket name is required${NC}"
            exit 1
        fi
    fi
    
    echo -e "${YELLOW}=== Uploading Templates to S3 ===${NC}"
    echo "Template bucket: ${TEMPLATE_BUCKET_NAME}"
    echo ""
    
    # Check if bucket exists in primary region, create if not
    if ! aws s3 ls "s3://${TEMPLATE_BUCKET_NAME}" --region "$MAIN_REGION" &>/dev/null 2>&1; then
        echo -e "${YELLOW}Creating template bucket in ${MAIN_REGION}: ${TEMPLATE_BUCKET_NAME}${NC}"
        aws s3 mb "s3://${TEMPLATE_BUCKET_NAME}" --region "$MAIN_REGION"
        
        # Enable versioning
        aws s3api put-bucket-versioning \
            --bucket "$TEMPLATE_BUCKET_NAME" \
            --versioning-configuration Status=Enabled \
            --region "$MAIN_REGION" 2>/dev/null || true
        
        # Enable encryption
        aws s3api put-bucket-encryption \
            --bucket "$TEMPLATE_BUCKET_NAME" \
            --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}' \
            --region "$MAIN_REGION" 2>/dev/null || true
        
        echo -e "${GREEN}✓ Template bucket created${NC}"
    else
        echo -e "${GREEN}✓ Template bucket already exists${NC}"
    fi
    
    echo ""
    echo "Uploading templates..."
    debug_log "Searching for YAML template files in current directory..."
    
    # Find all YAML CloudFormation template files in current directory
    # Exclude: master-stack.yaml (not a nested stack template), .yamllint.yml (config file)
    YAML_FILES=$(find . -maxdepth 1 \( -name "*.yaml" -o -name "*.yml" \) \
        ! -name "master-stack.yaml" \
        ! -name ".yamllint.yml" \
        ! -name "*.config.yaml" \
        ! -name "*.config.yml" \
        | grep -E "\.(yaml|yml)$" \
        | sort)
    
    if [ -z "$YAML_FILES" ]; then
        echo -e "${RED}Error: No YAML template files found in current directory${NC}"
        exit 1
    fi
    
    debug_log "Found YAML files:"
    while IFS= read -r yaml_file; do
        if [ -n "$yaml_file" ]; then
            debug_log "  - $yaml_file"
        fi
    done <<< "$YAML_FILES"
    
    UPLOADED_FILES=()
    FAILED_FILES=()
    
    # Upload each YAML file
    while IFS= read -r yaml_file; do
        if [ -n "$yaml_file" ]; then
            # Remove ./ prefix if present
            filename=$(basename "$yaml_file")
            
            echo -e "${YELLOW}Uploading ${filename}...${NC}"
            debug_log "Uploading file: ${filename}"
            debug_log "Source: ${filename}"
            debug_log "Destination: s3://${TEMPLATE_BUCKET_NAME}/${filename}"
            debug_log "Region: ${MAIN_REGION}"
            
            # Build and print the command
            UPLOAD_CMD="aws s3 cp \"${filename}\" \"s3://${TEMPLATE_BUCKET_NAME}/${filename}\" --region \"${MAIN_REGION}\" --content-type \"text/yaml\""
            print_command "${UPLOAD_CMD}"
            
            if aws s3 cp "$filename" \
                "s3://${TEMPLATE_BUCKET_NAME}/${filename}" \
                --region "$MAIN_REGION" \
                --content-type "text/yaml" \
                --quiet 2>/dev/null; then
                echo -e "${GREEN}✓ Uploaded ${filename}${NC}"
                debug_log "Successfully uploaded ${filename}"
                UPLOADED_FILES+=("$filename")
            else
                echo -e "${RED}✗ Failed to upload ${filename}${NC}"
                debug_log "Failed to upload ${filename}"
                # Try with verbose output in debug mode
                if [ "$DEBUG" = "true" ]; then
                    echo "Retrying with verbose output..."
                    aws s3 cp "$filename" \
                        "s3://${TEMPLATE_BUCKET_NAME}/${filename}" \
                        --region "$MAIN_REGION" \
                        --content-type "text/yaml"
                fi
                FAILED_FILES+=("$filename")
            fi
        fi
    done <<< "$YAML_FILES"
    
    # Upload replication-specific templates to replication region if different
    if [ "$REPLICATION_REGION" != "$MAIN_REGION" ]; then
        # Create bucket in replication region if needed
        if ! aws s3 ls "s3://${TEMPLATE_BUCKET_NAME}" --region "$REPLICATION_REGION" &>/dev/null 2>&1; then
            echo -e "${YELLOW}Creating template bucket in replication region ${REPLICATION_REGION}...${NC}"
            aws s3 mb "s3://${TEMPLATE_BUCKET_NAME}" --region "$REPLICATION_REGION"
            
            aws s3api put-bucket-versioning \
                --bucket "$TEMPLATE_BUCKET_NAME" \
                --versioning-configuration Status=Enabled \
                --region "$REPLICATION_REGION" 2>/dev/null || true
            
            aws s3api put-bucket-encryption \
                --bucket "$TEMPLATE_BUCKET_NAME" \
                --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}' \
                --region "$REPLICATION_REGION" 2>/dev/null || true
        fi
        
        # Upload replication-destination-bucket.yaml to replication region
        if [ -f "replication-destination-bucket.yaml" ]; then
            echo -e "${YELLOW}Uploading replication-destination-bucket.yaml to replication region...${NC}"
            if aws s3 cp replication-destination-bucket.yaml \
                "s3://${TEMPLATE_BUCKET_NAME}/replication-destination-bucket.yaml" \
                --region "$REPLICATION_REGION" \
                --content-type "text/yaml" \
                --quiet 2>/dev/null; then
                echo -e "${GREEN}✓ Uploaded replication-destination-bucket.yaml to ${REPLICATION_REGION}${NC}"
            else
                echo -e "${YELLOW}Warning: Failed to upload replication-destination-bucket.yaml to replication region${NC}"
            fi
        fi
    fi
    
    echo ""
    
    # Summary
    if [ ${#FAILED_FILES[@]} -eq 0 ]; then
        echo -e "${GREEN}✓ All templates uploaded successfully!${NC}"
    else
        echo -e "${YELLOW}Upload completed with ${#FAILED_FILES[@]} failure(s)${NC}"
        echo -e "${RED}Failed files: ${FAILED_FILES[*]}${NC}"
        if [ ${#UPLOADED_FILES[@]} -eq 0 ]; then
            echo -e "${RED}Error: No templates were uploaded successfully${NC}"
            exit 1
        fi
    fi
    
    echo ""
    echo "Uploaded templates:"
    for file in "${UPLOADED_FILES[@]}"; do
        echo "  - s3://${TEMPLATE_BUCKET_NAME}/${file}"
    done
    echo ""
}

# Function: Deploy replication destination buckets (one per source bucket)
deploy_replication_buckets() {
    if [ "$ENABLE_REPLICATION" != "true" ]; then
        return 0
    fi
    
    # Output messages to stderr so they don't interfere with stdout capture
    echo -e "${YELLOW}=== Deploying Replication Destination Buckets ===${NC}" >&2
    echo "Region: ${REPLICATION_REGION} (Melbourne - Secondary)" >&2
    echo "Count: ${BUCKET_COUNT}" >&2
    echo "" >&2
    
    # Note: Replication ARNs are auto-constructed by the master stack
    # We still need to deploy the buckets, but the master stack will construct the ARNs
    
    # Check if template is available in S3 or use local file
    TEMPLATE_FILE=""
    TEMP_TEMPLATE_FILE=""
    
    if [ -n "$TEMPLATE_BUCKET_NAME" ]; then
        S3_TEMPLATE_PATH="s3://${TEMPLATE_BUCKET_NAME}/replication-destination-bucket.yaml"
        debug_log "Checking for template in S3: ${S3_TEMPLATE_PATH}"
        if aws s3 ls "$S3_TEMPLATE_PATH" --region "$REPLICATION_REGION" &>/dev/null 2>&1; then
            # Download template from S3 to a temporary file
            TEMP_TEMPLATE_FILE=$(mktemp /tmp/replication-destination-bucket-XXXXXX.yaml)
            debug_log "Downloading template from S3: ${S3_TEMPLATE_PATH}"
            
            DOWNLOAD_CMD="aws s3 cp \"${S3_TEMPLATE_PATH}\" \"${TEMP_TEMPLATE_FILE}\" --region \"${REPLICATION_REGION}\""
            print_command "${DOWNLOAD_CMD}"
            
            if aws s3 cp "$S3_TEMPLATE_PATH" "$TEMP_TEMPLATE_FILE" --region "$REPLICATION_REGION" >/dev/null 2>&1; then
                TEMPLATE_FILE="$TEMP_TEMPLATE_FILE"
                debug_log "Template downloaded to: ${TEMPLATE_FILE}"
            else
                echo -e "${YELLOW}Failed to download template from S3, using local file...${NC}" >&2
                debug_log "Failed to download template from S3, falling back to local file"
                TEMPLATE_FILE="replication-destination-bucket.yaml"
            fi
        else
            echo -e "${YELLOW}Template not found in S3, using local file...${NC}" >&2
            debug_log "Template not found in S3, using local file"
            TEMPLATE_FILE="replication-destination-bucket.yaml"
        fi
    else
        TEMPLATE_FILE="replication-destination-bucket.yaml"
        debug_log "Using local template file: ${TEMPLATE_FILE}"
    fi
    
    # Get AWS Account ID
    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
    if [ -z "$ACCOUNT_ID" ]; then
        echo -e "${RED}Error: Failed to get AWS Account ID${NC}" >&2
        exit 1
    fi
    
    # Deploy replication destination bucket for each source bucket
    for i in $(seq 1 ${BUCKET_COUNT}); do
        # Source bucket name pattern: {prefix}-{i}-{accountId}
        # Replication bucket will be: {prefix}-{i}-replica-{accountId}
        # Note: SourceBucketName parameter should be just {prefix}-{i} (without account ID)
        # because replication template creates: ${SourceBucketName}-replica-${SourceAccountId}
        CURRENT_BUCKET_NAME_PREFIX="${BUCKET_NAME_PREFIX}-${i}"
        CURRENT_SOURCE_BUCKET_NAME="${CURRENT_BUCKET_NAME_PREFIX}-${ACCOUNT_ID}"
        CURRENT_STACK_NAME="${REPLICATION_STACK_NAME}-${i}"
        SOURCE_BUCKET_ARN="arn:aws:s3:::${CURRENT_SOURCE_BUCKET_NAME}"
        # For replication template, pass just the prefix (without account ID)
        REPLICATION_SOURCE_BUCKET_NAME="${CURRENT_BUCKET_NAME_PREFIX}"
        
        echo -e "${YELLOW}Deploying replication bucket ${i}/${BUCKET_COUNT}...${NC}" >&2
        
        # Check if replication stack already exists
        if aws cloudformation describe-stacks --stack-name "$CURRENT_STACK_NAME" --region "$REPLICATION_REGION" &>/dev/null 2>&1; then
            echo "Replication stack ${i} already exists. Skipping..." >&2
            continue
        fi
        
        debug_log "=== Deploying Replication Destination Bucket ${i} ==="
        debug_log "Stack Name: ${CURRENT_STACK_NAME}"
        debug_log "Region: ${REPLICATION_REGION}"
        debug_log "Source Bucket Name: ${CURRENT_SOURCE_BUCKET_NAME}"
        debug_log "Source Bucket ARN: ${SOURCE_BUCKET_ARN}"
        debug_log "Source Account ID: ${ACCOUNT_ID}"
        debug_log "Template File: ${TEMPLATE_FILE}"
        
        # Build and print the command
        # Note: SourceBucketName should be just the prefix (without account ID)
        # because replication template creates: ${SourceBucketName}-replica-${SourceAccountId}
        DEPLOY_CMD="aws cloudformation deploy --template-file \"${TEMPLATE_FILE}\" --stack-name \"${CURRENT_STACK_NAME}\" --parameter-overrides SourceBucketName=\"${REPLICATION_SOURCE_BUCKET_NAME}\" SourceBucketArn=\"${SOURCE_BUCKET_ARN}\" SourceAccountId=\"${ACCOUNT_ID}\" --region \"${REPLICATION_REGION}\" --capabilities CAPABILITY_NAMED_IAM"
        print_command "${DEPLOY_CMD}"
        
        # Execute the command - redirect all output to stderr so it doesn't interfere with stdout capture
        aws cloudformation deploy \
            --template-file "$TEMPLATE_FILE" \
            --stack-name "$CURRENT_STACK_NAME" \
            --parameter-overrides \
                SourceBucketName="$REPLICATION_SOURCE_BUCKET_NAME" \
                SourceBucketArn="$SOURCE_BUCKET_ARN" \
                SourceAccountId="$ACCOUNT_ID" \
            --region "$REPLICATION_REGION" \
            --capabilities CAPABILITY_NAMED_IAM >&2 || {
                echo -e "${RED}Error: Failed to deploy replication destination bucket ${i}${NC}" >&2
                debug_log "Deployment failed. Check CloudFormation console for details."
                # Clean up temp file if it exists
                [ -n "$TEMP_TEMPLATE_FILE" ] && [ -f "$TEMP_TEMPLATE_FILE" ] && rm -f "$TEMP_TEMPLATE_FILE"
                exit 1
            }
        
        echo "Waiting for stack ${i} to be ready..." >&2
        aws cloudformation wait stack-create-update-complete \
            --stack-name "$CURRENT_STACK_NAME" \
            --region "$REPLICATION_REGION" >&2 || true
        
        # Verify the replication bucket was created successfully by checking CloudFormation stack outputs
        # Replication bucket name: ${REPLICATION_SOURCE_BUCKET_NAME}-replica-${ACCOUNT_ID}
        REPLICATION_BUCKET_NAME="${REPLICATION_SOURCE_BUCKET_NAME}-replica-${ACCOUNT_ID}"
        echo "Verifying replication bucket from stack outputs: ${REPLICATION_BUCKET_NAME}..." >&2
        
        # Get bucket name from CloudFormation stack output (most reliable method)
        MAX_RETRIES=30
        RETRY_COUNT=0
        BUCKET_VERIFIED=false
        while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
            # Check CloudFormation stack output for bucket name
            STACK_BUCKET_NAME=$(aws cloudformation describe-stacks \
                --stack-name "$CURRENT_STACK_NAME" \
                --region "$REPLICATION_REGION" \
                --query 'Stacks[0].Outputs[?OutputKey==`ReplicationDestinationBucketName`].OutputValue' \
                --output text 2>/dev/null || echo "")
            
            if [ -n "$STACK_BUCKET_NAME" ] && [ "$STACK_BUCKET_NAME" != "None" ]; then
                # Verify versioning is enabled (required for replication)
                VERSIONING_STATUS=$(aws s3api get-bucket-versioning --bucket "$STACK_BUCKET_NAME" --region "$REPLICATION_REGION" --query 'Status' --output text 2>/dev/null || echo "")
                if [ "$VERSIONING_STATUS" = "Enabled" ]; then
                    echo -e "${GREEN}✓ Replication bucket ${i} verified and ready (versioning enabled)${NC}" >&2
                    debug_log "Bucket name from stack: ${STACK_BUCKET_NAME}"
                    BUCKET_VERIFIED=true
                    break
                else
                    echo "Bucket created but versioning not yet enabled, waiting..." >&2
                fi
            else
                echo "Waiting for stack output to be available (attempt ${RETRY_COUNT}/${MAX_RETRIES})..." >&2
            fi
            RETRY_COUNT=$((RETRY_COUNT + 1))
            if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
                sleep 2
            fi
        done
        
        if [ "$BUCKET_VERIFIED" = "false" ]; then
            echo -e "${RED}Error: Could not verify replication bucket ${i} from stack outputs after ${MAX_RETRIES} attempts${NC}" >&2
            echo "Expected bucket name: ${REPLICATION_BUCKET_NAME}" >&2
            echo "Stack name: ${CURRENT_STACK_NAME}" >&2
            echo "Region: ${REPLICATION_REGION}" >&2
            debug_log "Bucket verification failed after ${MAX_RETRIES} attempts"
            exit 1
        fi
        
        echo -e "${GREEN}✓ Replication bucket ${i} deployed${NC}" >&2
    done
    
    # Clean up temp file if it was created
    if [ -n "$TEMP_TEMPLATE_FILE" ] && [ -f "$TEMP_TEMPLATE_FILE" ]; then
        debug_log "Cleaning up temporary template file: ${TEMP_TEMPLATE_FILE}"
        rm -f "$TEMP_TEMPLATE_FILE"
    fi
    
    echo -e "${GREEN}✓ All replication destination buckets deployed and verified${NC}" >&2
    
    # Final verification: Check all replication buckets via CloudFormation stack outputs
    # This is more reliable than head-bucket which can fail due to permissions or timing
    echo "Performing final verification of all replication buckets via stack outputs..." >&2
    ALL_BUCKETS_READY=true
    
    for i in $(seq 1 ${BUCKET_COUNT}); do
        CURRENT_STACK_NAME="${REPLICATION_STACK_NAME}-${i}"
        CURRENT_BUCKET_NAME_PREFIX="${BUCKET_NAME_PREFIX}-${i}"
        CURRENT_SOURCE_BUCKET_NAME="${CURRENT_BUCKET_NAME_PREFIX}-${ACCOUNT_ID}"
        # Replication bucket name: {prefix}-{i}-replica-{accountId}
        EXPECTED_REPLICATION_BUCKET_NAME="${CURRENT_BUCKET_NAME_PREFIX}-replica-${ACCOUNT_ID}"
        
        # Get bucket name from CloudFormation stack output
        STACK_BUCKET_NAME=$(aws cloudformation describe-stacks \
            --stack-name "$CURRENT_STACK_NAME" \
            --region "$REPLICATION_REGION" \
            --query 'Stacks[0].Outputs[?OutputKey==`ReplicationDestinationBucketName`].OutputValue' \
            --output text 2>/dev/null || echo "")
        
        if [ -z "$STACK_BUCKET_NAME" ] || [ "$STACK_BUCKET_NAME" = "None" ]; then
            echo -e "${RED}Error: Could not get bucket name from stack ${i} (${CURRENT_STACK_NAME})${NC}" >&2
            ALL_BUCKETS_READY=false
            continue
        fi
        
        # Verify bucket name matches expected pattern
        if [ "$STACK_BUCKET_NAME" != "$EXPECTED_REPLICATION_BUCKET_NAME" ]; then
            echo -e "${YELLOW}Warning: Bucket name mismatch for stack ${i}${NC}" >&2
            echo "  Expected: ${EXPECTED_REPLICATION_BUCKET_NAME}" >&2
            echo "  Actual: ${STACK_BUCKET_NAME}" >&2
            # Continue anyway as the bucket exists, just name might be slightly different
        fi
        
        # Verify versioning is enabled
        VERSIONING_STATUS=$(aws s3api get-bucket-versioning --bucket "$STACK_BUCKET_NAME" --region "$REPLICATION_REGION" --query 'Status' --output text 2>/dev/null || echo "")
        if [ "$VERSIONING_STATUS" != "Enabled" ]; then
            echo -e "${RED}Error: Replication bucket ${i} (${STACK_BUCKET_NAME}) does not have versioning enabled (Status: ${VERSIONING_STATUS})${NC}" >&2
            ALL_BUCKETS_READY=false
            continue
        fi
        
        # Get the actual ARN from stack output
        STACK_BUCKET_ARN=$(aws cloudformation describe-stacks \
            --stack-name "$CURRENT_STACK_NAME" \
            --region "$REPLICATION_REGION" \
            --query 'Stacks[0].Outputs[?OutputKey==`ReplicationDestinationBucketArn`].OutputValue' \
            --output text 2>/dev/null || echo "")
        
        # Construct expected ARN (what master stack will use)
        EXPECTED_ARN="arn:aws:s3:::${STACK_BUCKET_NAME}"
        
        if [ -n "$STACK_BUCKET_ARN" ] && [ "$STACK_BUCKET_ARN" != "None" ]; then
            if [ "$STACK_BUCKET_ARN" != "$EXPECTED_ARN" ]; then
                echo -e "${YELLOW}Warning: ARN mismatch for bucket ${i}${NC}" >&2
                echo "  Expected ARN: ${EXPECTED_ARN}" >&2
                echo "  Actual ARN: ${STACK_BUCKET_ARN}" >&2
            fi
            debug_log "Bucket ${i}: ${STACK_BUCKET_NAME} - verified (versioning: ${VERSIONING_STATUS}, ARN: ${STACK_BUCKET_ARN})"
        else
            debug_log "Bucket ${i}: ${STACK_BUCKET_NAME} - verified (versioning: ${VERSIONING_STATUS}, ARN: not available from stack)"
        fi
    done
    
    if [ "$ALL_BUCKETS_READY" = "false" ]; then
        echo -e "${RED}Error: Not all replication buckets are ready. Cannot proceed with master stack deployment.${NC}" >&2
        echo "Checking stack status..." >&2
        for i in $(seq 1 ${BUCKET_COUNT}); do
            CURRENT_STACK_NAME="${REPLICATION_STACK_NAME}-${i}"
            STACK_STATUS=$(aws cloudformation describe-stacks \
                --stack-name "$CURRENT_STACK_NAME" \
                --region "$REPLICATION_REGION" \
                --query 'Stacks[0].StackStatus' \
                --output text 2>/dev/null || echo "NOT_FOUND")
            echo "  Stack ${i} (${CURRENT_STACK_NAME}): ${STACK_STATUS}" >&2
        done
        exit 1
    fi
    
    echo -e "${GREEN}✓ All ${BUCKET_COUNT} replication buckets verified and ready${NC}" >&2
    echo "Verifying ARN construction matches actual bucket ARNs..." >&2
    for i in $(seq 1 ${BUCKET_COUNT}); do
        CURRENT_STACK_NAME="${REPLICATION_STACK_NAME}-${i}"
        CURRENT_BUCKET_NAME_PREFIX="${BUCKET_NAME_PREFIX}-${i}"
        CURRENT_SOURCE_BUCKET_NAME="${CURRENT_BUCKET_NAME_PREFIX}-${ACCOUNT_ID}"
        # Replication bucket name: {prefix}-{i}-replica-{accountId}
        EXPECTED_REPLICATION_BUCKET_NAME="${CURRENT_BUCKET_NAME_PREFIX}-replica-${ACCOUNT_ID}"
        
        # Get actual ARN from stack
        ACTUAL_ARN=$(aws cloudformation describe-stacks \
            --stack-name "$CURRENT_STACK_NAME" \
            --region "$REPLICATION_REGION" \
            --query 'Stacks[0].Outputs[?OutputKey==`ReplicationDestinationBucketArn`].OutputValue' \
            --output text 2>/dev/null || echo "")
        
        # Construct ARN as master stack does
        CONSTRUCTED_ARN="arn:aws:s3:::${EXPECTED_REPLICATION_BUCKET_NAME}"
        
        if [ -n "$ACTUAL_ARN" ] && [ "$ACTUAL_ARN" != "None" ]; then
            if [ "$ACTUAL_ARN" != "$CONSTRUCTED_ARN" ]; then
                echo -e "${RED}Error: ARN mismatch for bucket ${i}${NC}" >&2
                echo "  Constructed ARN (master stack): ${CONSTRUCTED_ARN}" >&2
                echo "  Actual ARN (from stack): ${ACTUAL_ARN}" >&2
                echo -e "${RED}This will cause replication configuration to fail!${NC}" >&2
                exit 1
            else
                debug_log "Bucket ${i} ARN matches: ${CONSTRUCTED_ARN}"
            fi
        fi
    done
    echo -e "${GREEN}✓ All ARNs verified and match${NC}" >&2
    
    # Add a short delay to ensure buckets are fully propagated before master stack deployment
    echo "Waiting for buckets to be fully propagated (5 seconds)..." >&2
    sleep 5
    
    # Note: ARNs are auto-constructed by master stack, so we don't return anything
}

# Function: Deploy master stack
deploy_master_stack() {
    echo -e "${YELLOW}=== Deploying Master Stack ===${NC}"
    echo "Region: ${MAIN_REGION} (Sydney - Primary)"
    echo ""
    
    if [ -z "$TEMPLATE_BUCKET_NAME" ]; then
        echo -e "${RED}Error: Template bucket name is required for nested stack deployment${NC}"
        echo "Please provide template bucket name with -b option or set TEMPLATE_BUCKET_NAME environment variable"
        exit 1
    fi
    
    # Validate TemplateBucketName is not empty
    if [ -z "$TEMPLATE_BUCKET_NAME" ] || [ "$TEMPLATE_BUCKET_NAME" = "" ]; then
        echo -e "${RED}Error: Template bucket name is empty${NC}"
        echo "Please provide template bucket name with -b option or set TEMPLATE_BUCKET_NAME environment variable"
        exit 1
    fi
    
    # Trim whitespace from TemplateBucketName
    TEMPLATE_BUCKET_NAME=$(echo "$TEMPLATE_BUCKET_NAME" | xargs)
    
    # Deploy replication destination buckets if replication is enabled
    if [ "$ENABLE_REPLICATION" = "true" ]; then
        deploy_replication_buckets
        echo -e "${GREEN}✓ Replication destination buckets deployed${NC}"
    fi
    
    # Build parameters array
    # TemplateBucketName is always required and passed from -b/--template-bucket argument
    PARAM_ARGS=(
        "ParameterKey=BucketCount,ParameterValue=${BUCKET_COUNT}"
        "ParameterKey=BucketNamePrefix,ParameterValue=${BUCKET_NAME_PREFIX}"
        "ParameterKey=EnableReplication,ParameterValue=${ENABLE_REPLICATION}"
        "ParameterKey=EnableFileGateway,ParameterValue=${ENABLE_FILE_GATEWAY}"
        "ParameterKey=TemplateBucketName,ParameterValue=${TEMPLATE_BUCKET_NAME}"
        "ParameterKey=Environment,ParameterValue=${ENVIRONMENT}"
        "ParameterKey=ReplicationRegion,ParameterValue=${REPLICATION_REGION}"
    )
    
    # Add VPC parameters if provided
    if [ -n "$VPC_ID" ]; then
        PARAM_ARGS+=("ParameterKey=VpcId,ParameterValue=${VPC_ID}")
    fi
    if [ -n "$ON_PREMISES_CIDR_BLOCK" ]; then
        PARAM_ARGS+=("ParameterKey=OnPremisesCidrBlock,ParameterValue=${ON_PREMISES_CIDR_BLOCK}")
    fi
    
    debug_log "TemplateBucketName value: '${TEMPLATE_BUCKET_NAME}'"
    
    # Note: ReplicationDestinationBucketArn is no longer needed - ARNs are auto-constructed by master stack
    
    if [ "$ENABLE_FILE_GATEWAY" = "true" ]; then
        # VPC and Subnet are optional - template will create them if not provided
        if [ -n "$FILE_GATEWAY_VPC_ID" ]; then
            PARAM_ARGS+=("ParameterKey=FileGatewayVpcId,ParameterValue=${FILE_GATEWAY_VPC_ID}")
            debug_log "Using provided VPC ID: ${FILE_GATEWAY_VPC_ID}"
        else
            debug_log "VPC ID not provided - template will create a new VPC"
        fi
        if [ -n "$FILE_GATEWAY_SUBNET_ID" ]; then
            PARAM_ARGS+=("ParameterKey=FileGatewaySubnetId,ParameterValue=${FILE_GATEWAY_SUBNET_ID}")
            debug_log "Using provided Subnet ID: ${FILE_GATEWAY_SUBNET_ID}"
        else
            debug_log "Subnet ID not provided - template will create a new subnet"
        fi
        if [ -n "$FILE_GATEWAY_KEY_PAIR" ]; then
            PARAM_ARGS+=("ParameterKey=FileGatewayKeyPairName,ParameterValue=${FILE_GATEWAY_KEY_PAIR}")
        fi
    else
        # File Gateway is disabled - don't pass File Gateway parameters
        # (They have defaults in the template, but we don't need to pass empty values)
        debug_log "File Gateway is disabled - skipping File Gateway parameters"
    fi
    
    echo "Deploying master stack..."
    debug_log "=== Deploying Master Stack ==="
    debug_log "Stack Name: ${MASTER_STACK_NAME}"
    debug_log "Region: ${MAIN_REGION}"
    debug_log "Template File: master-stack.yaml"
    
    echo "Parameters:"
    printf '  %s\n' "${PARAM_ARGS[@]}"
    debug_log "Parameter list:"
    for param in "${PARAM_ARGS[@]}"; do
        debug_log "  - ${param}"
    done
    
    # Check if template file exists
    if [ ! -f "master-stack.yaml" ]; then
        echo -e "${RED}Error: master-stack.yaml not found in current directory${NC}"
        echo "Current directory: $(pwd)"
        echo "Files in directory:"
        ls -la
        debug_log "Template file check failed. Current directory contents:"
        debug_log "$(ls -la)"
        exit 1
    fi
    
    debug_log "Template file exists: master-stack.yaml"
    
    # Final validation - ensure TemplateBucketName is not empty
    if [ -z "$TEMPLATE_BUCKET_NAME" ] || [ "$TEMPLATE_BUCKET_NAME" = "" ]; then
        echo -e "${RED}Error: Template bucket name is empty or invalid${NC}"
        echo "TEMPLATE_BUCKET_NAME='${TEMPLATE_BUCKET_NAME}'"
        exit 1
    fi
    
    # Validate all parameters before deployment
    debug_log "Validating parameters before deployment..."
    for param in "${PARAM_ARGS[@]}"; do
        # Check if parameter value is empty (after ParameterValue=)
        if [[ "$param" =~ ParameterValue=$ ]] || [[ "$param" =~ ParameterValue=[:space:]*$ ]]; then
            echo -e "${RED}Error: Found parameter with empty value: ${param}${NC}"
            exit 1
        fi
        debug_log "Parameter validated: ${param}"
    done
    
    # Build parameter overrides string for command display
    PARAM_STRING=""
    for param in "${PARAM_ARGS[@]}"; do
        PARAM_STRING="${PARAM_STRING} ${param}"
    done
    
    # Build and print the full command
    DEPLOY_CMD="aws cloudformation deploy --template-file master-stack.yaml --stack-name \"${MASTER_STACK_NAME}\" --parameter-overrides${PARAM_STRING} --region \"${MAIN_REGION}\" --capabilities CAPABILITY_NAMED_IAM"
    print_command "${DEPLOY_CMD}"
    
    debug_log "Executing CloudFormation deploy command..."
    debug_log "Number of parameters: ${#PARAM_ARGS[@]}"
    debug_log "Parameter array contents:"
    for i in "${!PARAM_ARGS[@]}"; do
        debug_log "  [$i]: '${PARAM_ARGS[$i]}'"
    done
    
    # Test parameter format by printing each parameter separately
    debug_log "Testing parameter format..."
    for param in "${PARAM_ARGS[@]}"; do
        if [[ "$param" =~ ^ParameterKey=([^,]+),ParameterValue=(.+)$ ]]; then
            KEY="${BASH_REMATCH[1]}"
            VALUE="${BASH_REMATCH[2]}"
            debug_log "  Key: '$KEY', Value: '$VALUE' (length: ${#VALUE})"
            if [ -z "$VALUE" ] || [ "$VALUE" = "" ]; then
                echo -e "${RED}Error: Parameter $KEY has empty value${NC}"
                exit 1
            fi
        fi
    done
    
    # Check if stack exists
    STACK_EXISTS=false
    EXISTING_TEMPLATE_BUCKET=""
    if aws cloudformation describe-stacks --stack-name "$MASTER_STACK_NAME" --region "$MAIN_REGION" &>/dev/null 2>&1; then
        STACK_EXISTS=true
        debug_log "Stack exists - this is an UPDATE operation"
        
        # Get existing TemplateBucketName parameter value
        EXISTING_TEMPLATE_BUCKET=$(aws cloudformation describe-stacks \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" \
            --query 'Stacks[0].Parameters[?ParameterKey==`TemplateBucketName`].ParameterValue' \
            --output text 2>/dev/null || echo "")
        
        debug_log "Existing TemplateBucketName: '${EXISTING_TEMPLATE_BUCKET}'"
        debug_log "New TemplateBucketName: '${TEMPLATE_BUCKET_NAME}'"
        
        # If existing value is empty, warn user
        if [ -z "$EXISTING_TEMPLATE_BUCKET" ] || [ "$EXISTING_TEMPLATE_BUCKET" = "None" ] || [ "$EXISTING_TEMPLATE_BUCKET" = "" ]; then
            echo -e "${YELLOW}Warning: Existing stack has empty TemplateBucketName parameter${NC}"
            echo "This may cause validation errors. All parameters will be explicitly set."
        fi
    else
        debug_log "Stack does not exist - this is a CREATE operation"
    fi
    
    # Build parameter overrides with explicit formatting
    # Use a more explicit approach to ensure parameters are passed correctly
    PARAM_OVERRIDES=()
    for param in "${PARAM_ARGS[@]}"; do
        PARAM_OVERRIDES+=("$param")
    done
    
    debug_log "Final parameter overrides array (${#PARAM_OVERRIDES[@]} items):"
    for i in "${!PARAM_OVERRIDES[@]}"; do
        debug_log "  [$i]: '${PARAM_OVERRIDES[$i]}'"
    done
    
    # Try deploying with explicit parameter format
    # Build parameter list explicitly to ensure proper formatting
    DEPLOY_CMD_PARAMS=()
    for param in "${PARAM_OVERRIDES[@]}"; do
        # Extract key and value
        if [[ "$param" =~ ParameterKey=([^,]+),ParameterValue=(.*) ]]; then
            KEY="${BASH_REMATCH[1]}"
            VALUE="${BASH_REMATCH[2]}"
            # Ensure value is not empty
            if [ -z "$VALUE" ]; then
                echo -e "${RED}Error: Parameter $KEY has empty value in parameter string: $param${NC}"
                exit 1
            fi
            # Rebuild parameter string to ensure proper format
            DEPLOY_CMD_PARAMS+=("ParameterKey=${KEY},ParameterValue=${VALUE}")
            debug_log "Added parameter: ParameterKey=${KEY},ParameterValue=${VALUE}"
        else
            echo -e "${RED}Error: Invalid parameter format: $param${NC}"
            exit 1
        fi
    done
    
    debug_log "Deploying with ${#DEPLOY_CMD_PARAMS[@]} parameters"
    
    # Verify TemplateBucketName is in the parameters
    TEMPLATE_BUCKET_FOUND=false
    for param in "${DEPLOY_CMD_PARAMS[@]}"; do
        if [[ "$param" =~ ParameterKey=TemplateBucketName ]]; then
            TEMPLATE_BUCKET_FOUND=true
            debug_log "Found TemplateBucketName parameter: $param"
            # Extract and verify value
            if [[ "$param" =~ ParameterValue=(.*) ]]; then
                TEMPLATE_BUCKET_VALUE="${BASH_REMATCH[1]}"
                debug_log "TemplateBucketName value extracted: '$TEMPLATE_BUCKET_VALUE'"
                if [ -z "$TEMPLATE_BUCKET_VALUE" ] || [ "$TEMPLATE_BUCKET_VALUE" = "" ]; then
                    echo -e "${RED}Error: TemplateBucketName parameter has empty value!${NC}"
                    echo "Parameter string: $param"
                    exit 1
                fi
            fi
            break
        fi
    done
    
    if [ "$TEMPLATE_BUCKET_FOUND" = "false" ]; then
        echo -e "${RED}Error: TemplateBucketName parameter not found in deployment parameters!${NC}"
        echo "Available parameters:"
        for param in "${DEPLOY_CMD_PARAMS[@]}"; do
            echo "  $param"
        done
        exit 1
    fi
    
    # Build parameter overrides using explicit key=value format
    # This is more reliable than array expansion for AWS CLI
    PARAM_OVERRIDES_STR="BucketName=$BUCKET_NAME EnableReplication=$ENABLE_REPLICATION EnableFileGateway=$ENABLE_FILE_GATEWAY TemplateBucketName=$TEMPLATE_BUCKET_NAME Environment=$ENVIRONMENT"
    
    # Add VPC parameters if provided
    if [ -n "$VPC_ID" ]; then
        PARAM_OVERRIDES_STR="$PARAM_OVERRIDES_STR VpcId=$VPC_ID"
    fi
    if [ -n "$ON_PREMISES_CIDR_BLOCK" ]; then
        PARAM_OVERRIDES_STR="$PARAM_OVERRIDES_STR OnPremisesCidrBlock=$ON_PREMISES_CIDR_BLOCK"
    fi
    
    if [ "$ENABLE_REPLICATION" = "true" ] && [ -n "$REPLICATION_BUCKET_ARN" ]; then
        PARAM_OVERRIDES_STR="$PARAM_OVERRIDES_STR ReplicationDestinationBucketArn=$REPLICATION_BUCKET_ARN"
    fi
    
    if [ "$ENABLE_FILE_GATEWAY" = "true" ]; then
        if [ -n "$FILE_GATEWAY_VPC_ID" ]; then
            PARAM_OVERRIDES_STR="$PARAM_OVERRIDES_STR FileGatewayVpcId=$FILE_GATEWAY_VPC_ID"
        fi
        if [ -n "$FILE_GATEWAY_SUBNET_ID" ]; then
            PARAM_OVERRIDES_STR="$PARAM_OVERRIDES_STR FileGatewaySubnetId=$FILE_GATEWAY_SUBNET_ID"
        fi
        if [ -n "$FILE_GATEWAY_KEY_PAIR" ]; then
            PARAM_OVERRIDES_STR="$PARAM_OVERRIDES_STR FileGatewayKeyPairName=$FILE_GATEWAY_KEY_PAIR"
        fi
    fi
    
    debug_log "Parameter overrides string: $PARAM_OVERRIDES_STR"
    
    # Use explicit parameter format - pass parameters as space-separated key=value pairs
    # This ensures AWS CLI parses them correctly
    aws cloudformation deploy \
        --template-file master-stack.yaml \
        --stack-name "$MASTER_STACK_NAME" \
        --parameter-overrides $PARAM_OVERRIDES_STR \
        --region "$MAIN_REGION" \
        --capabilities CAPABILITY_NAMED_IAM || {
            echo -e "${RED}Error: Failed to deploy master stack${NC}"
            echo "Check AWS CloudFormation console for details"
            debug_log "Deployment failed. Check CloudFormation stack events for details."
            debug_log "View stack events with: aws cloudformation describe-stack-events --stack-name ${MASTER_STACK_NAME} --region ${MAIN_REGION}"
            
            # If stack exists, try to get more details about the error
            if [ "$STACK_EXISTS" = "true" ]; then
                echo ""
                echo "Stack exists - checking for parameter conflicts..."
                echo "Try viewing the stack in AWS Console or check stack events:"
                echo "  aws cloudformation describe-stack-events --stack-name ${MASTER_STACK_NAME} --region ${MAIN_REGION} --max-items 10"
            fi
            exit 1
        }
    
    echo "Waiting for stack to be ready..."
    debug_log "Waiting for stack ${MASTER_STACK_NAME} to be ready..."
    
    # Determine which wait command to use based on whether stack exists
    if [ "$STACK_EXISTS" = "true" ]; then
        WAIT_TYPE="update"
        WAIT_CMD="aws cloudformation wait stack-update-complete --stack-name \"${MASTER_STACK_NAME}\" --region \"${MAIN_REGION}\""
        print_command "${WAIT_CMD}"
        
        # Execute the wait command
        if ! aws cloudformation wait stack-update-complete \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" 2>&1; then
            echo -e "${YELLOW}Warning: Stack wait command completed with an error${NC}"
            echo "Checking stack status..."
            
            # Check actual stack status
            STACK_STATUS=$(aws cloudformation describe-stacks \
                --stack-name "$MASTER_STACK_NAME" \
                --region "$MAIN_REGION" \
                --query 'Stacks[0].StackStatus' \
                --output text 2>/dev/null || echo "UNKNOWN")
            
            if [[ "$STACK_STATUS" == *"FAILED"* ]] || [[ "$STACK_STATUS" == *"ROLLBACK"* ]]; then
                echo -e "${RED}Error: Stack is in failed state: ${STACK_STATUS}${NC}"
                echo "Check CloudFormation console for details:"
                echo "  aws cloudformation describe-stack-events --stack-name ${MASTER_STACK_NAME} --region ${MAIN_REGION} --max-items 20"
                exit 1
            elif [[ "$STACK_STATUS" == "UPDATE_COMPLETE" ]]; then
                echo -e "${GREEN}Stack is in successful state: ${STACK_STATUS}${NC}"
            else
                echo -e "${YELLOW}Stack status: ${STACK_STATUS}${NC}"
                echo "Continuing, but please verify stack status manually"
            fi
        else
            debug_log "Stack update completed successfully"
        fi
    else
        WAIT_TYPE="create"
        WAIT_CMD="aws cloudformation wait stack-create-complete --stack-name \"${MASTER_STACK_NAME}\" --region \"${MAIN_REGION}\""
        print_command "${WAIT_CMD}"
        
        # Execute the wait command
        if ! aws cloudformation wait stack-create-complete \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" 2>&1; then
            echo -e "${YELLOW}Warning: Stack wait command completed with an error${NC}"
            echo "Checking stack status..."
            
            # Check actual stack status
            STACK_STATUS=$(aws cloudformation describe-stacks \
                --stack-name "$MASTER_STACK_NAME" \
                --region "$MAIN_REGION" \
                --query 'Stacks[0].StackStatus' \
                --output text 2>/dev/null || echo "UNKNOWN")
            
            if [[ "$STACK_STATUS" == *"FAILED"* ]] || [[ "$STACK_STATUS" == *"ROLLBACK"* ]]; then
                echo -e "${RED}Error: Stack is in failed state: ${STACK_STATUS}${NC}"
                echo "Check CloudFormation console for details:"
                echo "  aws cloudformation describe-stack-events --stack-name ${MASTER_STACK_NAME} --region ${MAIN_REGION} --max-items 20"
                exit 1
            elif [[ "$STACK_STATUS" == "CREATE_COMPLETE" ]]; then
                echo -e "${GREEN}Stack is in successful state: ${STACK_STATUS}${NC}"
            else
                echo -e "${YELLOW}Stack status: ${STACK_STATUS}${NC}"
                echo "Continuing, but please verify stack status manually"
            fi
        else
            debug_log "Stack create completed successfully"
        fi
    fi
    
    echo ""
    echo -e "${GREEN}✓ Master stack deployed successfully!${NC}"
    echo ""
    
    # Display outputs
    echo "Master Stack Outputs:"
    echo "===================="
    debug_log "Retrieving stack outputs..."
    
    OUTPUT_CMD="aws cloudformation describe-stacks --stack-name \"${MASTER_STACK_NAME}\" --region \"${MAIN_REGION}\" --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' --output table"
    print_command "${OUTPUT_CMD}"
    
    aws cloudformation describe-stacks \
        --stack-name "$MASTER_STACK_NAME" \
        --region "$MAIN_REGION" \
        --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
        --output table 2>/dev/null || {
            echo "No outputs available"
            debug_log "Failed to retrieve outputs or stack has no outputs"
        }
    
    echo ""
    
    # Display nested stack information
    echo "Nested Stack Information:"
    echo "========================="
    debug_log "Retrieving nested stack information..."
    
    NESTED_STACKS_CMD="aws cloudformation describe-stack-resources --stack-name \"${MASTER_STACK_NAME}\" --region \"${MAIN_REGION}\" --query 'StackResources[?ResourceType==\`AWS::CloudFormation::Stack\`].[LogicalResourceId,PhysicalResourceId]' --output text"
    print_command "${NESTED_STACKS_CMD}"
    
    NESTED_STACKS=$(aws cloudformation describe-stack-resources \
        --stack-name "$MASTER_STACK_NAME" \
        --region "$MAIN_REGION" \
        --query 'StackResources[?ResourceType==`AWS::CloudFormation::Stack`].[LogicalResourceId,PhysicalResourceId]' \
        --output text 2>/dev/null || {
            debug_log "No nested stacks found or failed to retrieve"
            echo ""
        })
    
    if [ -n "$NESTED_STACKS" ]; then
        echo "$NESTED_STACKS" | while read -r LOGICAL PHYSICAL; do
            echo "  ${LOGICAL}: ${PHYSICAL}"
        done
    else
        echo "  No nested stacks found"
    fi
    
    echo ""
    echo "Next Steps:"
    echo "==========="
    
    SNS_TOPIC_ARN=$(aws cloudformation describe-stacks \
        --stack-name "$MASTER_STACK_NAME" \
        --region "$MAIN_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`SNSTopicArn`].OutputValue' \
        --output text 2>/dev/null || echo "")
    
    if [ -n "$SNS_TOPIC_ARN" ]; then
        echo "1. Subscribe to SNS topic for alarm notifications:"
        echo "   aws sns subscribe --topic-arn ${SNS_TOPIC_ARN} --protocol email --notification-endpoint your-email@example.com --region ${MAIN_REGION}"
        echo ""
    fi
    
    BUCKET_NAME_OUTPUT=$(aws cloudformation describe-stacks \
        --stack-name "$MASTER_STACK_NAME" \
        --region "$MAIN_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`BucketName`].OutputValue' \
        --output text 2>/dev/null || echo "")
    
    if [ -n "$BUCKET_NAME_OUTPUT" ]; then
        echo "2. Primary S3 bucket: ${BUCKET_NAME_OUTPUT}"
        echo ""
    fi
    
    DASHBOARD_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$MASTER_STACK_NAME" \
        --region "$MAIN_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`DashboardName`].OutputValue' \
        --output text 2>/dev/null || echo "")
    
    if [ -n "$DASHBOARD_NAME" ]; then
        echo "3. CloudWatch Dashboard: ${DASHBOARD_NAME}"
        echo ""
    fi
    
    echo "Stack Architecture:"
    echo "==================="
    echo "  Master Stack: ${MASTER_STACK_NAME}"
    for i in $(seq 1 ${BUCKET_COUNT}); do
        echo "    └── Nested Stack: InfrastructureStack$((i-1)) (Bucket ${i})"
        echo "        ├── S3 Bucket: ${BUCKET_NAME_PREFIX}-${i}-{accountId}"
        echo "        ├── IAM Roles (File Gateway, Replication)"
        echo "        ├── CloudWatch Monitoring"
        echo "        └── SNS Topic"
    done
    if [ "$ENABLE_REPLICATION" = "true" ]; then
        echo "  Separate Stacks (${REPLICATION_REGION} - Melbourne/Secondary):"
        for i in $(seq 1 ${BUCKET_COUNT}); do
            echo "    └── ${REPLICATION_STACK_NAME}-${i}: Replication Destination Bucket ${i}"
            echo "        └── ${BUCKET_NAME_PREFIX}-${i}-replica-{accountId}"
        done
    fi
    echo ""
}

# Function: Destroy all stacks
destroy_all() {
    echo -e "${RED}=== DESTROYING ALL STACKS ===${NC}"
    
    # Try to detect bucket count from master stack if it exists
    if aws cloudformation describe-stacks --stack-name "$MASTER_STACK_NAME" --region "$MAIN_REGION" &>/dev/null 2>&1; then
        DETECTED_BUCKET_COUNT=$(aws cloudformation describe-stacks \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" \
            --query 'Stacks[0].Parameters[?ParameterKey==`BucketCount`].ParameterValue' \
            --output text 2>/dev/null || echo "")
        
        if [ -n "$DETECTED_BUCKET_COUNT" ] && [ "$DETECTED_BUCKET_COUNT" != "None" ] && [[ "$DETECTED_BUCKET_COUNT" =~ ^[0-9]+$ ]]; then
            BUCKET_COUNT="$DETECTED_BUCKET_COUNT"
            echo "Detected bucket count from master stack: ${BUCKET_COUNT}"
        fi
        
        # Also detect replication setting
        DETECTED_REPLICATION=$(aws cloudformation describe-stacks \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" \
            --query 'Stacks[0].Parameters[?ParameterKey==`EnableReplication`].ParameterValue' \
            --output text 2>/dev/null || echo "")
        
        if [ -n "$DETECTED_REPLICATION" ] && [ "$DETECTED_REPLICATION" != "None" ]; then
            ENABLE_REPLICATION="$DETECTED_REPLICATION"
        fi
    fi
    
    echo -e "${YELLOW}WARNING: This will delete ALL resources including:${NC}"
    echo "  - Master stack: ${MASTER_STACK_NAME}"
    echo "  - All nested stacks (S3 buckets, IAM roles, CloudWatch resources)"
    if [ "$ENABLE_REPLICATION" = "true" ]; then
        echo "  - All replication destination bucket stacks (${BUCKET_COUNT} stacks)"
    fi
    echo ""
    echo -e "${RED}This action CANNOT be undone!${NC}"
    echo ""
    
    # Get account ID for confirmation
    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
    if [ -n "$ACCOUNT_ID" ]; then
        echo "AWS Account ID: ${ACCOUNT_ID}"
    fi
    echo ""
    
    read -p "Are you sure you want to continue? Type 'yes' to confirm: " CONFIRM
    if [ "$CONFIRM" != "yes" ]; then
        echo -e "${YELLOW}Destruction cancelled.${NC}"
        exit 0
    fi
    
    echo ""
    echo "Starting destruction..."
    echo ""
    
    # Step 1: Delete master stack (this will delete nested stacks)
    echo -e "${YELLOW}Step 1: Deleting master stack...${NC}"
    if aws cloudformation describe-stacks --stack-name "$MASTER_STACK_NAME" --region "$MAIN_REGION" &>/dev/null 2>&1; then
        echo "Deleting master stack: ${MASTER_STACK_NAME}"
        aws cloudformation delete-stack \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" || {
            echo -e "${RED}Error: Failed to initiate master stack deletion${NC}"
            exit 1
        }
        
        echo "Waiting for master stack deletion to complete..."
        if aws cloudformation wait stack-delete-complete \
            --stack-name "$MASTER_STACK_NAME" \
            --region "$MAIN_REGION" 2>&1; then
            echo -e "${GREEN}✓ Master stack deleted successfully${NC}"
        else
            STACK_STATUS=$(aws cloudformation describe-stacks \
                --stack-name "$MASTER_STACK_NAME" \
                --region "$MAIN_REGION" \
                --query 'Stacks[0].StackStatus' \
                --output text 2>/dev/null || echo "DELETED")
            
            if [ "$STACK_STATUS" = "DELETED" ] || [ "$STACK_STATUS" = "DELETE_COMPLETE" ]; then
                echo -e "${GREEN}✓ Master stack deleted successfully${NC}"
            else
                echo -e "${YELLOW}Warning: Master stack deletion may still be in progress (Status: ${STACK_STATUS})${NC}"
                echo "You may need to check the CloudFormation console and delete manually if needed"
            fi
        fi
    else
        echo -e "${YELLOW}Master stack does not exist, skipping...${NC}"
    fi
    
    echo ""
    
    # Step 2: Delete replication destination bucket stacks
    if [ "$ENABLE_REPLICATION" = "true" ]; then
        echo -e "${YELLOW}Step 2: Deleting replication destination bucket stacks...${NC}"
        DELETED_COUNT=0
        FAILED_COUNT=0
        
        for i in $(seq 1 ${BUCKET_COUNT}); do
            CURRENT_STACK_NAME="${REPLICATION_STACK_NAME}-${i}"
            
            if aws cloudformation describe-stacks --stack-name "$CURRENT_STACK_NAME" --region "$REPLICATION_REGION" &>/dev/null 2>&1; then
                echo "Deleting replication stack ${i}/${BUCKET_COUNT}: ${CURRENT_STACK_NAME}"
                if aws cloudformation delete-stack \
                    --stack-name "$CURRENT_STACK_NAME" \
                    --region "$REPLICATION_REGION" 2>&1; then
                    DELETED_COUNT=$((DELETED_COUNT + 1))
                else
                    echo -e "${RED}Error: Failed to initiate deletion of ${CURRENT_STACK_NAME}${NC}"
                    FAILED_COUNT=$((FAILED_COUNT + 1))
                fi
            else
                echo "Replication stack ${i} does not exist, skipping..."
            fi
        done
        
        if [ $DELETED_COUNT -gt 0 ]; then
            echo "Waiting for replication stacks to be deleted..."
            for i in $(seq 1 ${BUCKET_COUNT}); do
                CURRENT_STACK_NAME="${REPLICATION_STACK_NAME}-${i}"
                
                if aws cloudformation describe-stacks --stack-name "$CURRENT_STACK_NAME" --region "$REPLICATION_REGION" &>/dev/null 2>&1; then
                    echo "Waiting for ${CURRENT_STACK_NAME}..."
                    aws cloudformation wait stack-delete-complete \
                        --stack-name "$CURRENT_STACK_NAME" \
                        --region "$REPLICATION_REGION" 2>&1 || true
                fi
            done
            echo -e "${GREEN}✓ Replication stacks deletion initiated${NC}"
        fi
        
        if [ $FAILED_COUNT -gt 0 ]; then
            echo -e "${YELLOW}Warning: ${FAILED_COUNT} replication stack(s) failed to delete${NC}"
        fi
    else
        echo -e "${YELLOW}Replication is disabled, skipping replication stacks...${NC}"
    fi
    
    echo ""
    echo -e "${GREEN}=== DESTRUCTION COMPLETE ===${NC}"
    echo ""
    echo "Note: Some resources may take a few minutes to fully delete."
    echo "Check the CloudFormation console to verify all stacks are deleted:"
    echo "  Primary region:   https://console.aws.amazon.com/cloudformation/home?region=${MAIN_REGION}"
    if [ "$ENABLE_REPLICATION" = "true" ]; then
        echo "  Replication region: https://console.aws.amazon.com/cloudformation/home?region=${REPLICATION_REGION}"
    fi
    echo ""
}

# Main execution flow
main() {
    # If destroy flag is set, destroy everything and exit
    if [ "$DESTROY" = "true" ]; then
        destroy_all
        exit 0
    fi
    
    if [ "$SKIP_UPLOAD" = false ]; then
        upload_templates
    else
        if [ -z "$TEMPLATE_BUCKET_NAME" ]; then
            echo -e "${YELLOW}Template bucket name required for deployment.${NC}"
            read -p "Enter template bucket name: " TEMPLATE_BUCKET_NAME
            if [ -z "$TEMPLATE_BUCKET_NAME" ]; then
                echo -e "${RED}Error: Template bucket name is required${NC}"
                exit 1
            fi
        fi
    fi
    
    if [ "$SKIP_DEPLOY" = false ]; then
        deploy_master_stack
        echo -e "${GREEN}✓ Deployment completed successfully!${NC}"
    else
        echo -e "${GREEN}✓ Template upload completed!${NC}"
    fi
    echo ""
}

# Execute main function
main

