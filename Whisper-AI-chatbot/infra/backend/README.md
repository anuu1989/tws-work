# Terraform Backend Infrastructure

This directory contains the Terraform configuration for setting up a centralized backend to store Terraform state files in S3 with DynamoDB for state locking.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    AWS Account                               │
│                                                             │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │   S3 Bucket     │  │   DynamoDB      │                  │
│  │                 │  │                 │                  │
│  │ • State Files   │  │ • State Locking │                  │
│  │ • Versioning    │  │ • Consistency   │                  │
│  │ • Encryption    │  │ • Coordination  │                  │
│  └─────────────────┘  └─────────────────┘                  │
│           │                      │                          │
│           └──────────┬───────────┘                          │
│                      │                                      │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                KMS Key                                  │ │
│  │                                                         │ │
│  │ • Encryption at Rest                                    │ │
│  │ • Key Rotation                                          │ │
│  │ • Access Control                                        │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## 📋 Components

### S3 Bucket
- **Purpose**: Store Terraform state files
- **Features**:
  - Versioning enabled for state history
  - Server-side encryption with KMS
  - Public access blocked
  - Lifecycle policies for cleanup
  - Access logging
  - Cross-region replication (optional)

### DynamoDB Table
- **Purpose**: State locking and consistency
- **Features**:
  - Pay-per-request billing
  - Point-in-time recovery
  - Server-side encryption
  - CloudWatch monitoring

### KMS Key
- **Purpose**: Encryption for S3 and DynamoDB
- **Features**:
  - Automatic key rotation
  - Fine-grained access control
  - CloudTrail integration

## 🚀 Quick Setup

### 1. Deploy Backend Infrastructure

```bash
# Navigate to backend directory
cd infra/backend

# Copy example variables
cp terraform.tfvars.example terraform.tfvars

# Edit variables as needed
vim terraform.tfvars

# Run setup script
./setup-backend.sh -p whisper-ai -r ap-southeast-2 -y
```

### 2. Configure Main Infrastructure

```bash
# Navigate back to main infra directory
cd ..

# Initialize with remote backend
terraform init -backend-config=config/backend-dev.hcl

# Migrate existing state (if any)
terraform init -migrate-state
```

## 🔧 Configuration

### Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `aws_region` | AWS region for backend resources | `ap-southeast-2` | No |
| `project_name` | Project name for resource naming | `whisper-ai` | No |
| `enable_versioning` | Enable S3 bucket versioning | `true` | No |
| `enable_encryption` | Enable S3 bucket encryption | `true` | No |
| `lifecycle_expiration_days` | Days to keep old versions | `90` | No |
| `dynamodb_billing_mode` | DynamoDB billing mode | `PAY_PER_REQUEST` | No |
| `enable_point_in_time_recovery` | Enable DynamoDB PITR | `true` | No |

### Environment-Specific Configuration

The backend supports multiple environments with separate state files:

```
s3://bucket-name/
├── environments/
│   ├── dev/terraform.tfstate
│   ├── staging/terraform.tfstate
│   └── prod/terraform.tfstate
└── backend/terraform.tfstate
```

## 📁 File Structure

```
backend/
├── main.tf                    # Main configuration and providers
├── variables.tf               # Input variables
├── s3.tf                     # S3 bucket configuration
├── dynamodb.tf               # DynamoDB table configuration
├── outputs.tf                # Output values
├── terraform.tfvars.example  # Example variables
├── setup-backend.sh          # Setup script
└── README.md                 # This file
```

## 🛠️ Usage

### Initial Setup

1. **Deploy Backend Infrastructure**:
   ```bash
   cd infra/backend
   ./setup-backend.sh
   ```

2. **Configure Main Infrastructure**:
   ```bash
   cd ..
   terraform init -backend-config=config/backend-dev.hcl
   ```

### Environment Management

#### Development Environment
```bash
terraform init -backend-config=config/backend-dev.hcl
terraform workspace select dev || terraform workspace new dev
```

#### Staging Environment
```bash
terraform init -backend-config=config/backend-staging.hcl
terraform workspace select staging || terraform workspace new staging
```

#### Production Environment
```bash
terraform init -backend-config=config/backend-prod.hcl
terraform workspace select prod || terraform workspace new prod
```

### State Migration

If you have existing local state, use the migration script:

```bash
cd infra
./scripts/migrate-to-remote-backend.sh -e dev
```

## 🔒 Security Features

### S3 Bucket Security
- **Encryption**: AES-256 with customer-managed KMS keys
- **Access Control**: Bucket policies prevent insecure access
- **Versioning**: Maintains history of state changes
- **Public Access Block**: Prevents accidental public exposure
- **Access Logging**: Tracks all bucket access

### DynamoDB Security
- **Encryption**: Server-side encryption with KMS
- **Access Control**: IAM-based access control
- **Point-in-Time Recovery**: Backup and restore capabilities
- **Monitoring**: CloudWatch alarms for throttling

### KMS Security
- **Key Rotation**: Automatic annual key rotation
- **Access Policies**: Fine-grained access control
- **Audit Trail**: CloudTrail logs all key usage

## 📊 Monitoring

### CloudWatch Alarms

The setup includes CloudWatch alarms for:
- DynamoDB read throttling
- DynamoDB write throttling
- S3 bucket access patterns (optional)

### Metrics to Monitor

- **S3 Metrics**:
  - Bucket size
  - Number of objects
  - Request metrics
  - Error rates

- **DynamoDB Metrics**:
  - Read/write capacity utilization
  - Throttling events
  - Error rates

## 🔄 Backup and Recovery

### S3 Versioning
- Automatic versioning of state files
- Configurable lifecycle policies
- Cross-region replication (optional)

### DynamoDB Backup
- Point-in-time recovery enabled
- Automatic backups
- On-demand backup capability

### Recovery Procedures

#### Restore Previous State Version
```bash
# List state versions
aws s3api list-object-versions --bucket bucket-name --prefix environments/dev/terraform.tfstate

# Download specific version
aws s3api get-object --bucket bucket-name --key environments/dev/terraform.tfstate --version-id VERSION_ID terraform.tfstate

# Restore state
terraform state push terraform.tfstate
```

#### Recover from DynamoDB Lock Issues
```bash
# Force unlock (use with caution)
terraform force-unlock LOCK_ID

# Check lock status
aws dynamodb scan --table-name terraform-state-lock --filter-expression "LockID = :lockid" --expression-attribute-values '{":lockid":{"S":"LOCK_ID"}}'
```

## 🚨 Troubleshooting

### Common Issues

#### Backend Initialization Fails
```bash
# Check AWS credentials
aws sts get-caller-identity

# Verify bucket exists
aws s3 ls s3://bucket-name

# Check permissions
aws s3api head-bucket --bucket bucket-name
```

#### State Lock Issues
```bash
# Check DynamoDB table
aws dynamodb describe-table --table-name terraform-state-lock

# List active locks
aws dynamodb scan --table-name terraform-state-lock
```

#### Permission Errors
```bash
# Check IAM permissions
aws iam simulate-principal-policy --policy-source-arn USER_ARN --action-names s3:GetObject --resource-arns BUCKET_ARN
```

### Debug Commands

```bash
# Enable Terraform debug logging
export TF_LOG=DEBUG

# Test backend connectivity
terraform init -backend-config=config/backend-dev.hcl -input=false

# Verify state operations
terraform state list
terraform state show RESOURCE_NAME
```

## 🔧 Maintenance

### Regular Tasks

#### Monthly
- Review S3 lifecycle policies
- Check CloudWatch alarms
- Verify backup procedures

#### Quarterly
- Rotate access keys
- Review IAM permissions
- Update Terraform version

#### Annually
- Review KMS key policies
- Audit access logs
- Update security configurations

### Cleanup Procedures

#### Remove Old State Versions
```bash
# Configure lifecycle policy
aws s3api put-bucket-lifecycle-configuration --bucket bucket-name --lifecycle-configuration file://lifecycle.json
```

#### Clean DynamoDB Locks
```bash
# Remove stale locks (be careful!)
aws dynamodb delete-item --table-name terraform-state-lock --key '{"LockID":{"S":"LOCK_ID"}}'
```

## 📚 Best Practices

### State Management
1. **Always use remote state** for team collaboration
2. **Use separate state files** for different environments
3. **Enable versioning** for state history
4. **Regular backups** of critical state files

### Security
1. **Encrypt everything** (S3, DynamoDB, in-transit)
2. **Least privilege access** for IAM policies
3. **Regular key rotation** for KMS keys
4. **Monitor access** with CloudTrail

### Operations
1. **Automate backend setup** with scripts
2. **Document procedures** for team members
3. **Test recovery procedures** regularly
4. **Monitor costs** and optimize resources

## 📞 Support

For issues with the backend setup:

1. **Check logs**: CloudTrail, CloudWatch
2. **Verify permissions**: IAM policies
3. **Test connectivity**: AWS CLI commands
4. **Review documentation**: This README

## 🔗 Additional Resources

- [Terraform Backend Configuration](https://www.terraform.io/docs/language/settings/backends/s3.html)
- [AWS S3 Security Best Practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html)
- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [KMS Best Practices](https://docs.aws.amazon.com/kms/latest/developerguide/best-practices.html)