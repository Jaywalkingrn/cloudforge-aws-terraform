variable "project_name" {
  description = "Lowercase project identifier (3-20 characters)."
  type        = string
  default     = "cloudforge"
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,18}[a-z0-9]$", var.project_name))
    error_message = "Project name must be 3-20 lowercase letters, digits or hyphens; start with a letter and end with a letter or digit."
  }
}

variable "environment" {
  description = "Offline demonstration environment."
  type        = string
  default     = "dev"
  nullable    = false

  validation {
    condition     = contains(["dev", "test"], var.environment)
    error_message = "Environment must be dev or test for this offline foundation."
  }
}

variable "aws_region" {
  description = "AWS-style region name; availability is not verified."
  type        = string
  default     = "ca-central-1"
  nullable    = false

  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+$", var.aws_region))
    error_message = "Region must use an AWS-style identifier such as ca-central-1."
  }
}
