variable "vpc_cidr" {
  description = "CIDR for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDRs for the 1 public subnet"
  type        = string
  default     = "10.0.0.0/24"
}
