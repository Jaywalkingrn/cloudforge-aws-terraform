output "name_prefix" {
  description = "Local naming prefix for future resource definitions."
  value       = local.name_prefix
}

output "aws_region" {
  description = "Configured region string; not an AWS lookup."
  value       = var.aws_region
}

output "environment" {
  description = "Configured offline environment."
  value       = var.environment
}
