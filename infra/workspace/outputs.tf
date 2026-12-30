output "logical_node_count" {
  value = length(aws_instance.node)
}
output "directed_rule_count" {
  value = length(aws_vpc_security_group_ingress_rule.edge) + length(aws_vpc_security_group_egress_rule.edge)
}
output "public_address_enabled" {
  value = anytrue([for node in aws_instance.node : node.associate_public_ip_address])
}
output "subnet_assigns_public_addresses" {
  value = aws_subnet.workspace.map_public_ip_on_launch
}
output "all_nodes_imdsv2_required" {
  value = alltrue([for node in aws_instance.node : node.metadata_options[0].http_tokens == "required"])
}
output "all_roots_encrypted" {
  value = alltrue([for node in aws_instance.node : node.root_block_device[0].encrypted])
}
