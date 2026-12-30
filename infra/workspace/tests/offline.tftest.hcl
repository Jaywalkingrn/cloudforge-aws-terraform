mock_provider "aws" {}

run "bounded_private_topology" {
  command = plan
  variables {
    workspace_id = "3a6ceeca-bc21-4aa2-9f90-5c4f235c1b1f"
    nodes        = ["application", "service"]
    connections  = [{ source = "application", destination = "service", port = 8080 }]
  }
  assert {
    condition     = output.logical_node_count == 2 && output.directed_rule_count == 2
    error_message = "Expected two nodes and paired ingress/egress rules."
  }
  assert {
    condition     = !output.public_address_enabled && !output.subnet_assigns_public_addresses
    error_message = "Public address assignment is forbidden."
  }
  assert {
    condition     = output.all_nodes_imdsv2_required && output.all_roots_encrypted
    error_message = "Expected IMDSv2 and encrypted root volumes."
  }
}

run "reject_external_target" {
  command = plan
  variables {
    workspace_id = "3a6ceeca-bc21-4aa2-9f90-5c4f235c1b1f"
    nodes        = ["application"]
    connections  = [{ source = "application", destination = "external", port = 8080 }]
  }
  expect_failures = [var.connections]
}

run "reject_deployable_ami" {
  command = plan
  variables {
    workspace_id = "3a6ceeca-bc21-4aa2-9f90-5c4f235c1b1f"
    nodes        = ["application"]
    connections  = []
    ami_id       = "ami-1234567890abcdef0"
  }
  expect_failures = [var.ami_id]
}
