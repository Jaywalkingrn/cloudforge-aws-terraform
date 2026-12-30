variable "workspace_id" {
  type = string
  validation {
    condition     = can(regex("^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$", var.workspace_id))
    error_message = "Use a version-four workspace UUID."
  }
}
variable "nodes" {
  type = set(string)
  validation {
    condition     = length(var.nodes) >= 1 && length(var.nodes) <= 4 && alltrue([for n in var.nodes : can(regex("^[a-z][a-z0-9-]{0,31}$", n))])
    error_message = "One to four bounded logical nodes are permitted."
  }
}
variable "connections" {
  type = list(object({
    source      = string
    destination = string
    port        = number
  }))
  validation {
    condition = length(var.connections) <= 12 && alltrue([
      for c in var.connections :
      contains(var.nodes, c.source) && contains(var.nodes, c.destination) && c.source != c.destination &&
      c.port == floor(c.port) && c.port >= 1024 && c.port <= 65535
    ]) && length(distinct([for c in var.connections : jsonencode(c)])) == length(var.connections)
    error_message = "Connections must be unique directed TCP edges within the bounded workspace."
  }
}
# The placeholder cannot be replaced with a deployable image without a future
# live milestone review and a source change. No AMI API lookup occurs.
variable "ami_id" {
  type    = string
  default = "ami-00000000000000000"
  validation {
    condition     = var.ami_id == "ami-00000000000000000"
    error_message = "Only the mock AMI sentinel is accepted in SR-M2."
  }
}
