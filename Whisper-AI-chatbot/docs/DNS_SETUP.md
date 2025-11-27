# DNS and Certificate Setup for heywhisper.ai

This guide explains the complete DNS and HTTPS setup for the Whisper AI application using the `heywhisper.ai` domain.

## 🚀 **Automated Setup Overview**

The Terraform configuration automatically:

1. **Finds Route53 Hosted Zone** for `heywhisper.ai`
2. **Creates ACM Certificate** for `app.heywhisper.ai` (with wildcard `*.heywhisper.ai`)
3. **Validates Certificate** using DNS validation
4. **Creates DNS A Record** pointing `app.heywhisper.ai` to the ALB
5. **Configures HTTPS** with automatic HTTP→HTTPS redirect

## 📋 **Prerequisites**

### Required:
- **Route53 Hosted Zone** for `heywhisper.ai` must exist in your AWS account
- **Domain Ownership** of `heywhisper.ai` verified in Route53
- **Proper AWS Permissions** for Route53, ACM, and ELB operations

### Check Hosted Zone:
```bash
aws route53 list-hosted-zones --query 'HostedZones[?Name==`heywhisper.ai.`]'
```

## 🔧 **Configuration**

### Default Configuration (terraform.tfvars):
```hcl
# HTTPS Configuration (enabled by default)
enable_https    = true
domain_name     = "heywhisper.ai"
subdomain       = "app"           # Creates app.heywhisper.ai
certificate_arn = ""              # Auto-create certificate
```

### Custom Subdomain:
```hcl
subdomain = "dev"     # Creates dev.heywhisper.ai
subdomain = "api"     # Creates api.heywhisper.ai
subdomain = ""        # Uses heywhisper.ai directly
```

## 🏗️ **Infrastructure Created**

### 1. **ACM Certificate**
- **Primary Domain**: `app.heywhisper.ai`
- **Subject Alternative Names**: 
  - `*.heywhisper.ai` (wildcard)
  - `heywhisper.ai` (root domain)
- **Validation**: DNS validation (automatic)
- **Renewal**: Automatic by AWS

### 2. **Route53 DNS Records**
- **A Record**: `app.heywhisper.ai` → ALB DNS name (alias)
- **Validation Records**: Automatic CNAME records for certificate validation

### 3. **Load Balancer Configuration**
- **HTTPS Listener**: Port 443 with ACM certificate
- **HTTP Listener**: Port 80 with redirect to HTTPS
- **Security Groups**: Allow ports 80 and 443

## 🚀 **Deployment Process**

### Step 1: Verify Prerequisites
```bash
# Check if heywhisper.ai hosted zone exists
aws route53 list-hosted-zones --query 'HostedZones[?Name==`heywhisper.ai.`].Id'

# Verify domain ownership
dig NS heywhisper.ai
```

### Step 2: Deploy Infrastructure
```bash
cd infra
terraform init
terraform plan
terraform apply
```

### Step 3: Verify Deployment
```bash
# Check certificate status
aws acm list-certificates --query 'CertificateSummaryList[?DomainName==`app.heywhisper.ai`]'

# Test DNS resolution
dig app.heywhisper.ai

# Test HTTPS
curl -I https://app.heywhisper.ai
```

## 📊 **Deployment Timeline**

| Step | Duration | Description |
|------|----------|-------------|
| Certificate Request | 1-2 minutes | ACM certificate creation |
| DNS Validation | 5-10 minutes | DNS propagation and validation |
| ALB Configuration | 2-3 minutes | Load balancer setup |
| **Total** | **8-15 minutes** | Complete HTTPS setup |

## 🔍 **Verification Commands**

### Certificate Status:
```bash
# Check certificate validation
aws acm describe-certificate --certificate-arn $(terraform output -raw certificate_arn)

# List validation records
aws route53 list-resource-record-sets --hosted-zone-id $(terraform output -raw route53_zone_id) --query 'ResourceRecordSets[?Type==`CNAME`]'
```

### DNS Resolution:
```bash
# Test A record
dig A app.heywhisper.ai

# Test from different locations
nslookup app.heywhisper.ai 8.8.8.8
nslookup app.heywhisper.ai 1.1.1.1
```

### HTTPS Testing:
```bash
# Test HTTPS endpoint
curl -v https://app.heywhisper.ai

# Test HTTP redirect
curl -I http://app.heywhisper.ai
# Should return: HTTP/1.1 301 Moved Permanently

# Test certificate details
openssl s_client -connect app.heywhisper.ai:443 -servername app.heywhisper.ai
```

## 🛠️ **Troubleshooting**

### Common Issues:

#### 1. **Hosted Zone Not Found**
```
Error: no matching Route53Zone found
```
**Solution**: Ensure `heywhisper.ai` hosted zone exists in your AWS account.

#### 2. **Certificate Validation Timeout**
```
Error: timeout while waiting for certificate validation
```
**Solutions**:
- Check DNS propagation: `dig _acme-challenge.app.heywhisper.ai`
- Verify hosted zone permissions
- Wait up to 30 minutes for DNS propagation

#### 3. **DNS Resolution Issues**
```
NXDOMAIN response for app.heywhisper.ai
```
**Solutions**:
- Check A record creation: `aws route53 list-resource-record-sets --hosted-zone-id <zone-id>`
- Verify ALB is running: `aws elbv2 describe-load-balancers`
- Wait for DNS propagation (up to 48 hours globally)

#### 4. **Certificate Mismatch**
```
SSL certificate error
```
**Solutions**:
- Verify certificate covers `app.heywhisper.ai`
- Check certificate is in same region as ALB
- Ensure certificate validation completed

### Debug Commands:
```bash
# Check Terraform state
terraform show | grep -A 10 "aws_route53_record"
terraform show | grep -A 10 "aws_acm_certificate"

# Check AWS resources
aws route53 list-hosted-zones
aws acm list-certificates --region ap-southeast-2
aws elbv2 describe-load-balancers

# Test connectivity
telnet app.heywhisper.ai 443
curl -v --connect-timeout 10 https://app.heywhisper.ai
```

## 🔒 **Security Features**

### Certificate Security:
- **TLS 1.2+**: Modern encryption standards
- **Wildcard Support**: `*.heywhisper.ai` for subdomains
- **Auto-Renewal**: AWS manages certificate lifecycle
- **DNS Validation**: Secure validation method

### DNS Security:
- **DNSSEC**: Enable in Route53 for additional security
- **Alias Records**: Better performance and security than CNAME
- **Health Checks**: ALB health monitoring

## 📈 **Monitoring**

### CloudWatch Metrics:
- **Certificate Expiry**: ACM automatically monitors
- **DNS Query Count**: Route53 query metrics
- **ALB Health**: Target group health status

### Useful Queries:
```bash
# Certificate expiry (should be ~90 days)
aws acm describe-certificate --certificate-arn <cert-arn> --query 'Certificate.NotAfter'

# DNS query count
aws cloudwatch get-metric-statistics --namespace AWS/Route53 --metric-name QueryCount --dimensions Name=HostedZoneId,Value=<zone-id> --start-time 2024-01-01T00:00:00Z --end-time 2024-01-02T00:00:00Z --period 3600 --statistics Sum
```

## 🌐 **Final URLs**

After successful deployment:

- **Primary Application**: https://app.heywhisper.ai
- **HTTP Redirect**: http://app.heywhisper.ai → https://app.heywhisper.ai
- **ALB Direct Access**: http://whisper-ai-dev-alb-xxxxx.ap-southeast-2.elb.amazonaws.com

## 💰 **Cost Considerations**

- **ACM Certificates**: Free for AWS resources
- **Route53 Hosted Zone**: $0.50/month per zone
- **Route53 Queries**: $0.40 per million queries
- **ALB**: Standard ALB pricing applies
- **No Additional HTTPS Costs**: SSL termination included

## 🔄 **Maintenance**

### Automatic:
- **Certificate Renewal**: AWS ACM handles automatically
- **DNS Updates**: Terraform manages record changes
- **Health Monitoring**: ALB monitors target health

### Manual Tasks:
- **Domain Renewal**: Renew `heywhisper.ai` domain registration
- **Hosted Zone Management**: Monitor Route53 costs and usage
- **Security Updates**: Keep Terraform and AWS provider updated