# Genomics S3 Infrastructure - CloudFormation Templates (Nested Stacks)

This repository contains AWS CloudFormation templates for setting up S3 infrastructure with:
- **Primary region**: Sydney (ap-southeast-2)
- **Secondary region**: Melbourne (ap-southeast-4)

The infrastructure supports cross-region replication between Sydney (ap-southeast-2) and Melbourne (ap-southeast-4).

The infrastructure uses **nested stacks** with a master stack orchestrating the deployment.

## Architecture Overview

### Stack Architecture

```
Master Stack (genomics-s3-master)
├── Nested Stack: InfrastructureStack0 (Bucket 1)
│   ├── S3 Bucket: {prefix}-1 (with versioning, lifecycle policies, S3 notifications)
│   ├── IAM Roles (File Gateway, Replication)
│   ├── CloudWatch Monitoring (Alarms, Dashboard)
│   └── SNS Topic (with policy for S3 notifications)
├── Nested Stack: InfrastructureStack1 (Bucket 2) [if BucketCount >= 2]
│   └── S3 Bucket: {prefix}-2 (same configuration as Bucket 1)
├── ... (up to 10 nested stacks, one per bucket)
└── File Gateway Stack (optional, uses first bucket)

Separate Stacks (if replication enabled, in target region)
├── ReplicationDestinationBucket-1: {prefix}-1-replica-{accountId}
├── ReplicationDestinationBucket-2: {prefix}-2-replica-{accountId} [if BucketCount >= 2]
└── ... (one replication bucket per source bucket)
```

### Features

- **Multiple S3 Buckets Support** (1-10 buckets):
  - Create multiple S3 buckets with a single deployment
  - Buckets are named using a prefix pattern: `{prefix}-1`, `{prefix}-2`, etc.
  - Each bucket has independent configuration and monitoring
  - All buckets share the same lifecycle policies and IAM roles
  - Default: Creates 1 bucket (backward compatible)

- **S3 Bucket Configuration** (applies to all buckets):
  - Versioning enabled (required for cross-region replication)
  - Lifecycle policies configured for automatic storage class transitions
  - S3 event notifications to SNS topic (one topic per bucket)
  - Cross-region replication (optional, to Melbourne - ap-southeast-4)
    - Each bucket gets its own replication destination bucket: `{prefix}-{N}-replica-{accountId}`
  - Server-side encryption (AES256)
  - Public access blocked

- **Lifecycle Policies**:
  - Objects start in Standard storage class
  - Transition to Standard-IA after 30 days (for infrequent access)
  - Transition to Glacier Instant Retrieval after 90 days (for long-term archive)
  - Non-current versions expire after 365 days

- **IAM Roles** (one set per bucket):
  - S3 File Gateway role with appropriate permissions (per bucket)
  - S3 Replication role (if replication is enabled, per bucket)
  - File Gateway EC2 instance role (if File Gateway enabled, uses first bucket only)

- **File Gateway Support** (Optional):
  - Network infrastructure (VPC, subnets, security groups)
  - IAM roles and instance profiles for File Gateway
  - Integration with S3 bucket for NFS/SMB file access
  - Security group for S3 VPC Interface Endpoint (for on-premises Storage Gateway)

- **Environment Tagging**:
  - Environment parameter (np/prod) appended to all resource names
  - Enables separation of non-production and production resources
  - Default: np (non-production)

- **CloudWatch Monitoring** (per bucket):
  - Dashboard with key metrics (one dashboard per bucket)
  - Alarms for bucket size, object count, and errors (per bucket)
  - SNS topic for alarm notifications (one topic per bucket)

## Files

1. **master-stack.yaml** - Master CloudFormation template that orchestrates nested stacks
2. **genomics-s3-infrastructure.yaml** - Nested stack template for main S3 infrastructure (S3 bucket, IAM roles, CloudWatch)
3. **replication-destination-bucket.yaml** - Template for creating the replication destination bucket in a different region
4. **file-gateway-stack.yaml** - Template for File Gateway infrastructure (network, security groups, IAM roles)
5. **deploy.sh** - Comprehensive deployment script with options for uploading templates and deploying infrastructure
6. **FILE_GATEWAY_SETUP.md** - Complete guide for setting up and using S3 File Gateway

## Prerequisites

### 1. AWS CLI Installation and Configuration

**Install AWS CLI:**
```bash
# macOS
brew install awscli

# Linux
pip install awscli

# Or download from https://aws.amazon.com/cli/
```

**Configure AWS Credentials:**
```bash
# Configure AWS credentials
aws configure

# Or set environment variables
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_DEFAULT_REGION=ap-southeast-2

# Verify configuration
aws sts get-caller-identity
```

### 2. Required AWS Permissions

Your AWS credentials must have permissions to create:
- **S3**: Create buckets, set bucket policies, enable versioning, configure replication
- **IAM**: Create roles, policies, and instance profiles
- **CloudWatch**: Create alarms, dashboards, and log groups
- **SNS**: Create topics and subscriptions
- **CloudFormation**: Create, update, and delete stacks
- **EC2**: Create security groups, launch instances (if File Gateway enabled)
- **VPC**: Read VPC and subnet information (if File Gateway enabled)

**Minimum IAM Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:*",
        "iam:*",
        "cloudformation:*",
        "cloudwatch:*",
        "sns:*",
        "ec2:Describe*",
        "ec2:CreateSecurityGroup",
        "ec2:AuthorizeSecurityGroupIngress",
        "sts:GetCallerIdentity"
      ],
      "Resource": "*"
    }
  ]
}
```

### 3. Region Configuration

- **Primary Region**: `ap-southeast-2` (Sydney) - Where the master stack and main S3 bucket will be deployed
- **Secondary Region**: `ap-southeast-4` (Melbourne) - Where the replication destination bucket will be deployed (if replication enabled)

**Verify Regions Are Available:**
```bash
# Check if regions are available in your account
aws ec2 describe-regions --region-names ap-southeast-2 ap-southeast-4
```

### 4. Template Bucket

An S3 bucket is required for storing nested stack templates. The deployment script can create this bucket automatically, or you can create it manually:

```bash
# Create template bucket manually (optional)
aws s3 mb s3://your-templates-bucket-name --region ap-southeast-2

# Enable versioning (recommended)
aws s3api put-bucket-versioning \
  --bucket your-templates-bucket-name \
  --versioning-configuration Status=Enabled \
  --region ap-southeast-2
```

### 5. File Gateway Prerequisites (If Enabling File Gateway)

- **Existing VPC**: You must have an existing VPC in the primary region (ap-southeast-2)
- **Existing Subnet**: A subnet within the VPC (preferably private subnet for security)
- **EC2 Key Pair**: An EC2 key pair for SSH access to the File Gateway instance
- **Network Access**: Ensure your on-premises network or applications can reach the File Gateway instance

### 6. On-Premises Storage Gateway Prerequisites (Optional)

If you're using on-premises Storage Gateway and need an S3 VPC Interface Endpoint:

- **VPC ID**: VPC where the S3 VPC Interface Endpoint will be created
- **On-Premises CIDR Block**: CIDR block of your on-premises network (default: 0.0.0.0/0 allows all traffic)
  - Example: `10.0.0.0/16` for your corporate network
  - The security group will allow HTTPS (443) traffic from this CIDR block

**Get VPC and Subnet IDs:**
```bash
# List VPCs
aws ec2 describe-vpcs --region ap-southeast-2 --query 'Vpcs[*].[VpcId,CidrBlock,Tags[?Key==`Name`].Value|[0]]' --output table

# List Subnets
aws ec2 describe-subnets --region ap-southeast-2 --query 'Subnets[*].[SubnetId,VpcId,CidrBlock,AvailabilityZone,Tags[?Key==`Name`].Value|[0]]' --output table

# List Key Pairs
aws ec2 describe-key-pairs --region ap-southeast-2 --query 'KeyPairs[*].[KeyName,KeyPairId]' --output table
```

### 7. Verify Prerequisites

Run this check before deployment:
```bash
# Check AWS credentials
aws sts get-caller-identity

# Check AWS CLI version (should be 2.x or later)
aws --version

# Verify you have necessary permissions
aws s3 ls
aws cloudformation list-stacks --region ap-southeast-2
```

## Quick Start - Automated Deployment

### Option 1: Using the Comprehensive Deployment Script (Recommended)

The `deploy.sh` script is the easiest and most comprehensive way to deploy the infrastructure. It handles template upload, replication bucket deployment, and master stack deployment automatically.

#### Making the Script Executable

```bash
# Make the script executable
chmod +x deploy.sh

# Verify it works
./deploy.sh --help
```

#### Full Deployment (Upload + Deploy)

This is the most common deployment method. It uploads templates to S3 and deploys the entire infrastructure:

```bash
# Full deployment with template bucket (will create bucket if needed)
./deploy.sh --template-bucket your-templates-bucket-name

# Or using short options
./deploy.sh -b your-templates-bucket-name

# Example with all defaults
./deploy.sh -b genomics-templates
```

**What happens:**
1. Creates template bucket if it doesn't exist
2. Uploads all nested stack templates to S3
3. Deploys replication destination bucket in Melbourne (ap-southeast-4) if replication enabled
4. Deploys master stack in Sydney (ap-southeast-2)
5. Waits for stack creation to complete
6. Displays stack outputs and next steps

#### Upload Templates Only

Use this when you want to upload templates separately or update templates without deploying:

```bash
# Upload templates to S3 only (skip deployment)
./deploy.sh --upload-only --template-bucket your-templates-bucket-name

# Or using short options
./deploy.sh -u -b your-templates-bucket-name

# Example
./deploy.sh -u -b genomics-templates
```

**Use cases:**
- Pre-uploading templates before deployment
- Updating templates without redeploying stacks
- Separating template management from deployment

#### Deploy Only (Templates Already Uploaded)

Use this when templates are already uploaded and you only want to deploy/update stacks:

```bash
# Deploy only (skip template upload)
./deploy.sh --deploy-only --template-bucket your-templates-bucket-name

# Or using short options
./deploy.sh -d -b your-templates-bucket-name

# Example
./deploy.sh -d -b genomics-templates
```

**Use cases:**
- Updating stack parameters without changing templates
- Redeploying after template upload
- Quick deployment when templates are already in S3

#### Advanced Options

**Custom Bucket and Stack Names:**
```bash
# Custom bucket and stack names
./deploy.sh \
  --template-bucket my-templates \
  --bucket-name my-genomics-bucket \
  --stack-name my-custom-stack

# Or using short options
./deploy.sh -b my-templates -n my-genomics-bucket -s my-custom-stack
```

**Deploy Without Replication:**
```bash
# Deploy without cross-region replication
./deploy.sh \
  --template-bucket my-templates \
  --disable-replication

# Example
./deploy.sh -b genomics-templates --disable-replication
```

**Deploy With File Gateway:**
```bash
# Deploy with File Gateway enabled (requires VPC and subnet)
./deploy.sh \
  --template-bucket genomics-templates \
  --enable-file-gateway \
  --file-gateway-vpc vpc-12345678 \
  --file-gateway-subnet subnet-12345678 \
  --file-gateway-key-pair my-key-pair

# Example
./deploy.sh \
  -b genomics-templates \
  --enable-file-gateway \
  --file-gateway-vpc vpc-0a1b2c3d4e5f6g7h8 \
  --file-gateway-subnet subnet-0a1b2c3d4e5f6g7h8 \
  --file-gateway-key-pair genomics-keypair
```

**Using Environment Variables:**
```bash
# Set environment variables
export TEMPLATE_BUCKET_NAME=genomics-templates
export BUCKET_NAME=my-genomics-bucket
export ENABLE_REPLICATION=true
export ENABLE_FILE_GATEWAY=false
export DEBUG=true  # Enable debug logging

# Run deployment (script will use environment variables)
./deploy.sh

# Or override with command-line options
./deploy.sh --bucket-name different-bucket
```

**Custom Regions:**
```bash
# Override default regions (not recommended unless necessary)
./deploy.sh \
  --template-bucket genomics-templates \
  --region-primary ap-southeast-2 \
    --region-replication ap-southeast-4
```

#### Complete Deployment Examples

**Example 1: Single Bucket Deployment (Default)**
```bash
./deploy.sh \
  --template-bucket genomics-cloudformation-templates \
  --bucket-name genomics-data-bucket \
  --stack-name genomics-s3-infrastructure
```
Creates: `genomics-data-bucket-1-{accountId}`

**Example 2: Multiple Buckets Deployment**
```bash
./deploy.sh \
  --template-bucket genomics-cloudformation-templates \
  --bucket-name genomics-data-bucket \
  --bucket-count 3 \
  --stack-name genomics-s3-infrastructure
```
Creates:
- `genomics-data-bucket-1-{accountId}`
- `genomics-data-bucket-2-{accountId}`
- `genomics-data-bucket-3-{accountId}`

With replication enabled, also creates:
- `genomics-data-bucket-1-replica-{accountId}`
- `genomics-data-bucket-2-replica-{accountId}`
- `genomics-data-bucket-3-replica-{accountId}`

**Example 3: Deployment Without Replication**
```bash
./deploy.sh \
  --template-bucket genomics-cloudformation-templates \
  --bucket-name genomics-data \
  --bucket-count 2 \
  --stack-name genomics-s3-infrastructure \
  --disable-replication
```
Creates 2 buckets without replication destinations.

**Example 4: Deployment With File Gateway**
```bash
./deploy.sh \
  --template-bucket genomics-cloudformation-templates \
  --bucket-name genomics-data \
  --stack-name genomics-s3-infrastructure \
  --enable-file-gateway \
  --file-gateway-vpc vpc-0a1b2c3d4e5f6g7h8 \
  --file-gateway-subnet subnet-0a1b2c3d4e5f6g7h8 \
  --file-gateway-key-pair genomics-keypair
```

**Example 4: Using Environment Variables**
```bash
# Set all variables
export TEMPLATE_BUCKET_NAME=genomics-cloudformation-templates
export BUCKET_NAME=genomics-data
export ENABLE_REPLICATION=true
export ENABLE_FILE_GATEWAY=true
export FILE_GATEWAY_VPC_ID=vpc-0a1b2c3d4e5f6g7h8
export FILE_GATEWAY_SUBNET_ID=subnet-0a1b2c3d4e5f6g7h8
export FILE_GATEWAY_KEY_PAIR=genomics-keypair
export DEBUG=true  # Optional: Enable debug logging

# Run deployment
./deploy.sh
```

**Example 5: Production Environment Deployment**
```bash
# Deploy to production environment
./deploy.sh \
  --template-bucket genomics-templates \
  --bucket-name genomics-data \
  --environment prod

# With File Gateway and production environment
./deploy.sh \
  -b genomics-templates \
  -e prod \
  --enable-file-gateway \
  --file-gateway-vpc vpc-0a1b2c3d4e5f6g7h8 \
  --file-gateway-subnet subnet-0a1b2c3d4e5f6g7h8
```

**Example 6: On-Premises Storage Gateway with S3 VPC Endpoint**
```bash
# Deploy with security group for S3 VPC Interface Endpoint
# Note: Currently, VpcId and OnPremisesCidrBlock parameters must be passed via CloudFormation directly
# or added to deploy.sh. For now, use CloudFormation deploy command:

aws cloudformation deploy \
  --template-file master-stack.yaml \
  --stack-name genomics-s3-master \
  --parameter-overrides \
    BucketCount=1 \
    BucketNamePrefix=genomics-data-bucket \
    TemplateBucketName=genomics-templates \
    Environment=np \
    VpcId=vpc-0a1b2c3d4e5f6g7h8 \
    OnPremisesCidrBlock=10.0.0.0/16 \
  --region ap-southeast-2 \
  --capabilities CAPABILITY_NAMED_IAM

# The security group will be created and can be attached to your S3 VPC Interface Endpoint
# Get the security group ID from stack outputs:
aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`S3VpcEndpointSecurityGroupId`].OutputValue' \
  --output text
```

**Example 7: Debug Mode (Troubleshooting)**
```bash
# Run with debug logging enabled
./deploy.sh --debug --template-bucket genomics-templates

# Or combine with other options
./deploy.sh --debug \
  --template-bucket genomics-templates \
  --bucket-name genomics-data \
  --environment prod \
  --enable-file-gateway \
  --file-gateway-vpc vpc-0a1b2c3d4e5f6g7h8 \
  --file-gateway-subnet subnet-0a1b2c3d4e5f6g7h8
```

#### View All Options

```bash
# Show help/usage
./deploy.sh --help

# Or
./deploy.sh -h
```

#### Script Options Reference

| Option | Short | Description | Required |
|--------|-------|-------------|----------|
| `--template-bucket` | `-b` | S3 bucket for storing CloudFormation templates | Yes |
| `--bucket-name` | `-n` | Prefix for S3 bucket names (buckets will be named: {prefix}-1, {prefix}-2, etc.) | No (default: `genomics-data-bucket`) |
| `--bucket-count` | | Number of S3 buckets to create (1-10) | No (default: `1`) |
| `--stack-name` | `-s` | Name for the master CloudFormation stack | No (default: `genomics-s3-master`) |
| `--upload-only` | `-u` | Upload templates only, skip deployment | No |
| `--deploy-only` | `-d` | Deploy only, skip template upload | No |
| `--full` | `-f` | Full deployment (upload + deploy) | No (default) |
| `--enable-replication` | | Enable cross-region replication | No (default: enabled) |
| `--disable-replication` | | Disable cross-region replication | No |
| `--enable-file-gateway` | | Enable File Gateway infrastructure | No |
| `--file-gateway-vpc` | | VPC ID for File Gateway | Required if File Gateway enabled |
| `--file-gateway-subnet` | | Subnet ID for File Gateway | Required if File Gateway enabled |
| `--file-gateway-key-pair` | | EC2 Key Pair for File Gateway instance | Recommended if File Gateway enabled |
| `--environment` | `-e` | Environment identifier (np or prod) | No (default: `np`) |
| `--vpc-id` | | VPC ID for S3 VPC Interface Endpoint (for on-premises Storage Gateway) | Optional |
| `--on-premises-cidr` | | CIDR block for on-premises Storage Gateway network | Optional (default: `0.0.0.0/0`) |
| `--region-primary` | `-p` | Primary AWS region | No (default: `ap-southeast-2`) |
| `--region-replication` | `-r` | Replication/secondary AWS region | No (default: `ap-southeast-4`) |
| `--debug` | | Enable debug logging (shows commands and detailed logs) | No |
| `--help` | `-h` | Show help message | No |

**Script Features:**
- ✅ Automatically uploads templates to S3 (creates bucket if needed)
- ✅ Deploys replication destination bucket (if replication enabled)
- ✅ Deploys master stack with nested stacks
- ✅ Displays outputs and next steps
- ✅ Supports environment variables for configuration
- ✅ Validates AWS credentials and configuration
- ✅ Color-coded output for better readability
- ✅ Error handling with helpful messages
- ✅ Waits for stack operations to complete
- ✅ **Debug logging mode** - Shows full commands and detailed execution logs

#### Debug Mode

Enable debug logging to see detailed information about what the script is doing, including:
- Full configuration at startup
- Exact AWS CLI commands being executed
- Detailed logs throughout the deployment process
- Helpful debugging commands when errors occur

**Enable debug mode:**

```bash
# Using command-line flag
./deploy.sh --debug --template-bucket my-templates

# Using environment variable
DEBUG=true ./deploy.sh --template-bucket my-templates

# Or export it
export DEBUG=true
./deploy.sh --template-bucket my-templates
```

**What debug mode shows:**

1. **Configuration Output** - All variables and settings:
   ```
   [DEBUG] === Configuration ===
   [DEBUG] MASTER_STACK_NAME: genomics-s3-master
   [DEBUG] MAIN_REGION: ap-southeast-2
   [DEBUG] BUCKET_NAME: genomics-data-bucket
   [DEBUG] ENABLE_REPLICATION: true
   [DEBUG] ...
   ```

2. **Command Output** - Full AWS CLI commands before execution:
   ```
   [COMMAND] aws cloudformation deploy --template-file master-stack.yaml --stack-name "genomics-s3-master" --parameter-overrides ParameterKey=BucketName,ParameterValue=genomics-data-bucket --region "ap-southeast-2" --capabilities CAPABILITY_NAMED_IAM
   ```

3. **Detailed Logs** - Step-by-step execution details:
   ```
   [DEBUG] Uploading file: genomics-s3-infrastructure.yaml
   [DEBUG] Source: genomics-s3-infrastructure.yaml
   [DEBUG] Destination: s3://my-templates/genomics-s3-infrastructure.yaml
   [DEBUG] Region: ap-southeast-2
   ```

4. **Error Debugging** - Helpful commands when errors occur:
   ```
   [DEBUG] Deployment failed. Check CloudFormation stack events for details.
   [DEBUG] View stack events with: aws cloudformation describe-stack-events --stack-name genomics-s3-master --region ap-southeast-2
   ```

**Use debug mode when:**
- Troubleshooting deployment issues
- Understanding what commands are being executed
- Verifying configuration values
- Learning how the script works
- Debugging template upload failures
- Investigating CloudFormation deployment errors

**Note:** Debug output is sent to stderr, so it won't interfere with normal output redirection. You can still pipe normal output if needed.

### Option 2: Manual Deployment

If you prefer to deploy manually or need more control over the deployment process, follow these steps:

#### Step 0: Upload Templates to S3

Nested stacks require templates to be stored in S3. Upload them first:

**Using the deployment script (recommended):**
```bash
./deploy.sh --upload-only --template-bucket your-templates-bucket-name
```

**Or manually using AWS CLI:**

```bash
# Set template bucket name
TEMPLATE_BUCKET_NAME="genomics-cloudformation-templates"

# Create template bucket (if it doesn't exist)
aws s3 mb s3://${TEMPLATE_BUCKET_NAME} --region ap-southeast-2

# Enable versioning (recommended)
aws s3api put-bucket-versioning \
  --bucket ${TEMPLATE_BUCKET_NAME} \
  --versioning-configuration Status=Enabled \
  --region ap-southeast-2

# Upload all nested stack templates
aws s3 cp genomics-s3-infrastructure.yaml \
    s3://${TEMPLATE_BUCKET_NAME}/genomics-s3-infrastructure.yaml \
    --region ap-southeast-2 \
    --content-type "text/yaml"

aws s3 cp file-gateway-stack.yaml \
    s3://${TEMPLATE_BUCKET_NAME}/file-gateway-stack.yaml \
    --region ap-southeast-2 \
    --content-type "text/yaml"

aws s3 cp replication-destination-bucket.yaml \
    s3://${TEMPLATE_BUCKET_NAME}/replication-destination-bucket.yaml \
    --region ap-southeast-2 \
    --content-type "text/yaml"

# Verify uploads
aws s3 ls s3://${TEMPLATE_BUCKET_NAME}/ --region ap-southeast-2
```

**Note:** The deployment script automatically finds and uploads all relevant YAML files (excluding `master-stack.yaml` and configuration files).

#### Step 1: Deploy Replication Destination Bucket (if replication is enabled)

If you want to enable cross-region replication, first deploy the replication destination bucket in your target region:

```bash
# Set variables
BUCKET_NAME_PREFIX="genomics-data-bucket"
BUCKET_COUNT=3  # Number of buckets to create
REPLICATION_REGION="ap-southeast-4"  # Melbourne
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Deploy replication destination buckets for each source bucket
for i in $(seq 1 ${BUCKET_COUNT}); do
  REPLICATION_STACK_NAME="genomics-s3-replication-destination-${i}"
  SOURCE_BUCKET_NAME="${BUCKET_NAME_PREFIX}-${i}"
  
  echo "Deploying replication bucket ${i}/${BUCKET_COUNT}..."
  aws cloudformation deploy \
    --template-file replication-destination-bucket.yaml \
    --stack-name ${REPLICATION_STACK_NAME} \
    --parameter-overrides \
      SourceBucketName=${SOURCE_BUCKET_NAME} \
      SourceAccountId=${ACCOUNT_ID} \
    --region ${REPLICATION_REGION} \
    --capabilities CAPABILITY_NAMED_IAM
  
  echo "✓ Replication bucket ${i} deployed"
done

# Wait for all replication stacks to complete
for i in $(seq 1 ${BUCKET_COUNT}); do
  REPLICATION_STACK_NAME="genomics-s3-replication-destination-${i}"
  aws cloudformation wait stack-create-complete \
    --stack-name ${REPLICATION_STACK_NAME} \
    --region ${REPLICATION_REGION}
  echo "✓ Replication stack ${i} completed"
done

# Verify the buckets were created
aws s3 ls --region ${REPLICATION_REGION} | grep ${BUCKET_NAME_PREFIX}
```

**Note:** The replication destination bucket ARNs are automatically constructed by the master stack using the pattern: `arn:aws:s3:::{prefix}-{N}-replica-{accountId}`. You don't need to manually pass them.

#### Step 2: Deploy Master Stack

Deploy the master stack which will orchestrate the nested stacks:

**Basic Deployment (No Replication):**
```bash
# Set variables
TEMPLATE_BUCKET_NAME="genomics-cloudformation-templates"
BUCKET_NAME="genomics-data-bucket"
STACK_NAME="genomics-s3-master"
REGION="ap-southeast-2"
ENVIRONMENT="np"  # or "prod"

# Deploy master stack to Sydney (Primary region: ap-southeast-2)
aws cloudformation deploy \
  --template-file master-stack.yaml \
  --stack-name ${STACK_NAME} \
  --parameter-overrides \
    BucketCount=1 \
    BucketNamePrefix=${BUCKET_NAME} \
    EnableReplication=false \
    TemplateBucketName=${TEMPLATE_BUCKET_NAME} \
    Environment=${ENVIRONMENT} \
  --region ${REGION} \
  --capabilities CAPABILITY_NAMED_IAM

# Wait for stack creation
aws cloudformation wait stack-create-complete \
  --stack-name ${STACK_NAME} \
  --region ${REGION}
```

**With Replication:**
```bash
# Set variables (use the REPLICATION_BUCKET_ARN from Step 1)
TEMPLATE_BUCKET_NAME="genomics-cloudformation-templates"
BUCKET_NAME="genomics-data-bucket"
STACK_NAME="genomics-s3-master"
REGION="ap-southeast-2"
REPLICATION_BUCKET_ARN="arn:aws:s3:::genomics-data-bucket-replica-ACCOUNT_ID"  # From Step 1
ENVIRONMENT="np"  # or "prod"

# Deploy master stack with replication
aws cloudformation deploy \
  --template-file master-stack.yaml \
  --stack-name ${STACK_NAME} \
  --parameter-overrides \
    BucketCount=1 \
    BucketNamePrefix=${BUCKET_NAME} \
    EnableReplication=true \
    TemplateBucketName=${TEMPLATE_BUCKET_NAME} \
    Environment=${ENVIRONMENT} \
  --region ${REGION} \
  --capabilities CAPABILITY_NAMED_IAM

# Wait for stack creation
aws cloudformation wait stack-create-complete \
  --stack-name ${STACK_NAME} \
  --region ${REGION}
```

**With File Gateway:**
```bash
# Set variables
TEMPLATE_BUCKET_NAME="genomics-cloudformation-templates"
BUCKET_NAME="genomics-data-bucket"
STACK_NAME="genomics-s3-master"
REGION="ap-southeast-2"
VPC_ID="vpc-0a1b2c3d4e5f6g7h8"
SUBNET_ID="subnet-0a1b2c3d4e5f6g7h8"
KEY_PAIR="genomics-keypair"

# Deploy master stack with File Gateway
aws cloudformation deploy \
  --template-file master-stack.yaml \
  --stack-name ${STACK_NAME} \
  --parameter-overrides \
    BucketName=${BUCKET_NAME} \
    EnableReplication=false \
    EnableFileGateway=true \
    TemplateBucketName=${TEMPLATE_BUCKET_NAME} \
    FileGatewayVpcId=${VPC_ID} \
    FileGatewaySubnetId=${SUBNET_ID} \
    FileGatewayKeyPairName=${KEY_PAIR} \
  --region ${REGION} \
  --capabilities CAPABILITY_NAMED_IAM

# Wait for stack creation
aws cloudformation wait stack-create-complete \
  --stack-name ${STACK_NAME} \
  --region ${REGION}
```

**With Both Replication and File Gateway:**
```bash
# Set all variables
TEMPLATE_BUCKET_NAME="genomics-cloudformation-templates"
BUCKET_NAME="genomics-data-bucket"
STACK_NAME="genomics-s3-master"
REGION="ap-southeast-2"
REPLICATION_BUCKET_ARN="arn:aws:s3:::genomics-data-bucket-replica-ACCOUNT_ID"
VPC_ID="vpc-0a1b2c3d4e5f6g7h8"
SUBNET_ID="subnet-0a1b2c3d4e5f6g7h8"
KEY_PAIR="genomics-keypair"

# Deploy master stack with both features
aws cloudformation deploy \
  --template-file master-stack.yaml \
  --stack-name ${STACK_NAME} \
  --parameter-overrides \
    BucketName=${BUCKET_NAME} \
    EnableReplication=true \
    EnableFileGateway=true \
    TemplateBucketName=${TEMPLATE_BUCKET_NAME} \
    ReplicationDestinationBucketArn=${REPLICATION_BUCKET_ARN} \
    FileGatewayVpcId=${VPC_ID} \
    FileGatewaySubnetId=${SUBNET_ID} \
    FileGatewayKeyPairName=${KEY_PAIR} \
  --region ${REGION} \
  --capabilities CAPABILITY_NAMED_IAM

# Wait for stack creation
aws cloudformation wait stack-create-complete \
  --stack-name ${STACK_NAME} \
  --region ${REGION}
```

#### Step 3: Verify Deployment

After deployment, verify that everything was created correctly:

```bash
# Get stack outputs
aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs' \
  --output table

# Verify S3 bucket exists
aws s3 ls --region ap-southeast-2 | grep genomics-data-bucket

# Check nested stacks
aws cloudformation list-stacks \
  --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE \
  --region ap-southeast-2 \
  --query 'StackSummaries[?contains(StackName, `genomics-s3`) || contains(StackName, `MainInfrastructure`) || contains(StackName, `FileGateway`)]' \
  --output table
```

#### Step 4: Subscribe to SNS Topic (Optional but Recommended)

**Note:** The SNS topic includes a policy that allows S3 to publish notifications to it. This is required for S3 bucket event notifications.

Subscribe to the SNS topic to receive CloudWatch alarm notifications:

```bash
# Get the SNS topic ARN from stack outputs
SNS_TOPIC_ARN=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`SNSTopicArn`].OutputValue' \
  --output text)

echo "SNS Topic ARN: ${SNS_TOPIC_ARN}"

# Subscribe your email
aws sns subscribe \
  --topic-arn ${SNS_TOPIC_ARN} \
  --protocol email \
  --notification-endpoint your-email@example.com \
  --region ap-southeast-2

# You'll receive a confirmation email - click the link to confirm
```

**Important:** You must confirm your email subscription by clicking the confirmation link in the email you receive.

**Alternative: Subscribe via AWS Console:**
1. Go to SNS → Topics
2. Find the topic (name contains `genomics-s3`)
3. Click "Create subscription"
4. Select "Email" protocol
5. Enter your email address
6. Click "Create subscription"
7. Confirm via email

#### Step 5: View CloudWatch Dashboard (Optional)

View the CloudWatch dashboard to monitor your S3 bucket:

```bash
# Get dashboard name
DASHBOARD_NAME=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`DashboardName`].OutputValue' \
  --output text)

echo "Dashboard Name: ${DASHBOARD_NAME}"

# View dashboard in AWS Console
echo "View dashboard at: https://console.aws.amazon.com/cloudwatch/home?region=ap-southeast-2#dashboards:name=${DASHBOARD_NAME}"
```

Or view it in the AWS Console:
1. Go to CloudWatch → Dashboards
2. Find the dashboard (name contains `genomics-s3`)
3. Click to view metrics

## Parameters

### Master Stack Parameters

- **BucketCount** (default: `1`): Number of S3 buckets to create (1-10)
  - Each bucket will be named: `{BucketNamePrefix}-1`, `{BucketNamePrefix}-2`, etc.
  - Example: With `BucketCount=3` and `BucketNamePrefix=genomics-data-bucket`, creates:
    - `genomics-data-bucket-1-{accountId}`
    - `genomics-data-bucket-2-{accountId}`
    - `genomics-data-bucket-3-{accountId}`

- **BucketNamePrefix** (default: `genomics-data-bucket`): Prefix for bucket names
  - Buckets will be named: `{prefix}-1`, `{prefix}-2`, `{prefix}-3`, etc.
  - AWS Account ID is automatically appended to ensure uniqueness
  - Example: `genomics-data-bucket` → `genomics-data-bucket-1-123456789012`

- **ReplicationRegion** (default: `ap-southeast-4`): Target region for replication (Melbourne - ap-southeast-4)
  - All buckets will replicate to this region
  - Replication destination buckets: `{prefix}-{N}-replica-{accountId}`

- **EnableReplication** (default: `true`): Enable/disable cross-region replication
  - If enabled, each bucket gets its own replication destination bucket
  - Replication ARNs are automatically constructed from the bucket name prefix

- **TemplateBucketName**: S3 bucket name where nested stack templates are stored (required for nested stacks)

- **Environment** (default: `np`): Environment identifier (np for non-production, prod for production)
  - Appended to all resource names for separation
  - Example: `S3Rep-genomics-data-bucket-np` vs `S3Rep-genomics-data-bucket-prod`

- **VpcId** (optional): VPC ID for S3 VPC Interface Endpoint security group (for on-premises Storage Gateway)
  - If provided, creates a security group for S3 VPC Interface Endpoint
  - Required if you need to attach a security group to your S3 VPC Interface Endpoint

- **OnPremisesCidrBlock** (default: `0.0.0.0/0`): CIDR block for on-premises Storage Gateway network
  - Used in the security group ingress rule for HTTPS (443)
  - Restrict to your actual on-premises network CIDR for better security (e.g., `10.0.0.0/16`)

- **EnableFileGateway** (default: `false`): Enable File Gateway infrastructure
  - If enabled, File Gateway will use the first bucket (bucket-1)

- **FileGatewayVpcId** (optional): Existing VPC ID for File Gateway
  - VPC will be created if not provided

- **FileGatewaySubnetId** (optional): Existing Subnet ID for File Gateway
  - Subnet will be created if not provided

- **FileGatewayKeyPairName** (optional): EC2 Key Pair name for File Gateway instance

### Main Infrastructure Nested Stack Parameters

- **BucketName**: Individual bucket name (e.g., `{prefix}-1`, `{prefix}-2`)
- **EnableReplication**: Passed from master stack
- **ReplicationRegion**: Passed from master stack
- **ReplicationDestinationBucketArn**: Automatically constructed from bucket name pattern
- **Environment**: Passed from master stack

## Outputs

The master stack outputs:

- **BucketCount**: Number of S3 buckets created (1-10)
- **BucketNamePrefix**: Prefix used for bucket names
- **Bucket1Name**: Name of the first S3 bucket (`{prefix}-1-{accountId}`)
- **Bucket1Arn**: ARN of the first S3 bucket
- **ReplicationBucketPattern**: Pattern for replication bucket names (if replication enabled)
  - Format: `{prefix}-{N}-replica-{accountId}`
  - Example: `genomics-data-bucket-1-replica-123456789012`
  - Each bucket gets its own replication destination: `{prefix}-1-replica-{accountId}`, `{prefix}-2-replica-{accountId}`, etc.
- **FileGatewayRoleArn**: IAM Role ARN for S3 File Gateway (from first bucket)
- **ReplicationRoleArn1**: IAM Role ARN for S3 Replication (bucket 1, if replication enabled)
- **SNSTopicArn1**: SNS Topic ARN for CloudWatch alarms (bucket 1)
- **DashboardName1**: CloudWatch Dashboard name (bucket 1)
- **FileGatewayVpcId**: VPC ID for File Gateway (if enabled)
- **FileGatewaySecurityGroupId**: Security Group ID for File Gateway (if enabled)
- **FileGatewayInstructions**: Instructions for completing File Gateway setup (if enabled)
- **S3VpcEndpointSecurityGroupId**: Security Group ID for S3 VPC Interface Endpoint (if VpcId provided)
  - Use this security group when creating your S3 VPC Interface Endpoint
  - Allows HTTPS (443) traffic from the specified on-premises CIDR block
- **Region**: AWS region (ap-southeast-2)

**Note:** For buckets 2-10, outputs are available from their respective nested stacks:
- `InfrastructureStack1.Outputs.BucketName` (bucket 2)
- `InfrastructureStack2.Outputs.BucketName` (bucket 3)
- etc.

## Lifecycle Policy Distribution

The lifecycle policies are configured as follows:
- **Standard**: Objects start in Standard storage class
- **Standard-IA**: Objects transition after 30 days (for infrequent access patterns)
- **Glacier Instant Retrieval**: Objects transition after 90 days (for long-term archive with instant retrieval)
- **Version Expiration**: Non-current versions expire after 365 days

## Monitoring

CloudWatch monitoring includes:

1. **Dashboard**: Visual metrics for:
   - Bucket size by storage class (Standard, Standard-IA, Glacier Instant Retrieval)
   - Number of objects
   - Total requests
   - Error rates (4xx and 5xx)

2. **Alarms**:
   - Bucket size exceeding 1TB
   - Object count exceeding 1 million
   - 4xx errors exceeding 10 in 5 minutes
   - 5xx errors (any occurrence)

## Updating the Stack

To update the master stack:

**Using the deployment script (Recommended):**
```bash
# Update templates in S3 and redeploy stack
./deploy.sh \
  --template-bucket genomics-cloudformation-templates \
  --bucket-name genomics-data-bucket \
  --stack-name genomics-s3-master
```

**Or manually:**

```bash
# First, update templates in S3 if you've made changes
./deploy.sh --upload-only --template-bucket genomics-cloudformation-templates

# Then update the master stack
aws cloudformation deploy \
  --template-file master-stack.yaml \
  --stack-name genomics-s3-master \
  --parameter-overrides \
    BucketCount=1 \
    BucketNamePrefix=genomics-data-bucket \
    EnableReplication=true \
    TemplateBucketName=genomics-cloudformation-templates \
  --region ap-southeast-2 \
  --capabilities CAPABILITY_NAMED_IAM

# Wait for update to complete
aws cloudformation wait stack-update-complete \
  --stack-name genomics-s3-master \
  --region ap-southeast-2
```

**Important Notes:**
- Changes to nested stack templates require uploading the updated templates to S3 before updating the master stack
- The master stack will automatically update nested stacks if the templates in S3 have changed
- Some updates may require stack replacement (e.g., bucket name changes) - CloudFormation will warn you
- Always validate templates before updating: `aws cloudformation validate-template --template-body file://master-stack.yaml`

## Cleanup

To delete the infrastructure:

```bash
# Delete master stack (this will delete nested stacks)
aws cloudformation delete-stack \
  --stack-name genomics-s3-master \
  --region ap-southeast-2

# Wait for master stack deletion to complete
aws cloudformation wait stack-delete-complete \
  --stack-name genomics-s3-master \
  --region ap-southeast-2

# Delete replication destination stack (if created)
aws cloudformation delete-stack \
  --stack-name genomics-s3-replication-destination \
  --region ap-southeast-4
```

**Warning**: Empty the S3 buckets before deleting the stacks, or the deletion will fail.

## Notes

1. **Nested Stacks**: Nested stacks require templates to be stored in S3. Use the `upload-templates.sh` script or manually upload templates.

2. **Cross-Region Replication**: The replication destination bucket must be created in a different region before enabling replication on the source bucket. This is deployed as a separate stack due to CloudFormation limitations.

3. **Bucket Names**: S3 bucket names must be globally unique. The templates append the AWS Account ID to ensure uniqueness.

4. **Lifecycle Transitions**: The lifecycle policies transition objects progressively based on age:
   - Standard → Standard-IA (after 30 days)
   - Standard-IA → Glacier Instant Retrieval (after 90 days)
   - This optimizes storage costs by moving infrequently accessed data to lower-cost storage classes

6. **File Gateway**: File Gateway support is available to provide on-premises access to S3 using NFS or SMB protocols. See [FILE_GATEWAY_SETUP.md](FILE_GATEWAY_SETUP.md) for complete setup instructions.

7. **Environment Parameter**: All resources include the environment identifier (np/prod) in their names to enable separation between non-production and production environments. This helps with:
   - Resource identification and organization
   - Cost tracking per environment
   - Easier management of multiple environments

8. **S3 VPC Interface Endpoint Security Group**: When deploying with on-premises Storage Gateway, you can provide a VPC ID to create a security group specifically for the S3 VPC Interface Endpoint. This security group:
   - Allows HTTPS (443) traffic from your on-premises network
   - Can be attached to your S3 VPC Interface Endpoint when creating it
   - Helps secure traffic between on-premises Storage Gateway and S3

9. **Template Updates**: When updating nested stack templates, you must:
   - Upload updated templates to S3
   - Update the master stack (it will automatically update nested stacks if templates changed)

## Troubleshooting

### Common Issues and Solutions

#### 1. Nested Stack Template Not Found

**Error:** `Template not found at https://...`

**Solutions:**
```bash
# Verify templates are uploaded to S3
aws s3 ls s3://your-templates-bucket/ --region ap-southeast-2

# Re-upload templates
./deploy.sh --upload-only --template-bucket your-templates-bucket

# Verify template bucket name is correct
aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Parameters[?ParameterKey==`TemplateBucketName`]' \
  --output table

# Check template accessibility (should be readable)
aws s3api head-object \
  --bucket your-templates-bucket \
  --key genomics-s3-infrastructure.yaml \
  --region ap-southeast-2
```

**Check Template Bucket Permissions:**
- Templates must be readable by CloudFormation
- If bucket is private, ensure CloudFormation service role has access
- Consider making templates public (read-only) for nested stacks

#### 2. Replication Not Working

**Error:** Objects not replicating to destination bucket

**Solutions:**
```bash
# Verify destination bucket exists
aws s3 ls --region ap-southeast-4 | grep replication

# Check source bucket versioning is enabled
aws s3api get-bucket-versioning \
  --bucket genomics-data-bucket-ACCOUNT_ID \
  --region ap-southeast-2

# Check destination bucket versioning is enabled
aws s3api get-bucket-versioning \
  --bucket genomics-data-bucket-replica-ACCOUNT_ID \
  --region ap-southeast-4

# Verify replication configuration
aws s3api get-bucket-replication \
  --bucket genomics-data-bucket-ACCOUNT_ID \
  --region ap-southeast-2

# Check replication IAM role permissions
REPLICATION_ROLE_ARN=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`ReplicationRoleArn`].OutputValue' \
  --output text)

aws iam get-role-policy \
  --role-name $(echo $REPLICATION_ROLE_ARN | cut -d'/' -f2) \
  --policy-name S3ReplicationPolicy

# Check destination bucket policy allows replication
aws s3api get-bucket-policy \
  --bucket genomics-data-bucket-replica-ACCOUNT_ID \
  --region ap-southeast-4 \
  --query Policy \
  --output text | jq .
```

**Common Causes:**
- Destination bucket doesn't exist or is in wrong region
- Versioning not enabled on both buckets
- Replication IAM role lacks permissions
- Destination bucket policy doesn't allow replication from source account
- Replication configuration not properly set up

#### 3. CloudWatch Alarms Not Firing

**Error:** Alarms not triggering or not sending notifications

**Solutions:**
```bash
# Verify SNS topic exists
aws sns list-topics --region ap-southeast-2 | grep genomics

# Check subscription status
SNS_TOPIC_ARN=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`SNSTopicArn`].OutputValue' \
  --output text)

aws sns list-subscriptions-by-topic \
  --topic-arn ${SNS_TOPIC_ARN} \
  --region ap-southeast-2

# Verify subscription is confirmed (Status should be "Confirmed")
aws sns list-subscriptions-by-topic \
  --topic-arn ${SNS_TOPIC_ARN} \
  --region ap-southeast-2 \
  --query 'Subscriptions[*].[Endpoint,Protocol,SubscriptionArn,Attributes.Status]' \
  --output table

# Check CloudWatch alarms
aws cloudwatch describe-alarms \
  --alarm-name-prefix genomics-s3 \
  --region ap-southeast-2 \
  --query 'Alarms[*].[AlarmName,StateValue,StateReason]' \
  --output table

# Check if metrics are being published (may take a few minutes)
aws cloudwatch get-metric-statistics \
  --namespace AWS/S3 \
  --metric-name BucketSizeBytes \
  --dimensions Name=BucketName,Value=genomics-data-bucket-ACCOUNT_ID \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 3600 \
  --statistics Average \
  --region ap-southeast-2
```

**Common Causes:**
- SNS subscription not confirmed (check email)
- Metrics not being published yet (wait 5-10 minutes after first objects)
- Alarm thresholds too high for current workload
- Alarm state is INSUFFICIENT_DATA (wait for more data)

#### 4. Stack Update Failures

**Error:** Stack update fails with template errors

**Solutions:**
```bash
# Validate template before updating
aws cloudformation validate-template \
  --template-body file://master-stack.yaml \
  --region ap-southeast-2

# Check stack events for specific errors
aws cloudformation describe-stack-events \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --max-items 20 \
  --query 'StackEvents[*].[Timestamp,ResourceStatus,ResourceStatusReason]' \
  --output table

# Ensure nested stack templates are updated in S3 first
./deploy.sh --upload-only --template-bucket your-templates-bucket

# Verify IAM permissions
aws sts get-caller-identity

# Check if stack is in UPDATE_ROLLBACK_COMPLETE state (requires manual intervention)
aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].StackStatus' \
  --output text
```

**Common Causes:**
- Nested stack templates not updated in S3
- Invalid CloudFormation template syntax
- Insufficient IAM permissions
- Stack in failed state requires manual intervention
- Parameter validation errors

#### 5. Deployment Script Errors

**Error:** `aws: error: the following arguments are required: --template-file`

**Solutions:**
```bash
# Verify master-stack.yaml exists
ls -la master-stack.yaml

# Check script syntax
bash -n deploy.sh

# Verify AWS CLI is installed and configured
aws --version
aws sts get-caller-identity

# Run with debug mode to see full commands
./deploy.sh --debug --template-bucket your-templates-bucket

# Or with bash trace mode
bash -x deploy.sh --template-bucket your-templates-bucket
```

**Common Causes:**
- Template file missing or incorrect path
- YAML syntax errors in templates (recently fixed)
- AWS CLI not properly configured
- Script execution permissions missing

**Using Debug Mode for Troubleshooting:**
```bash
# Enable debug mode to see exactly what commands are being executed
./deploy.sh --debug --template-bucket your-templates-bucket

# Debug output will show:
# - Full configuration at startup
# - Exact AWS CLI commands before execution
# - Detailed logs throughout the process
# - Helpful debugging commands when errors occur
```

#### 6. File Gateway Deployment Issues

**Error:** File Gateway stack creation fails

**Solutions:**
```bash
# Verify VPC and subnet exist
aws ec2 describe-vpcs \
  --vpc-ids vpc-0a1b2c3d4e5f6g7h8 \
  --region ap-southeast-2

aws ec2 describe-subnets \
  --subnet-ids subnet-0a1b2c3d4e5f6g7h8 \
  --region ap-southeast-2

# Verify subnet is in the specified VPC
aws ec2 describe-subnets \
  --subnet-ids subnet-0a1b2c3d4e5f6g7h8 \
  --region ap-southeast-2 \
  --query 'Subnets[0].[VpcId,SubnetId,AvailabilityZone]' \
  --output table

# Check key pair exists
aws ec2 describe-key-pairs \
  --key-names your-key-pair \
  --region ap-southeast-2

# Verify IAM permissions for EC2
aws iam get-user
aws iam list-attached-user-policies --user-name your-username
```

**Common Causes:**
- VPC ID or Subnet ID incorrect
- Subnet not in the specified VPC
- Key pair doesn't exist in the region
- Insufficient IAM permissions for EC2 operations

#### 7. Template Validation Errors

**Error:** Template validation fails

**Solutions:**
```bash
# Validate master stack template
aws cloudformation validate-template \
  --template-body file://master-stack.yaml \
  --region ap-southeast-2

# Validate nested stack templates
aws cloudformation validate-template \
  --template-body file://genomics-s3-infrastructure.yaml \
  --region ap-southeast-2

aws cloudformation validate-template \
  --template-body file://file-gateway-stack.yaml \
  --region ap-southeast-2

aws cloudformation validate-template \
  --template-body file://replication-destination-bucket.yaml \
  --region ap-southeast-4

# Check YAML syntax (if yamllint is installed)
yamllint master-stack.yaml
yamllint genomics-s3-infrastructure.yaml
yamllint file-gateway-stack.yaml
yamllint replication-destination-bucket.yaml
```

#### 8. S3 Notification and Replication Configuration Errors

**Error:** "InvalidArgument" or "Unable to validate the following destination configurations" when configuring S3 notifications

**Solutions:**
- Ensure the SNS topic has a policy that allows S3 service to publish notifications (this is automatically configured in the template)
- Verify the SNS topic ARN is correctly referenced using `!GetAtt AlarmSNSTopic.TopicArn`
- Check that the SNS topic exists before creating the bucket notification configuration

**Error:** "Priority cannot be used for this version of Cross Region Replication configuration schema"

**Solutions:**
- The `Priority` property is not supported in the replication configuration schema. It has been removed from the template.
- If you see this error, ensure you're using the latest template version without `Priority` in replication rules.

**Error:** "DeleteMarkerReplication cannot be used for this version of Cross Region Replication configuration schema"

**Solutions:**
- The `DeleteMarkerReplication` property is not supported in the replication configuration schema. It has been removed from the template.
- Ensure the replication configuration only includes supported properties: `Id`, `Status`, and `Destination`.

#### 9. Stack Deletion Failures

**Error:** Stack deletion fails

**Solutions:**
```bash
# Empty S3 buckets before deletion
BUCKET_NAME=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`BucketName`].OutputValue' \
  --output text)

# Empty bucket
aws s3 rm s3://${BUCKET_NAME} --recursive --region ap-southeast-2

# Delete all object versions (if versioning enabled)
aws s3api list-object-versions \
  --bucket ${BUCKET_NAME} \
  --region ap-southeast-2 \
  --query '{Objects: Versions[].{Key:Key,VersionId:VersionId}}' > delete.json

aws s3api delete-objects \
  --bucket ${BUCKET_NAME} \
  --delete file://delete.json \
  --region ap-southeast-2

# Delete delete markers
aws s3api list-object-versions \
  --bucket ${BUCKET_NAME} \
  --region ap-southeast-2 \
  --query '{Objects: DeleteMarkers[].{Key:Key,VersionId:VersionId}}' > delete-markers.json

aws s3api delete-objects \
  --bucket ${BUCKET_NAME} \
  --delete file://delete-markers.json \
  --region ap-southeast-2

# Then delete stack
aws cloudformation delete-stack \
  --stack-name genomics-s3-master \
  --region ap-southeast-2
```

### Getting Help

If you're still experiencing issues:

1. **Check CloudFormation Stack Events:**
   ```bash
   aws cloudformation describe-stack-events \
     --stack-name genomics-s3-master \
     --region ap-southeast-2 \
     --max-items 50 \
     --output table
   ```

2. **Check Nested Stack Events:**
   ```bash
   # Get nested stack names
   aws cloudformation list-stacks \
     --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE CREATE_FAILED UPDATE_FAILED \
     --region ap-southeast-2 \
     --query 'StackSummaries[?contains(StackName, `MainInfrastructure`) || contains(StackName, `FileGateway`)].[StackName,StackStatus]' \
     --output table
   
   # Check events for each nested stack
   aws cloudformation describe-stack-events \
     --stack-name <nested-stack-name> \
     --region ap-southeast-2 \
     --max-items 20 \
     --output table
   ```

3. **Review AWS CloudFormation Console:**
   - Go to CloudFormation → Stacks
   - Click on your stack
   - Review the Events tab for detailed error messages
   - Review the Resources tab to see which resources failed

4. **Check AWS Service Limits:**
   - S3 bucket limits per account
   - CloudFormation stack limits
   - IAM role limits

5. **Enable AWS CloudTrail:**
   - Review API calls for permission errors
   - Check for service-specific errors

## Security Considerations

- All buckets have public access blocked
- Server-side encryption is enabled by default (AES256)
- IAM roles follow least privilege principles
- Versioning is enabled for data protection
- Cross-region replication provides disaster recovery

## Cost Optimization

- Lifecycle policies automatically transition objects to lower-cost storage classes based on age
- Standard-IA for infrequent access (30 days)
- Glacier Instant Retrieval for long-term archive (90 days)
- Non-current versions expire after 365 days to reduce costs

## Stack Architecture Benefits

Using nested stacks provides:
- **Modularity**: Each component is separated into its own stack
- **Maintainability**: Easier to update individual components
- **Reusability**: Nested stack templates can be reused
- **Organization**: Clear hierarchy and dependency management
- **Visibility**: Easy to see which nested stacks are deployed

## GitHub Actions CI/CD

This repository includes GitHub Actions workflows for automated deployment and validation:

### Workflows

1. **deploy.yml** - Main deployment workflow
   - Manual deployment with parameters
   - Auto-deploy on push to main/master
   - Template validation before deployment

2. **validate.yml** - Template validation
   - Validates CloudFormation templates on PRs
   - Checks YAML syntax and template structure

3. **cleanup.yml** - Infrastructure cleanup
   - Manual workflow to delete stacks
   - Use with caution!

### Setup

1. **Configure GitHub Secrets:**
   - `AWS_ACCESS_KEY_ID` - AWS access key
   - `AWS_SECRET_ACCESS_KEY` - AWS secret key
   - `TEMPLATE_BUCKET_NAME` - S3 bucket for templates (for auto-deploy)

2. **Manual Deployment:**
   - Go to Actions → Deploy Genomics S3 Infrastructure
   - Click "Run workflow"
   - Fill in parameters and deploy

3. **Auto-Deploy:**
   - Push to main/master branch
   - Workflow automatically validates and deploys

For detailed information, see [.github/README.md](.github/README.md)

## Support

For issues or questions:
1. Check CloudFormation stack events for error details
2. Review AWS CloudFormation documentation for nested stacks
3. Verify all prerequisites are met
4. Check IAM permissions for all resources
5. Review GitHub Actions workflow logs for CI/CD issues
