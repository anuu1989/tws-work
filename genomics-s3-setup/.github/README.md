# GitHub Actions Workflows

This directory contains GitHub Actions workflows for automating the deployment and validation of the Genomics S3 Infrastructure.

## Workflows

### 1. deploy.yml - Main Deployment Workflow

Deploys the infrastructure to AWS using nested CloudFormation stacks.

**Triggers:**
- Manual workflow dispatch (with parameters)
- Push to `main` or `master` branch (auto-deploy)
- Pull request (validation only)

**Features:**
- Template validation before deployment
- **Automatic replication bucket deployment** in secondary region (ap-southeast-4)
- **File Gateway infrastructure deployment** (optional)
- Configurable deployment modes (full, upload-only, deploy-only)
- Supports manual and automated deployments
- Displays stack outputs after deployment
- Comprehensive deployment summaries

**Workflow Steps:**
1. **Validate** - Validates all CloudFormation templates
2. **Deploy Replication Bucket** - Deploys replication destination bucket in Melbourne (ap-southeast-4)
3. **Deploy Main Infrastructure** - Deploys master stack with nested stacks including:
   - S3 bucket with Intelligent Tiering
   - Lifecycle policies
   - IAM roles (File Gateway, Replication)
   - CloudWatch monitoring
   - File Gateway infrastructure (if enabled)

**Required Secrets:**
- `AWS_ACCESS_KEY_ID` - AWS access key
- `AWS_SECRET_ACCESS_KEY` - AWS secret key
- `TEMPLATE_BUCKET_NAME` - S3 bucket for CloudFormation templates (for auto-deploy)
- `BUCKET_NAME` - Genomics data bucket name (optional, defaults to `genomics-data-bucket`)
- `STACK_NAME` - Master stack name (optional, defaults to `genomics-s3-master`)
- `ENABLE_REPLICATION` - Enable replication (optional, defaults to `true`)

**Optional Secrets for File Gateway:**
- `ENABLE_FILE_GATEWAY` - Enable File Gateway `true` or `false` (default: `false`)
- `FILE_GATEWAY_VPC_ID` - Existing VPC ID for File Gateway (required if File Gateway enabled)
- `FILE_GATEWAY_SUBNET_ID` - Existing Subnet ID for File Gateway (required if File Gateway enabled)
- `FILE_GATEWAY_KEY_PAIR` - EC2 Key Pair name for File Gateway instance

**Manual Deployment:**
1. Go to Actions tab
2. Select "Deploy Genomics S3 Infrastructure"
3. Click "Run workflow"
4. Fill in the parameters:
   - **Deployment mode**: `full`, `upload-only`, or `deploy-only`
   - **Template bucket**: Your S3 bucket name (required)
   - **Bucket name**: Genomics data bucket name (optional)
   - **Stack name**: Custom stack name (optional)
   - **Enable replication**: `true` or `false` (default: `true`)
   - **Enable File Gateway**: `true` or `false` (default: `false`)
   - **File Gateway VPC ID**: Existing VPC ID (required if File Gateway enabled)
   - **File Gateway Subnet ID**: Existing Subnet ID (required if File Gateway enabled)
   - **File Gateway Key Pair**: EC2 Key Pair name (optional)

### 2. validate.yml - Template Validation Workflow

Validates CloudFormation templates on pull requests and feature branches.

**Triggers:**
- Pull requests to `main` or `master`
- Pushes to feature branches (not main/master)

**Features:**
- AWS CloudFormation template validation
- cfn-lint for additional checks
- Shell script syntax validation
- YAML syntax validation

**Required Secrets:**
- `AWS_ACCESS_KEY_ID` - AWS access key (for template validation)
- `AWS_SECRET_ACCESS_KEY` - AWS secret key

### 3. cleanup.yml - Infrastructure Cleanup Workflow

Deletes CloudFormation stacks (for cleanup/testing purposes).

**Triggers:**
- Manual workflow dispatch only

**Features:**
- Deletes master stack
- Optionally deletes replication stack
- Waits for deletion to complete

**⚠️ Warning:** This permanently deletes infrastructure. Make sure to empty S3 buckets before deletion.

**Manual Cleanup:**
1. Go to Actions tab
2. Select "Cleanup Infrastructure"
3. Click "Run workflow"
4. Fill in the parameters:
   - Stack name: Master stack name to delete
   - Replication stack name: Replication stack name (optional)
   - Delete replication: Whether to delete replication stack

## Required GitHub Secrets

Set these in your repository settings (Settings → Secrets and variables → Actions):

### Required for Deployment:
- `AWS_ACCESS_KEY_ID` - AWS IAM user access key with deployment permissions
- `AWS_SECRET_ACCESS_KEY` - AWS IAM user secret key
- `TEMPLATE_BUCKET_NAME` - S3 bucket name for storing CloudFormation templates

### Optional for Deployment:
- `BUCKET_NAME` - Genomics data bucket name (default: `genomics-data-bucket`)
- `STACK_NAME` - Master stack name (default: `genomics-s3-master`)
- `ENABLE_REPLICATION` - Enable replication `true` or `false` (default: `true`)

### For File Gateway (Optional):
- `ENABLE_FILE_GATEWAY` - Enable File Gateway `true` or `false` (default: `false`)
- `FILE_GATEWAY_VPC_ID` - Existing VPC ID for File Gateway (required if `ENABLE_FILE_GATEWAY=true`)
- `FILE_GATEWAY_SUBNET_ID` - Existing Subnet ID for File Gateway (required if `ENABLE_FILE_GATEWAY=true`)
- `FILE_GATEWAY_KEY_PAIR` - EC2 Key Pair name for File Gateway instance

## Required IAM Permissions

The AWS credentials used should have permissions for:
- CloudFormation (create, update, delete stacks)
- S3 (create buckets, upload files, read/write objects)
- IAM (create roles and policies)
- CloudWatch (create alarms and dashboards)
- SNS (create topics)

Example IAM policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "cloudformation:*",
        "s3:*",
        "iam:*",
        "cloudwatch:*",
        "sns:*",
        "logs:*"
      ],
      "Resource": "*"
    }
  ]
}
```

## Workflow Environments

The deployment workflow uses a `production` environment for additional protection. You can configure:
- Required reviewers (for manual approval)
- Deployment branches (restrict which branches can deploy)
- Environment secrets (environment-specific configuration)

## Best Practices

1. **Use manual dispatch for production deployments** - Provides control and visibility
2. **Enable branch protection** - Require PR reviews and status checks
3. **Use environment protection** - Require manual approval for production
4. **Monitor workflow runs** - Check Actions tab regularly
5. **Review deployment summaries** - Check stack outputs after deployment

## Troubleshooting

### Workflow fails with "Access Denied"
- Check AWS credentials are correct
- Verify IAM permissions are sufficient
- Ensure template bucket exists or can be created

### Template validation fails
- Check YAML syntax
- Verify CloudFormation template syntax
- Review AWS CloudFormation service limits

### Deployment timeout
- CloudFormation stacks can take time to deploy
- Check AWS CloudFormation console for stack status
- Consider increasing workflow timeout if needed

