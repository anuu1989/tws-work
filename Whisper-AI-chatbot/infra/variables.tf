variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "ap-southeast-2"
}

variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "sample-app"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

variable "ui_port" {
  description = "Port on which the UI container listens"
  type        = number
  default     = 5174
}

variable "backend_port" {
  description = "Port on which the backend container listens"
  type        = number
  default     = 8000
}

variable "use_remote_state" {
  description = "Whether to use remote state backend"
  type        = bool
  default     = false
}

variable "backend_bucket" {
  description = "S3 bucket name for backend state (when use_remote_state is true)"
  type        = string
  default     = ""
}

variable "ecr_registry" {
  description = "ECR registry URL for container images"
  type        = string
  default     = ""
}

variable "image_tag" {
  description = "Docker image tag to deploy"
  type        = string
  default     = "latest"
}

variable "domain_name" {
  description = "Domain name for the application (e.g., example.com)"
  type        = string
  default     = "heywhisper.net"
}

variable "subdomain" {
  description = "Subdomain for the frontend application (will be prepended to domain_name)"
  type        = string
  default     = "app"
}

variable "backend_subdomain" {
  description = "Subdomain for the backend API (will be prepended to domain_name)"
  type        = string
  default     = "backend"
}


variable "certificate_arn" {
  description = "ARN of the ACM certificate for HTTPS"
  type        = string
  default     = "arn:aws:acm:ap-southeast-2:682356775509:certificate/e9ab6891-8047-4da9-91db-25f414e18c6c"
}

variable "enable_https" {
  description = "Enable HTTPS listener with ACM certificate"
  type        = bool
  default     = true
}


variable "create_custom_metric_alarms" {
  description = "Create CloudWatch alarms for custom application metrics (requires metrics to exist first)"
  type        = bool
  default     = false
}

variable "enable_advanced_security" {
  description = "Enable advanced security features (VPC Flow Logs, Config, CloudTrail) - requires additional IAM permissions"
  type        = bool
  default     = false
}

# IP Allowlisting variables (managed via CircleCI environment variables)
# Do not set these manually - use CircleCI environment variables instead:
# - TF_VAR_enable_ip_allowlisting: true/false
# - ALLOWED_IP_ADDRESSES: "IP1/32,IP2/24" (comma-separated)

# Twilio IP addresses (always allowed for webhooks)
# Source: https://www.twilio.com/docs/sip-trunking/ip-addresses
variable "twilio_ip_addresses" {
  description = "Twilio IP addresses for webhook access (always allowed)"
  type        = list(string)
  default = [
    # Twilio Webhook IPs (US)
    "54.172.60.0/23",
    "54.244.51.0/24",
    "54.171.127.192/26",
    "35.156.191.128/25",
    "54.65.63.192/26",
    "54.169.127.128/26",
    "54.252.254.64/26",
    "177.71.206.192/26",
    # Twilio Media IPs
    "3.80.16.0/23",
    "3.216.147.0/24",
    "52.215.127.0/24",
    "18.202.220.0/24",
    "3.122.181.0/24",
    "3.1.77.0/24",
    "13.238.130.0/24",
    "18.228.249.0/24",
    "168.86.128.0/18"
  ]
}

variable "allowed_ip_addresses" {
  description = "List of IP addresses or CIDR blocks allowed to access the application (set via CircleCI)"
  type        = list(string)
  default     = []
}

variable "enable_ip_allowlisting" {
  description = "Enable IP allowlisting for ALB access (set via CircleCI)"
  type        = bool
  default     = false
}
