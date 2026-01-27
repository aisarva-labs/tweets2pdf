# Variables for tweets2pdf deployment
# Change these values or override via terraform.tfvars

variable "aws_region" {
  description = "AWS region to deploy to"
  type        = string
  default     = "us-east-2"
}

variable "aws_profile" {
  description = "AWS CLI profile to use"
  type        = string
  default     = "twitterconvert"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.small"  # 2GB RAM, good for light usage
}

variable "app_name" {
  description = "Application name for resource naming"
  type        = string
  default     = "tweets2pdf"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "ssh_allowed_cidr" {
  description = "CIDR block allowed for SSH access (your IP)"
  type        = string
  default     = "0.0.0.0/0"  # Restrict this in production!
}
