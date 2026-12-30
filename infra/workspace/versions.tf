terraform {
  required_version = "= 1.17.2"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
}

# Candidate module is mock-test-only. No backend, credentials or data lookups.
provider "aws" {
  region = "us-east-2"
}
