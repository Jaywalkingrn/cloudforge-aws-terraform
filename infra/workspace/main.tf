locals {
  ownership = {
    SpawnReadyProject   = "SpawnReady"
    SpawnReadyWorkspace = var.workspace_id
    Environment         = "offline-candidate"
  }
  edges = { for c in var.connections : "${c.source}:${c.destination}:${c.port}" => c }
}

resource "aws_vpc" "workspace" {
  cidr_block           = "10.42.0.0/24"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = local.ownership
}

resource "aws_subnet" "workspace" {
  vpc_id                  = aws_vpc.workspace.id
  cidr_block              = "10.42.0.0/26"
  map_public_ip_on_launch = false
  tags                    = local.ownership
}

resource "aws_route_table" "isolated" {
  vpc_id = aws_vpc.workspace.id
  tags   = local.ownership
}

resource "aws_route_table_association" "isolated" {
  subnet_id      = aws_subnet.workspace.id
  route_table_id = aws_route_table.isolated.id
}

# The AWS provider removes default allow-all egress on new security groups.
# Only the paired directional rules below are intended; no public CIDRs.
resource "aws_security_group" "node" {
  for_each    = var.nodes
  name_prefix = "spawnready-${each.key}-"
  description = "SpawnReady isolated node"
  vpc_id      = aws_vpc.workspace.id
  tags        = merge(local.ownership, { Name = each.key })
}

resource "aws_vpc_security_group_ingress_rule" "edge" {
  for_each                     = local.edges
  security_group_id            = aws_security_group.node[each.value.destination].id
  referenced_security_group_id = aws_security_group.node[each.value.source].id
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
  tags                         = local.ownership
}

resource "aws_vpc_security_group_egress_rule" "edge" {
  for_each                     = local.edges
  security_group_id            = aws_security_group.node[each.value.source].id
  referenced_security_group_id = aws_security_group.node[each.value.destination].id
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
  tags                         = local.ownership
}

# This is a proposed logical node with a deliberately nondeployable AMI.
# No SSM, user data, instance profile, public IP, SSH or internet routes.
resource "aws_instance" "node" {
  for_each                    = var.nodes
  ami                         = var.ami_id
  instance_type               = "t3.micro"
  subnet_id                   = aws_subnet.workspace.id
  vpc_security_group_ids      = [aws_security_group.node[each.key].id]
  associate_public_ip_address = false
  credit_specification {
    cpu_credits = "standard"
  }
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    encrypted             = true
    volume_size           = 8
    volume_type           = "gp3"
    delete_on_termination = true
    tags                  = local.ownership
  }
  tags = merge(local.ownership, { Name = each.key })
}
