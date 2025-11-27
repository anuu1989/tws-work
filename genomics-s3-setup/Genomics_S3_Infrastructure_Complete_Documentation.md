# Genomics S3 Infrastructure - Complete Setup and Testing Documentation

**Document Created By**: Anurag Vaidhya  
**Date**: 2024  
**Version**: 1.0

---

## Introduction

This comprehensive documentation has been created to provide a complete reference guide for the Genomics S3 Infrastructure project. The document covers all aspects of the infrastructure setup, including:

- CloudFormation-based infrastructure deployment
- On-premises S3 File Gateway configuration and activation
- AWS DataSync agent setup and activation
- VPC endpoints configuration for private connectivity
- Direct Connect integration
- Comprehensive testing procedures for both NFS and SMB protocols
- Troubleshooting guides and best practices

This documentation is based on hands-on experience and testing of the Genomics S3 Infrastructure setup, ensuring all procedures have been validated and tested in real-world scenarios.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Infrastructure Deployment](#infrastructure-deployment)
4. [VPC Endpoints Configuration](#vpc-endpoints-configuration)
5. [Direct Connect Setup](#direct-connect-setup)
6. [S3 File Gateway Setup (On-Premises)](#s3-file-gateway-setup-on-premises)
7. [S3 File Gateway Activation](#s3-file-gateway-activation)
8. [AWS DataSync Agent Setup (On-Premises)](#aws-datasync-agent-setup-on-premises)
9. [AWS DataSync Agent Activation](#aws-datasync-agent-activation)
10. [Testing Procedures](#testing-procedures)
11. [Troubleshooting](#troubleshooting)
12. [Monitoring and Maintenance](#monitoring-and-maintenance)

---

## Project Overview

This project provides a comprehensive AWS S3 infrastructure solution for genomics data storage with the following features:

- **Multiple S3 Buckets**: Support for 1-10 S3 buckets with automatic naming
- **Cross-Region Replication**: Automatic replication from Sydney (ap-southeast-2) to Melbourne (ap-southeast-4)
- **S3 File Gateway**: On-premises access to S3 buckets via NFS and SMB protocols
- **AWS DataSync**: High-performance data transfer between on-premises and S3
- **VPC Endpoints**: Private connectivity for Storage Gateway, S3, and DataSync services
- **Direct Connect**: Dedicated network connection between on-premises and AWS
- **Lifecycle Management**: Automatic storage class transitions for cost optimization
- **Monitoring**: CloudWatch dashboards and alarms for operational visibility

### Key Components

1. **CloudFormation Stacks**:
   - Master Stack: Orchestrates all nested stacks
   - Infrastructure Stack: Creates S3 buckets, IAM roles, CloudWatch monitoring
   - Replication Stack: Creates destination buckets in replication region
   - File Gateway Stack: Creates security groups and IAM roles for File Gateway

2. **On-Premises Components**:
   - S3 File Gateway VM: Provides NFS/SMB access to S3
   - DataSync Agent: High-performance data transfer agent
   - VPC Endpoints: Private connectivity to AWS services
   - Direct Connect: Dedicated network connection

---

## Architecture

### High-Level Architecture

```
On-Premises Environment
├── S3 File Gateway VM
│   ├── NFS Share (port 2049)
│   └── SMB Share (port 445)
│
├── DataSync Agent
│   ├── NFS Source/Target
│   └── SMB Source/Target
│
└── Network Infrastructure
    ├── Direct Connect Connection
    ├── VPC Endpoints
    │   ├── Storage Gateway Endpoint
    │   ├── S3 Endpoint
    │   └── DataSync Endpoint
    └── Security Groups

        ↓ (via Direct Connect + VPC Endpoints)

AWS Cloud (ap-southeast-2 - Sydney)
├── S3 Buckets (genomics-data-bucket-{N}-{accountId})
│   ├── Versioning Enabled
│   ├── Lifecycle Policies
│   └── Replication Configuration
│
├── IAM Roles
│   ├── File Gateway Role
│   ├── Replication Role
│   └── DataSync Role
│
└── CloudWatch Monitoring
    ├── Dashboards
    └── Alarms

        ↓ (Cross-Region Replication)

AWS Cloud (ap-southeast-4 - Melbourne)
└── Replication Buckets (genomics-data-bucket-{N}-replica-{accountId})
```

### Network Flow

1. **File Gateway Traffic**:
   - On-Premises Client → File Gateway VM → VPC Endpoint (Storage Gateway) → S3 Bucket
   - Uses Direct Connect for connectivity

2. **DataSync Traffic**:
   - On-Premises Source → DataSync Agent → VPC Endpoint (DataSync) → S3 Bucket
   - Uses Direct Connect for connectivity

3. **S3 Direct Access**:
   - On-Premises Application → VPC Endpoint (S3) → S3 Bucket
   - Uses Direct Connect for connectivity

---

## Infrastructure Deployment

### Prerequisites

1. **AWS CLI Configuration**:
```bash
# Verify AWS CLI is installed
aws --version

# Configure credentials
aws configure

# Verify access
aws sts get-caller-identity
```

2. **Required AWS Permissions**:
   - S3: Full access to create buckets, policies, versioning, replication
   - IAM: Create roles and policies
   - CloudFormation: Create, update, delete stacks
   - CloudWatch: Create dashboards and alarms
   - SNS: Create topics and subscriptions
   - EC2: Describe VPCs, subnets, security groups
   - Storage Gateway: Create and manage gateways
   - DataSync: Create and manage tasks and agents

3. **Network Requirements**:
   - Direct Connect connection established
   - VPC with appropriate subnets
   - Route tables configured for VPC endpoints
   - Security groups for VPC endpoints

### Deployment Steps

#### Step 1: Deploy Infrastructure Stack

```bash
# Navigate to project directory
cd /path/to/genomics-s3-setup

# Make deploy script executable
chmod +x deploy.sh

# Deploy with File Gateway support
./deploy.sh \
  --template-bucket your-templates-bucket \
  --bucket-name genomics-data-bucket \
  --bucket-count 1 \
  --enable-replication \
  --enable-file-gateway \
  --file-gateway-vpc vpc-xxxxxxxx \
  --file-gateway-subnet subnet-xxxxxxxx \
  --vpc-id vpc-xxxxxxxx \
  --on-premises-cidr 10.0.0.0/16 \
  --environment np
```

#### Step 2: Verify Deployment

```bash
# Get stack outputs
aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs' \
  --output table

# Verify S3 bucket exists
aws s3 ls --region ap-southeast-2 | grep genomics-data-bucket

# Verify IAM roles
aws iam list-roles --query 'Roles[?contains(RoleName, `genomics`) || contains(RoleName, `S3FG`) || contains(RoleName, `S3Rep`)]' --output table
```

#### Step 3: Get Required Information

```bash
# Get bucket ARN
BUCKET_ARN=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`Bucket1Arn`].OutputValue' \
  --output text)

# Get File Gateway Role ARN
FILE_GATEWAY_ROLE_ARN=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`FileGatewayRoleArn`].OutputValue' \
  --output text)

# Get S3 VPC Endpoint Security Group
S3_ENDPOINT_SG=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`S3VpcEndpointSecurityGroupId`].OutputValue' \
  --output text)

echo "Bucket ARN: $BUCKET_ARN"
echo "File Gateway Role ARN: $FILE_GATEWAY_ROLE_ARN"
echo "S3 Endpoint Security Group: $S3_ENDPOINT_SG"
```

---

## VPC Endpoints Configuration

### Overview

VPC endpoints provide private connectivity to AWS services without requiring internet gateway or NAT gateway. For this setup, we need:

1. **Storage Gateway Endpoint**: For File Gateway activation and management
2. **S3 Endpoint**: For direct S3 access and File Gateway operations
3. **DataSync Endpoint**: For DataSync agent communication

### Step 1: Create Storage Gateway VPC Endpoint

```bash
# Get VPC ID
VPC_ID=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`FileGatewayVpcId`].OutputValue' \
  --output text)

# Get security group ID (use File Gateway security group or create new)
SG_ID=$(aws cloudformation describe-stacks \
  --stack-name genomics-s3-master \
  --region ap-southeast-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`FileGatewaySecurityGroupId`].OutputValue' \
  --output text)

# Get subnet IDs in the VPC
SUBNET_IDS=$(aws ec2 describe-subnets \
  --filters "Name=vpc-id,Values=$VPC_ID" \
  --query 'Subnets[*].SubnetId' \
  --output text)

# Create Storage Gateway VPC Endpoint
aws ec2 create-vpc-endpoint \
  --vpc-id $VPC_ID \
  --vpc-endpoint-type Interface \
  --service-name com.amazonaws.ap-southeast-2.storagegateway \
  --subnet-ids $SUBNET_IDS \
  --security-group-ids $SG_ID \
  --region ap-southeast-2 \
  --private-dns-enabled

# Note the VPC Endpoint ID from output
```

### Step 2: Create S3 VPC Endpoint

```bash
# Create S3 Gateway Endpoint (free, no security group needed)
aws ec2 create-vpc-endpoint \
  --vpc-id $VPC_ID \
  --vpc-endpoint-type Gateway \
  --service-name com.amazonaws.ap-southeast-2.s3 \
  --route-table-ids $(aws ec2 describe-route-tables \
    --filters "Name=vpc-id,Values=$VPC_ID" \
    --query 'RouteTables[*].RouteTableId' \
    --output text) \
  --region ap-southeast-2

# For S3 Interface Endpoint (if needed for specific use cases)
aws ec2 create-vpc-endpoint \
  --vpc-id $VPC_ID \
  --vpc-endpoint-type Interface \
  --service-name com.amazonaws.ap-southeast-2.s3 \
  --subnet-ids $SUBNET_IDS \
  --security-group-ids $S3_ENDPOINT_SG \
  --region ap-southeast-2 \
  --private-dns-enabled
```

### Step 3: Create DataSync VPC Endpoint

```bash
# Create DataSync VPC Endpoint
aws ec2 create-vpc-endpoint \
  --vpc-id $VPC_ID \
  --vpc-endpoint-type Interface \
  --service-name com.amazonaws.ap-southeast-2.datasync \
  --subnet-ids $SUBNET_IDS \
  --security-group-ids $SG_ID \
  --region ap-southeast-2 \
  --private-dns-enabled

# Note the VPC Endpoint ID from output
```

### Step 4: Verify VPC Endpoints

```bash
# List all VPC endpoints
aws ec2 describe-vpc-endpoints \
  --filters "Name=vpc-id,Values=$VPC_ID" \
  --region ap-southeast-2 \
  --query 'VpcEndpoints[*].[VpcEndpointId,ServiceName,State,VpcEndpointType]' \
  --output table

# Verify endpoint DNS names
aws ec2 describe-vpc-endpoints \
  --filters "Name=vpc-id,Values=$VPC_ID" \
  --region ap-southeast-2 \
  --query 'VpcEndpoints[*].[VpcEndpointId,DnsEntries]' \
  --output table
```

### Step 5: Update Route Tables

Ensure route tables are configured to route traffic to VPC endpoints:

```bash
# For Gateway endpoints (S3), routes are automatically added
# For Interface endpoints, ensure DNS resolution points to endpoint IPs

# Verify route tables
aws ec2 describe-route-tables \
  --filters "Name=vpc-id,Values=$VPC_ID" \
  --region ap-southeast-2 \
  --query 'RouteTables[*].[RouteTableId,Routes]' \
  --output json
```

---

## Direct Connect Setup

### Overview

Direct Connect provides dedicated network connection between on-premises and AWS. This setup assumes Direct Connect is already configured.

### Verification Steps

1. **Verify Direct Connect Connection**:
```bash
# List Direct Connect connections
aws directconnect describe-connections \
  --region ap-southeast-2 \
  --query 'connections[*].[connectionId,connectionName,connectionState,region]' \
  --output table
```

2. **Verify Virtual Private Gateway**:
```bash
# List VPN gateways attached to VPC
aws ec2 describe-vpn-gateways \
  --filters "Name=attachment.vpc-id,Values=$VPC_ID" \
  --region ap-southeast-2 \
  --query 'VpnGateways[*].[VpnGatewayId,State]' \
  --output table
```

3. **Verify Route Propagation**:
```bash
# Check route table propagation
aws ec2 describe-route-tables \
  --filters "Name=vpc-id,Values=$VPC_ID" \
  --region ap-southeast-2 \
  --query 'RouteTables[*].[RouteTableId,PropagatingVgws]' \
  --output table
```

### Network Configuration

Ensure on-premises network can reach:
- VPC CIDR block
- VPC endpoint IP addresses
- AWS service endpoints via Direct Connect

---

## S3 File Gateway Setup (On-Premises)

### Prerequisites

1. **Hardware Requirements**:
   - VMware ESXi 6.0+ or Microsoft Hyper-V 2012 R2+
   - Minimum 4 vCPUs, 16 GB RAM
   - 150 GB cache disk (SSD recommended)
   - Network connectivity to AWS via Direct Connect

2. **Network Requirements**:
   - NFS port 2049 (TCP) open
   - SMB port 445 (TCP) open
   - HTTPS port 443 (TCP) open for activation
   - Access to Storage Gateway VPC endpoint via Direct Connect

3. **Software**:
   - Storage Gateway File Gateway OVA/AMI image

### Step 1: Download File Gateway Image

```bash
# Download from AWS Console or use AWS CLI
# Go to: https://console.aws.amazon.com/storagegateway/home
# Download File Gateway OVA for VMware or VHD for Hyper-V
```

### Step 2: Deploy File Gateway VM

#### For VMware ESXi:

1. **Import OVA**:
   - Open VMware vSphere Client
   - File → Deploy OVF Template
   - Select downloaded OVA file
   - Configure:
     - Name: `genomics-file-gateway`
     - Datastore: Select appropriate datastore
     - Network: Select network with Direct Connect access
     - Disk Format: Thick Provisioned

2. **Configure VM Settings**:
   - CPU: 4 vCPUs minimum
   - Memory: 16 GB minimum
   - Network Adapter: VMXNET3 (recommended)
   - Add cache disk: 150 GB minimum (SSD recommended)

3. **Power On VM**:
   - Power on the VM
   - Note the IP address from console

#### For Microsoft Hyper-V:

1. **Import VHD**:
   - Open Hyper-V Manager
   - Import Virtual Machine
   - Select downloaded VHD file
   - Configure network adapter

2. **Configure VM Settings**:
   - Processors: 4 vCPUs minimum
   - Memory: 16 GB minimum (Dynamic Memory disabled)
   - Network: Select network with Direct Connect access
   - Add virtual hard disk: 150 GB minimum

3. **Start VM**:
   - Start the VM
   - Note the IP address

### Step 3: Configure Network

Ensure the File Gateway VM has:
- Static IP address (recommended)
- DNS resolution to AWS endpoints
- Route to Direct Connect connection
- Access to Storage Gateway VPC endpoint

```bash
# On File Gateway VM (via console or SSH if enabled)
# Configure network settings
# Ensure DNS can resolve AWS endpoints
nslookup storagegateway.ap-southeast-2.amazonaws.com
```

### Step 4: Access File Gateway Console

1. **Get Activation Key**:
   - Access File Gateway VM console
   - Note the activation key displayed on screen
   - Or SSH to VM (if enabled) and run:
   ```bash
   sudo cat /etc/aws/activation-key
   ```

2. **Access Management Console**:
   - Open browser and navigate to: `https://<file-gateway-ip>`
   - Accept SSL certificate warning
   - Login with default credentials (check AWS documentation)

---

## S3 File Gateway Activation

### Step 1: Activate Gateway via AWS Console

1. **Navigate to Storage Gateway Console**:
   - Go to: https://console.aws.amazon.com/storagegateway/home
   - Select region: `ap-southeast-2` (Sydney)

2. **Activate Gateway**:
   - Click "Create gateway"
   - Select "File gateway"
   - Gateway name: `genomics-file-gateway`
   - Gateway timezone: Select appropriate timezone
   - Gateway region: `ap-southeast-2`
   - Activation key: Enter activation key from VM console
   - Click "Activate gateway"

3. **Note Gateway ARN**:
   - Save the Gateway ARN from the activation confirmation

### Step 2: Activate Gateway via AWS CLI

```bash
# Activate File Gateway
ACTIVATION_KEY="<activation-key-from-vm-console>"

GATEWAY_ARN=$(aws storagegateway activate-gateway \
  --gateway-name genomics-file-gateway \
  --gateway-timezone UTC \
  --gateway-region ap-southeast-2 \
  --gateway-type FILE_S3 \
  --activation-key "$ACTIVATION_KEY" \
  --region ap-southeast-2 \
  --query 'GatewayARN' \
  --output text)

echo "Gateway ARN: $GATEWAY_ARN"
```

### Step 3: Verify Gateway Status

```bash
# Check gateway status
aws storagegateway describe-gateway-information \
  --gateway-arn $GATEWAY_ARN \
  --region ap-southeast-2 \
  --query 'GatewayInfo.[GatewayARN,GatewayName,GatewayState,GatewayTimezone]' \
  --output table

# Gateway should be in "ACTIVE" state
```

### Step 4: Create NFS File Share

```bash
# Get bucket ARN (from earlier)
BUCKET_ARN="arn:aws:s3:::genomics-data-bucket-1-<account-id>"

# Get File Gateway Role ARN (from stack outputs)
FILE_GATEWAY_ROLE_ARN="arn:aws:iam::<account-id>:role/S3FG-genomics-data-bucket-1-np"

# Create NFS file share
NFS_SHARE_ARN=$(aws storagegateway create-nfs-file-share \
  --gateway-arn $GATEWAY_ARN \
  --client-list 0.0.0.0/0 \
  --location-arn $BUCKET_ARN \
  --role $FILE_GATEWAY_ROLE_ARN \
  --default-storage-class INTELLIGENT_TIERING \
  --file-share-name genomics-nfs-share \
  --region ap-southeast-2 \
  --query 'FileShareARN' \
  --output text)

echo "NFS File Share ARN: $NFS_SHARE_ARN"
```

**Note**: For production, restrict `--client-list` to specific IP ranges:
```bash
--client-list "10.0.0.0/16,192.168.1.0/24"
```

### Step 5: Create SMB File Share

```bash
# Create SMB file share
SMB_SHARE_ARN=$(aws storagegateway create-smb-file-share \
  --gateway-arn $GATEWAY_ARN \
  --location-arn $BUCKET_ARN \
  --role $FILE_GATEWAY_ROLE_ARN \
  --default-storage-class INTELLIGENT_TIERING \
  --file-share-name genomics-smb-share \
  --region ap-southeast-2 \
  --query 'FileShareARN' \
  --output text)

echo "SMB File Share ARN: $SMB_SHARE_ARN"
```

**Note**: For SMB, you may need to configure Active Directory or enable guest access:
```bash
# Enable guest access (for testing)
aws storagegateway update-smb-file-share \
  --file-share-arn $SMB_SHARE_ARN \
  --guest-access ALLOWED \
  --region ap-southeast-2
```

### Step 6: Verify File Shares

```bash
# List all file shares
aws storagegateway list-file-shares \
  --gateway-arn $GATEWAY_ARN \
  --region ap-southeast-2 \
  --query 'FileShareInfoList[*].[FileShareARN,FileShareType,FileShareStatus]' \
  --output table

# Get NFS file share details
aws storagegateway describe-nfs-file-shares \
  --file-share-arn $NFS_SHARE_ARN \
  --region ap-southeast-2 \
  --query 'NFSFileShareInfoList[0].[FileShareARN,FileShareStatus,LocationARN]' \
  --output table

# Get SMB file share details
aws storagegateway describe-smb-file-shares \
  --file-share-arn $SMB_SHARE_ARN \
  --region ap-southeast-2 \
  --query 'SMBFileShareInfoList[0].[FileShareARN,FileShareStatus,LocationARN]' \
  --output table
```

---

## AWS DataSync Agent Setup (On-Premises)

### Prerequisites

1. **Hardware Requirements**:
   - VMware ESXi 6.0+ or Microsoft Hyper-V 2012 R2+
   - Minimum 4 vCPUs, 16 GB RAM
   - 80 GB disk space
   - Network connectivity to AWS via Direct Connect

2. **Network Requirements**:
   - HTTPS port 443 (TCP) open
   - Access to DataSync VPC endpoint via Direct Connect
   - Access to S3 VPC endpoint via Direct Connect

3. **Software**:
   - DataSync Agent OVA/AMI image

### Step 1: Download DataSync Agent

```bash
# Download from AWS Console
# Go to: https://console.aws.amazon.com/datasync/home
# Click "Create agent"
# Download OVA for VMware or VHD for Hyper-V
```

### Step 2: Deploy DataSync Agent VM

#### For VMware ESXi:

1. **Import OVA**:
   - Open VMware vSphere Client
   - File → Deploy OVF Template
   - Select downloaded DataSync Agent OVA
   - Configure:
     - Name: `genomics-datasync-agent`
     - Datastore: Select appropriate datastore
     - Network: Select network with Direct Connect access

2. **Configure VM Settings**:
   - CPU: 4 vCPUs minimum
   - Memory: 16 GB minimum
   - Network Adapter: VMXNET3 (recommended)

3. **Power On VM**:
   - Power on the VM
   - Note the IP address from console

#### For Microsoft Hyper-V:

1. **Import VHD**:
   - Open Hyper-V Manager
   - Import Virtual Machine
   - Select downloaded DataSync Agent VHD

2. **Configure VM Settings**:
   - Processors: 4 vCPUs minimum
   - Memory: 16 GB minimum
   - Network: Select network with Direct Connect access

3. **Start VM**:
   - Start the VM
   - Note the IP address

### Step 3: Configure Network

Ensure the DataSync Agent has:
- Static IP address (recommended)
- DNS resolution to AWS endpoints
- Route to Direct Connect connection
- Access to DataSync and S3 VPC endpoints

```bash
# On DataSync Agent VM (via console)
# Configure network settings
# Ensure DNS can resolve AWS endpoints
nslookup datasync.ap-southeast-2.amazonaws.com
nslookup s3.ap-southeast-2.amazonaws.com
```

---

## AWS DataSync Agent Activation

### Step 1: Activate Agent via AWS Console

1. **Navigate to DataSync Console**:
   - Go to: https://console.aws.amazon.com/datasync/home
   - Select region: `ap-southeast-2` (Sydney)

2. **Create Agent**:
   - Click "Create agent"
   - Agent name: `genomics-datasync-agent`
   - Agent IP address: Enter IP address of DataSync Agent VM
   - VPC endpoint: Select DataSync VPC endpoint (if using)
   - Click "Create agent"

3. **Note Agent ARN**:
   - Save the Agent ARN from the creation confirmation

### Step 2: Activate Agent via AWS CLI

```bash
# Create DataSync Agent
AGENT_IP="<datasync-agent-ip-address>"
AGENT_NAME="genomics-datasync-agent"

# Get VPC endpoint ID (if using)
VPC_ENDPOINT_ID=$(aws ec2 describe-vpc-endpoints \
  --filters "Name=service-name,Values=com.amazonaws.ap-southeast-2.datasync" \
  --query 'VpcEndpoints[0].VpcEndpointId' \
  --output text \
  --region ap-southeast-2)

# Create agent
AGENT_ARN=$(aws datasync create-agent \
  --agent-name $AGENT_NAME \
  --activation-key <activation-key-if-required> \
  --endpoint-options VpcEndpointId=$VPC_ENDPOINT_ID \
  --region ap-southeast-2 \
  --query 'AgentArn' \
  --output text)

echo "Agent ARN: $AGENT_ARN"
```

**Note**: For on-premises agents, you typically don't need an activation key. The agent is activated by IP address.

### Step 3: Verify Agent Status

```bash
# Check agent status
aws datasync describe-agent \
  --agent-arn $AGENT_ARN \
  --region ap-southeast-2 \
  --query 'Agent.[AgentArn,Name,Status,EndpointType]' \
  --output table

# Agent should be in "ONLINE" status
```

### Step 4: Create Location for On-Premises NFS Source

```bash
# Create NFS location (on-premises NFS server)
NFS_LOCATION_ARN=$(aws datasync create-location-nfs \
  --subdirectory /export/genomics \
  --server-hostname <nfs-server-hostname-or-ip> \
  --on-prem-config AgentArns=[$AGENT_ARN] \
  --region ap-southeast-2 \
  --query 'LocationArn' \
  --output text)

echo "NFS Location ARN: $NFS_LOCATION_ARN"
```

### Step 5: Create Location for On-Premises SMB Source

```bash
# Create SMB location (on-premises SMB server)
# Note: Requires Active Directory or SMB credentials
SMB_LOCATION_ARN=$(aws datasync create-location-smb \
  --subdirectory /genomics \
  --server-hostname <smb-server-hostname-or-ip> \
  --user <smb-username> \
  --password <smb-password> \
  --domain <domain-name> \
  --agent-arns [$AGENT_ARN] \
  --region ap-southeast-2 \
  --query 'LocationArn' \
  --output text)

echo "SMB Location ARN: $SMB_LOCATION_ARN"
```

### Step 6: Create Location for S3 Target

```bash
# Get bucket ARN
BUCKET_ARN="arn:aws:s3:::genomics-data-bucket-1-<account-id>"

# Create S3 location
S3_LOCATION_ARN=$(aws datasync create-location-s3 \
  --s3-bucket-arn $BUCKET_ARN \
  --s3-config BucketAccessRoleArn=$FILE_GATEWAY_ROLE_ARN \
  --subdirectory /datasync \
  --region ap-southeast-2 \
  --query 'LocationArn' \
  --output text)

echo "S3 Location ARN: $S3_LOCATION_ARN"
```

### Step 7: Create DataSync Task (NFS to S3)

```bash
# Create task for NFS to S3 transfer
NFS_TASK_ARN=$(aws datasync create-task \
  --source-location-arn $NFS_LOCATION_ARN \
  --destination-location-arn $S3_LOCATION_ARN \
  --name genomics-nfs-to-s3 \
  --options VerifyMode=POINT_IN_TIME_CONSISTENT,Atime=BEST_EFFORT,Mtime=PRESERVE,Uid=NONE,Gid=NONE,PreserveDeletedFiles=REMOVE,PreserveDevices=NONE,PosixPermissions=NONE,BytesPerSecond=-1,TaskQueueing=ENABLED,LogLevel=TRANSFER \
  --region ap-southeast-2 \
  --query 'TaskArn' \
  --output text)

echo "NFS Task ARN: $NFS_TASK_ARN"
```

### Step 8: Create DataSync Task (SMB to S3)

```bash
# Create task for SMB to S3 transfer
SMB_TASK_ARN=$(aws datasync create-task \
  --source-location-arn $SMB_LOCATION_ARN \
  --destination-location-arn $S3_LOCATION_ARN \
  --name genomics-smb-to-s3 \
  --options VerifyMode=POINT_IN_TIME_CONSISTENT,Atime=BEST_EFFORT,Mtime=PRESERVE,PreserveDeletedFiles=REMOVE,PreserveDevices=NONE,PosixPermissions=NONE,BytesPerSecond=-1,TaskQueueing=ENABLED,LogLevel=TRANSFER \
  --region ap-southeast-2 \
  --query 'TaskArn' \
  --output text)

echo "SMB Task ARN: $SMB_TASK_ARN"
```

### Step 9: Verify Tasks

```bash
# List all tasks
aws datasync list-tasks \
  --region ap-southeast-2 \
  --query 'Tasks[*].[TaskArn,Name,Status]' \
  --output table

# Get task details
aws datasync describe-task \
  --task-arn $NFS_TASK_ARN \
  --region ap-southeast-2 \
  --query 'Task.[TaskArn,Name,Status,SourceLocationArn,DestinationLocationArn]' \
  --output table
```

---

## Testing Procedures

### Testing S3 File Gateway - NFS

#### Test 1: Mount NFS Share

```bash
# On Linux client
# Create mount point
sudo mkdir -p /mnt/genomics-nfs

# Get File Gateway IP (from gateway VM)
GATEWAY_IP="<file-gateway-vm-ip>"

# Mount NFS share
sudo mount -t nfs $GATEWAY_IP:/genomics-nfs-share /mnt/genomics-nfs

# Verify mount
df -h | grep genomics-nfs
mount | grep genomics-nfs
```

#### Test 2: Write Operations

```bash
# Test file creation
echo "Test file from NFS" > /mnt/genomics-nfs/test-nfs-write.txt

# Test directory creation
mkdir -p /mnt/genomics-nfs/test-directory

# Test large file write
dd if=/dev/zero of=/mnt/genomics-nfs/large-file.bin bs=1M count=100

# Verify files
ls -lh /mnt/genomics-nfs/
```

#### Test 3: Read Operations

```bash
# Read test file
cat /mnt/genomics-nfs/test-nfs-write.txt

# List files
ls -la /mnt/genomics-nfs/

# Verify in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/ --recursive
```

#### Test 4: Concurrent Access

```bash
# Test from multiple clients simultaneously
# Client 1:
echo "Client 1" > /mnt/genomics-nfs/client1.txt

# Client 2:
echo "Client 2" > /mnt/genomics-nfs/client2.txt

# Verify both files exist
ls -l /mnt/genomics-nfs/client*.txt
```

#### Test 5: Performance Testing

```bash
# Test write performance
time dd if=/dev/zero of=/mnt/genomics-nfs/perf-test.bin bs=1M count=1000

# Test read performance
time dd if=/mnt/genomics-nfs/perf-test.bin of=/dev/null bs=1M

# Test with different block sizes
for bs in 1K 4K 64K 1M; do
  echo "Testing block size: $bs"
  time dd if=/dev/zero of=/mnt/genomics-nfs/test-$bs.bin bs=$bs count=1000
done
```

#### Test 6: Verify S3 Objects

```bash
# Check objects in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/ --recursive

# Verify object metadata
aws s3api head-object \
  --bucket genomics-data-bucket-1-<account-id> \
  --key test-nfs-write.txt

# Check storage class
aws s3api list-objects-v2 \
  --bucket genomics-data-bucket-1-<account-id> \
  --query 'Contents[*].[Key,StorageClass]' \
  --output table
```

### Testing S3 File Gateway - SMB

#### Test 1: Mount SMB Share (Linux)

```bash
# Install SMB client (if not installed)
sudo yum install cifs-utils  # RHEL/CentOS
sudo apt-get install cifs-utils  # Ubuntu/Debian

# Create mount point
sudo mkdir -p /mnt/genomics-smb

# Mount SMB share
sudo mount -t cifs //$GATEWAY_IP/genomics-smb-share /mnt/genomics-smb \
  -o username=guest,password=,domain=WORKGROUP

# Verify mount
df -h | grep genomics-smb
```

#### Test 2: Mount SMB Share (Windows)

```powershell
# Map network drive
net use Z: \\<file-gateway-ip>\genomics-smb-share /user:guest

# Or use File Explorer
# \\<file-gateway-ip>\genomics-smb-share
```

#### Test 3: Write Operations

```bash
# Linux
echo "Test file from SMB" > /mnt/genomics-smb/test-smb-write.txt
mkdir -p /mnt/genomics-smb/test-directory

# Windows (PowerShell)
New-Item -Path "Z:\test-smb-write.txt" -ItemType File -Value "Test file from SMB"
New-Item -Path "Z:\test-directory" -ItemType Directory
```

#### Test 4: Read Operations

```bash
# Linux
cat /mnt/genomics-smb/test-smb-write.txt
ls -la /mnt/genomics-smb/

# Windows (PowerShell)
Get-Content Z:\test-smb-write.txt
Get-ChildItem Z:\
```

#### Test 5: Verify S3 Objects

```bash
# Check objects in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/ --recursive

# Verify SMB files are in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/ | grep test-smb
```

### Testing AWS DataSync - NFS to S3

#### Test 1: Prepare NFS Source

```bash
# On NFS server, create test data
mkdir -p /export/genomics/test-data
echo "Test file 1" > /export/genomics/test-data/file1.txt
echo "Test file 2" > /export/genomics/test-data/file2.txt
dd if=/dev/zero of=/export/genomics/test-data/large-file.bin bs=1M count=500

# Verify NFS export
showmount -e <nfs-server-ip>
```

#### Test 2: Start DataSync Task

```bash
# Start NFS to S3 task
EXECUTION_ARN=$(aws datasync start-task-execution \
  --task-arn $NFS_TASK_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecutionArn' \
  --output text)

echo "Task Execution ARN: $EXECUTION_ARN"
```

#### Test 3: Monitor Task Execution

```bash
# Check task status
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecution.[Status,Result]' \
  --output table

# Get detailed status
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --output json
```

#### Test 4: Verify Data in S3

```bash
# Check transferred files
aws s3 ls s3://genomics-data-bucket-1-<account-id>/datasync/ --recursive

# Verify file contents
aws s3 cp s3://genomics-data-bucket-1-<account-id>/datasync/test-data/file1.txt - | cat

# Compare file sizes
aws s3 ls s3://genomics-data-bucket-1-<account-id>/datasync/test-data/ --human-readable
```

#### Test 5: Test Incremental Sync

```bash
# Modify source file
echo "Modified content" > /export/genomics/test-data/file1.txt

# Add new file
echo "New file" > /export/genomics/test-data/file3.txt

# Run sync again
EXECUTION_ARN=$(aws datasync start-task-execution \
  --task-arn $NFS_TASK_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecutionArn' \
  --output text)

# Wait for completion and verify
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecution.Status' \
  --output text
```

### Testing AWS DataSync - SMB to S3

#### Test 1: Prepare SMB Source

```bash
# On SMB server, create test data
mkdir -p /genomics/test-data
echo "Test file 1" > /genomics/test-data/file1.txt
echo "Test file 2" > /genomics/test-data/file2.txt

# Ensure SMB share is accessible
smbclient //<smb-server>/genomics -U <username>
```

#### Test 2: Start DataSync Task

```bash
# Start SMB to S3 task
EXECUTION_ARN=$(aws datasync start-task-execution \
  --task-arn $SMB_TASK_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecutionArn' \
  --output text)

echo "Task Execution ARN: $EXECUTION_ARN"
```

#### Test 3: Monitor and Verify

```bash
# Monitor task
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecution.[Status,Result]' \
  --output table

# Verify in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/datasync/ --recursive
```

### Testing DataSync - S3 to On-Premises (Reverse)

#### Test 1: Create S3 to NFS Task

```bash
# Create reverse task (S3 to NFS)
REVERSE_TASK_ARN=$(aws datasync create-task \
  --source-location-arn $S3_LOCATION_ARN \
  --destination-location-arn $NFS_LOCATION_ARN \
  --name genomics-s3-to-nfs \
  --options VerifyMode=POINT_IN_TIME_CONSISTENT,Atime=BEST_EFFORT,Mtime=PRESERVE,Uid=NONE,Gid=NONE,PreserveDeletedFiles=REMOVE,PreserveDevices=NONE,PosixPermissions=NONE,BytesPerSecond=-1,TaskQueueing=ENABLED,LogLevel=TRANSFER \
  --region ap-southeast-2 \
  --query 'TaskArn' \
  --output text)

echo "Reverse Task ARN: $REVERSE_TASK_ARN"
```

#### Test 2: Upload Test Data to S3

```bash
# Upload test files to S3
aws s3 cp test-file.txt s3://genomics-data-bucket-1-<account-id>/datasync/reverse-test/
aws s3 sync ./test-directory/ s3://genomics-data-bucket-1-<account-id>/datasync/reverse-test/
```

#### Test 3: Execute Reverse Sync

```bash
# Start reverse sync
EXECUTION_ARN=$(aws datasync start-task-execution \
  --task-arn $REVERSE_TASK_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecutionArn' \
  --output text)

# Monitor and verify
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2
```

#### Test 4: Verify on NFS Server

```bash
# Check files on NFS server
ls -la /export/genomics/datasync/reverse-test/
cat /export/genomics/datasync/reverse-test/test-file.txt
```

### Comprehensive Test Scenarios

#### Scenario 1: End-to-End File Gateway NFS Workflow

```bash
# 1. Mount NFS share
sudo mount -t nfs $GATEWAY_IP:/genomics-nfs-share /mnt/genomics-nfs

# 2. Create test directory structure
mkdir -p /mnt/genomics-nfs/project1/{raw,processed,results}
mkdir -p /mnt/genomics-nfs/project2/{raw,processed,results}

# 3. Upload test files
for i in {1..10}; do
  echo "Test file $i" > /mnt/genomics-nfs/project1/raw/file$i.fastq
done

# 4. Process files (simulate)
cp /mnt/genomics-nfs/project1/raw/*.fastq /mnt/genomics-nfs/project1/processed/

# 5. Generate results
echo "Analysis results" > /mnt/genomics-nfs/project1/results/analysis.txt

# 6. Verify in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/project1/ --recursive

# 7. Verify replication (if enabled)
aws s3 ls s3://genomics-data-bucket-1-replica-<account-id>/project1/ --recursive
```

#### Scenario 2: End-to-End File Gateway SMB Workflow

```bash
# 1. Mount SMB share (Linux)
sudo mount -t cifs //$GATEWAY_IP/genomics-smb-share /mnt/genomics-smb \
  -o username=guest,password=

# 2. Create test data
mkdir -p /mnt/genomics-smb/project1
echo "SMB test data" > /mnt/genomics-smb/project1/data.txt

# 3. Access from Windows
# Map drive: \\<gateway-ip>\genomics-smb-share
# Copy files, verify access

# 4. Verify in S3
aws s3 ls s3://genomics-data-bucket-1-<account-id>/project1/ --recursive
```

#### Scenario 3: DataSync Bulk Migration

```bash
# 1. Prepare large dataset on NFS
mkdir -p /export/genomics/migration
# Copy large dataset to /export/genomics/migration/

# 2. Create migration task
MIGRATION_TASK_ARN=$(aws datasync create-task \
  --source-location-arn $NFS_LOCATION_ARN \
  --destination-location-arn $S3_LOCATION_ARN \
  --name genomics-bulk-migration \
  --options VerifyMode=POINT_IN_TIME_CONSISTENT,BytesPerSecond=-1 \
  --region ap-southeast-2 \
  --query 'TaskArn' \
  --output text)

# 3. Start migration
EXECUTION_ARN=$(aws datasync start-task-execution \
  --task-arn $MIGRATION_TASK_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecutionArn' \
  --output text)

# 4. Monitor progress
watch -n 5 "aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecution.[Status,Result.BytesTransferred,Result.FilesTransferred]' \
  --output table"

# 5. Verify completion
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2
```

---

## Troubleshooting

### File Gateway Issues

#### Issue 1: Gateway Won't Activate

**Symptoms**: Activation fails or gateway remains in "OFFLINE" state

**Solutions**:
```bash
# 1. Verify network connectivity
ping <file-gateway-ip>
telnet <file-gateway-ip> 443

# 2. Check VPC endpoint status
aws ec2 describe-vpc-endpoints \
  --filters "Name=service-name,Values=com.amazonaws.ap-southeast-2.storagegateway" \
  --region ap-southeast-2 \
  --query 'VpcEndpoints[*].[VpcEndpointId,State]' \
  --output table

# 3. Verify security group rules
aws ec2 describe-security-groups \
  --group-ids $SG_ID \
  --region ap-southeast-2 \
  --query 'SecurityGroups[0].IpPermissions' \
  --output json

# 4. Check gateway logs
# Access File Gateway VM console and check logs
```

#### Issue 2: Cannot Mount NFS Share

**Symptoms**: Mount command fails or times out

**Solutions**:
```bash
# 1. Verify file share status
aws storagegateway describe-nfs-file-shares \
  --file-share-arn $NFS_SHARE_ARN \
  --region ap-southeast-2 \
  --query 'NFSFileShareInfoList[0].FileShareStatus' \
  --output text

# 2. Check client IP is in allowed list
aws storagegateway describe-nfs-file-shares \
  --file-share-arn $NFS_SHARE_ARN \
  --region ap-southeast-2 \
  --query 'NFSFileShareInfoList[0].ClientList' \
  --output text

# 3. Verify network connectivity
ping <file-gateway-ip>
telnet <file-gateway-ip> 2049

# 4. Check firewall rules
# Ensure port 2049 is open from client to gateway
```

#### Issue 3: SMB Share Access Denied

**Symptoms**: Cannot access SMB share or authentication fails

**Solutions**:
```bash
# 1. Check SMB share status
aws storagegateway describe-smb-file-shares \
  --file-share-arn $SMB_SHARE_ARN \
  --region ap-southeast-2 \
  --query 'SMBFileShareInfoList[0].[FileShareStatus,GuestAccess]' \
  --output table

# 2. Enable guest access (if needed)
aws storagegateway update-smb-file-share \
  --file-share-arn $SMB_SHARE_ARN \
  --guest-access ALLOWED \
  --region ap-southeast-2

# 3. Verify Active Directory configuration (if using)
aws storagegateway describe-smb-file-shares \
  --file-share-arn $SMB_SHARE_ARN \
  --region ap-southeast-2 \
  --query 'SMBFileShareInfoList[0].Authentication' \
  --output text
```

#### Issue 4: Slow Performance

**Symptoms**: File operations are slow

**Solutions**:
```bash
# 1. Check gateway metrics
aws cloudwatch get-metric-statistics \
  --namespace AWS/StorageGateway \
  --metric-name CacheHitPercent \
  --dimensions Name=GatewayId,Value=<gateway-id> \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 3600 \
  --statistics Average \
  --region ap-southeast-2

# 2. Verify cache disk size and type
# Check File Gateway VM configuration

# 3. Check network bandwidth
# Verify Direct Connect utilization

# 4. Review CloudWatch metrics for bottlenecks
```

### DataSync Issues

#### Issue 1: Agent Offline

**Symptoms**: Agent shows as "OFFLINE" in console

**Solutions**:
```bash
# 1. Verify agent status
aws datasync describe-agent \
  --agent-arn $AGENT_ARN \
  --region ap-southeast-2 \
  --query 'Agent.Status' \
  --output text

# 2. Check network connectivity
ping <datasync-agent-ip>
telnet <datasync-agent-ip> 443

# 3. Verify VPC endpoint
aws ec2 describe-vpc-endpoints \
  --filters "Name=service-name,Values=com.amazonaws.ap-southeast-2.datasync" \
  --region ap-southeast-2

# 4. Check agent logs (on agent VM)
# Access DataSync Agent console
```

#### Issue 2: Task Execution Fails

**Symptoms**: Task fails with errors

**Solutions**:
```bash
# 1. Get detailed error information
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecution.[Status,Result.ErrorCode,Result.ErrorDetail]' \
  --output table

# 2. Check source location accessibility
# Verify NFS/SMB server is accessible from agent

# 3. Verify destination permissions
aws iam get-role-policy \
  --role-name <file-gateway-role-name> \
  --policy-name <policy-name>

# 4. Check task logs
aws datasync describe-task-execution \
  --task-execution-arn $EXECUTION_ARN \
  --region ap-southeast-2 \
  --query 'TaskExecution.Options.LogLevel' \
  --output text
```

#### Issue 3: Slow Transfer Speed

**Symptoms**: DataSync transfers are slower than expected

**Solutions**:
```bash
# 1. Check task options
aws datasync describe-task \
  --task-arn $TASK_ARN \
  --region ap-southeast-2 \
  --query 'Task.Options.BytesPerSecond' \
  --output text

# 2. Remove bandwidth limit (if set)
aws datasync update-task \
  --task-arn $TASK_ARN \
  --options BytesPerSecond=-1 \
  --region ap-southeast-2

# 3. Verify network bandwidth
# Check Direct Connect utilization

# 4. Check source and destination performance
# Verify NFS/SMB server performance
# Verify S3 bucket performance
```

### VPC Endpoint Issues

#### Issue 1: Endpoint Not Accessible

**Symptoms**: Cannot reach AWS services via VPC endpoint

**Solutions**:
```bash
# 1. Verify endpoint status
aws ec2 describe-vpc-endpoints \
  --vpc-endpoint-ids <endpoint-id> \
  --region ap-southeast-2 \
  --query 'VpcEndpoints[0].[VpcEndpointId,State,DnsEntries]' \
  --output table

# 2. Check route tables
aws ec2 describe-route-tables \
  --filters "Name=vpc-id,Values=$VPC_ID" \
  --region ap-southeast-2 \
  --query 'RouteTables[*].[RouteTableId,Routes]' \
  --output json

# 3. Verify DNS resolution
nslookup storagegateway.ap-southeast-2.amazonaws.com
nslookup datasync.ap-southeast-2.amazonaws.com

# 4. Check security group rules
aws ec2 describe-security-groups \
  --group-ids <security-group-id> \
  --region ap-southeast-2
```

#### Issue 2: DNS Resolution Issues

**Symptoms**: Services resolve to public IPs instead of endpoint IPs

**Solutions**:
```bash
# 1. Verify private DNS is enabled
aws ec2 describe-vpc-endpoints \
  --vpc-endpoint-ids <endpoint-id> \
  --region ap-southeast-2 \
  --query 'VpcEndpoints[0].PrivateDnsEnabled' \
  --output text

# 2. Enable private DNS (if not enabled)
aws ec2 modify-vpc-endpoint \
  --vpc-endpoint-id <endpoint-id> \
  --private-dns-enabled \
  --region ap-southeast-2

# 3. Verify DNS resolver configuration
# Check /etc/resolv.conf on on-premises systems
```

### Direct Connect Issues

#### Issue 1: Connectivity Problems

**Symptoms**: Cannot reach AWS resources

**Solutions**:
```bash
# 1. Verify Direct Connect status
aws directconnect describe-connections \
  --region ap-southeast-2 \
  --query 'connections[*].[connectionId,connectionName,connectionState]' \
  --output table

# 2. Check virtual interfaces
aws directconnect describe-virtual-interfaces \
  --region ap-southeast-2 \
  --query 'virtualInterfaces[*].[virtualInterfaceId,virtualInterfaceState]' \
  --output table

# 3. Verify BGP status
aws directconnect describe-virtual-interfaces \
  --region ap-southeast-2 \
  --query 'virtualInterfaces[*].[virtualInterfaceId,bgpPeers]' \
  --output json

# 4. Test connectivity
ping <aws-resource-ip>
traceroute <aws-resource-ip>
```

---

## Monitoring and Maintenance

### CloudWatch Monitoring

#### File Gateway Metrics

```bash
# Cache hit percentage
aws cloudwatch get-metric-statistics \
  --namespace AWS/StorageGateway \
  --metric-name CacheHitPercent \
  --dimensions Name=GatewayId,Value=<gateway-id> \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Average \
  --region ap-southeast-2

# Bytes uploaded
aws cloudwatch get-metric-statistics \
  --namespace AWS/StorageGateway \
  --metric-name BytesUploaded \
  --dimensions Name=GatewayId,Value=<gateway-id> \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Sum \
  --region ap-southeast-2
```

#### DataSync Metrics

```bash
# Bytes transferred
aws cloudwatch get-metric-statistics \
  --namespace AWS/DataSync \
  --metric-name BytesTransferred \
  --dimensions Name=TaskArn,Value=$TASK_ARN \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Sum \
  --region ap-southeast-2

# Files transferred
aws cloudwatch get-metric-statistics \
  --namespace AWS/DataSync \
  --metric-name FilesTransferred \
  --dimensions Name=TaskArn,Value=$TASK_ARN \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Sum \
  --region ap-southeast-2
```

### Regular Maintenance Tasks

#### Weekly Tasks

1. **Review CloudWatch Alarms**:
```bash
aws cloudwatch describe-alarms \
  --alarm-name-prefix genomics \
  --region ap-southeast-2 \
  --query 'Alarms[*].[AlarmName,StateValue]' \
  --output table
```

2. **Check File Gateway Health**:
```bash
aws storagegateway describe-gateway-information \
  --gateway-arn $GATEWAY_ARN \
  --region ap-southeast-2 \
  --query 'GatewayInfo.[GatewayName,GatewayState]' \
  --output table
```

3. **Verify DataSync Agent Status**:
```bash
aws datasync describe-agent \
  --agent-arn $AGENT_ARN \
  --region ap-southeast-2 \
  --query 'Agent.[Name,Status]' \
  --output table
```

#### Monthly Tasks

1. **Review S3 Storage Usage**:
```bash
aws s3 ls s3://genomics-data-bucket-1-<account-id>/ --recursive --summarize
```

2. **Check Lifecycle Transitions**:
```bash
aws s3api list-objects-v2 \
  --bucket genomics-data-bucket-1-<account-id> \
  --query 'Contents[*].StorageClass' \
  --output text | sort | uniq -c
```

3. **Review Costs**:
   - Check AWS Cost Explorer for File Gateway, DataSync, and S3 costs
   - Review Direct Connect data transfer costs

### Backup and Recovery

#### Backup File Gateway Configuration

```bash
# Export file share configurations
aws storagegateway describe-nfs-file-shares \
  --gateway-arn $GATEWAY_ARN \
  --region ap-southeast-2 > file-gateway-config.json

aws storagegateway describe-smb-file-shares \
  --gateway-arn $GATEWAY_ARN \
  --region ap-southeast-2 >> file-gateway-config.json
```

#### Backup DataSync Configuration

```bash
# Export task configurations
aws datasync describe-task \
  --task-arn $TASK_ARN \
  --region ap-southeast-2 > datasync-task-config.json

# Export location configurations
aws datasync describe-location-nfs \
  --location-arn $NFS_LOCATION_ARN \
  --region ap-southeast-2 > datasync-location-config.json
```

---

## Appendix

### A. Useful Commands Reference

#### File Gateway Commands

```bash
# List all gateways
aws storagegateway list-gateways --region ap-southeast-2

# Get gateway information
aws storagegateway describe-gateway-information \
  --gateway-arn $GATEWAY_ARN --region ap-southeast-2

# List file shares
aws storagegateway list-file-shares \
  --gateway-arn $GATEWAY_ARN --region ap-southeast-2

# Update file share
aws storagegateway update-nfs-file-share \
  --file-share-arn $NFS_SHARE_ARN \
  --client-list "10.0.0.0/16" \
  --region ap-southeast-2
```

#### DataSync Commands

```bash
# List all agents
aws datasync list-agents --region ap-southeast-2

# List all tasks
aws datasync list-tasks --region ap-southeast-2

# List task executions
aws datasync list-task-executions \
  --task-arn $TASK_ARN --region ap-southeast-2

# Cancel task execution
aws datasync cancel-task-execution \
  --task-execution-arn $EXECUTION_ARN --region ap-southeast-2
```

### B. Network Ports Reference

| Service | Port | Protocol | Purpose |
|---------|------|---------|---------|
| NFS | 2049 | TCP | File Gateway NFS share |
| SMB | 445 | TCP | File Gateway SMB share |
| HTTPS | 443 | TCP | Gateway activation, API calls |
| SSH | 22 | TCP | Management access |
| DataSync | 443 | TCP | Agent communication |

### C. IAM Role Permissions

#### File Gateway Role

Required permissions:
- `s3:GetObject`
- `s3:PutObject`
- `s3:DeleteObject`
- `s3:ListBucket`
- `s3:GetBucketLocation`

#### DataSync Role

Required permissions:
- `s3:GetObject`
- `s3:PutObject`
- `s3:DeleteObject`
- `s3:ListBucket`
- `s3:GetBucketLocation`
- `s3:GetObjectVersion`
- `s3:PutObjectAcl`
- `s3:GetObjectAcl`

### D. Contact and Support

- **AWS Support**: https://console.aws.amazon.com/support
- **Storage Gateway Documentation**: https://docs.aws.amazon.com/storagegateway/
- **DataSync Documentation**: https://docs.aws.amazon.com/datasync/
- **CloudFormation Documentation**: https://docs.aws.amazon.com/cloudformation/

---

**Document Information**

- **Document Version**: 1.0  
- **Created By**: Anurag Vaidhya  
- **Last Updated**: 2024  
- **Purpose**: Comprehensive guide for Genomics S3 Infrastructure setup, including File Gateway and DataSync configuration for on-premises environments

---

**Acknowledgments**

This documentation was created to provide a complete reference for setting up and managing the Genomics S3 Infrastructure with on-premises File Gateway and DataSync agents. It includes detailed procedures for deployment, configuration, testing, and troubleshooting.

For questions or updates to this documentation, please contact: Anurag Vaidhya

