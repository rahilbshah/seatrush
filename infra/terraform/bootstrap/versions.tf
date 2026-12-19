
terraform {
  required_version = ">= 1.15.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "ap-south-1"
  default_tags {
    tags = {
      Project   = "seatrush"
      Component = "tf-state-bootstrap"
      ManagedBy = "terraform"
      Owner     = "Rahil"
    }
  }
}
