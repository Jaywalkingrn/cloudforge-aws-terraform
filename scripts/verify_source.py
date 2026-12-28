"""Strict M1-B source inventory/contract check (not Terraform validation).

This deliberately narrow guard checks only the reviewed resource-free root,
the scan-only fixture, and the two selected version files. No network, tools,
credentials, provider execution, Terraform syntax parser or scanner is used.
A substantive source change requires a corresponding reviewed contract update.
"""

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = "tests/fixtures/insecure-s3"
VERSION_FILES = {".python-version": "3.14.10\n", ".terraform-version": "1.17.2\n"}

# Deliberately exact token contracts: permit formatting changes, not changes
# to declarations, expressions, literals, comments, or dependency selections.
# Do not generalize this into an HCL security parser.
INFRA = {
    "versions.tf": '''
terraform {
 required_version = "= 1.17.2"
 required_providers {
  aws = { source = "hashicorp/aws" version = "= 6.74.0" }
  archive = { source = "hashicorp/archive" version = "= 2.8.1" }
 }
}
''',
    "providers.tf": '''
provider "aws" { region = var.aws_region }
''',
    "variables.tf": '''
variable "project_name" {
 description = "Lowercase project identifier (3-20 characters)."
 type = string default = "cloudforge" nullable = false
 validation {
  condition = can(regex("^[a-z][a-z0-9-]{1,18}[a-z0-9]$", var.project_name))
  error_message = "Project name must be 3-20 lowercase letters, digits or hyphens; start with a letter and end with a letter or digit."
 }
}
variable "environment" {
 description = "Offline demonstration environment."
 type = string default = "dev" nullable = false
 validation {
  condition = contains(["dev", "test"], var.environment)
  error_message = "Environment must be dev or test for this offline foundation."
 }
}
variable "aws_region" {
 description = "AWS-style region name; availability is not verified."
 type = string default = "ca-central-1" nullable = false
 validation {
  condition = can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+$", var.aws_region))
  error_message = "Region must use an AWS-style identifier such as ca-central-1."
 }
}
''',
    "main.tf": '''
locals { name_prefix = format("%s-%s", var.project_name, var.environment) }
''',
    "outputs.tf": '''
output "name_prefix" {
 description = "Local naming prefix for future resource definitions."
 value = local.name_prefix
}
output "aws_region" {
 description = "Configured region string; not an AWS lookup."
 value = var.aws_region
}
output "environment" {
 description = "Configured offline environment."
 value = var.environment
}
''',
}

FIXTURE = '''
# Static scan only. Never initialize, plan, apply, or deploy.
terraform { required_version = "< 0.0.0" }
resource "aws_s3_bucket" "static_fixture" {
 bucket = "cloudforge-static-fixture-do-not-deploy"
}
resource "aws_s3_bucket_public_access_block" "static_fixture" {
 bucket = aws_s3_bucket.static_fixture.id
 block_public_acls = false
 block_public_policy = false
 ignore_public_acls = false
 restrict_public_buckets = false
}
'''

TOKEN = re.compile(
    r'(?P<space>[ \t\n]+)|(?P<comment>#[^\n]*)|'
    r'(?P<string>"(?:[^"\\\r\n]|\\.)*")|'
    r'(?P<word>[A-Za-z_][A-Za-z0-9_-]*)|(?P<number>[0-9]+)|'
    r'(?P<punct>[{}=\[\]().,])'
)
MAX_SOURCE_BYTES = 65536


class ContractError(Exception):
    """A fixed, source-relative diagnostic without source contents."""


def tokens(source: str) -> tuple[str, ...]:
    result = []
    pos = 0
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ContractError("unsupported source token")
        if match.lastgroup != "space":
            result.append(match.group())
        pos = match.end()
    return tuple(result)


def plain_path(root: Path, relative: str) -> Path:
    """Reject symbolic links/junctions in the inspected source path."""
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ContractError(f"{relative}: linked source path")
    return path


def inventory(root: Path, relative: str, expected: set[str]) -> None:
    directory = plain_path(root, relative)
    if not directory.is_dir():
        raise ContractError(f"{relative}: required directory missing")
    if {item.name for item in directory.iterdir()} != expected:
        raise ContractError(f"{relative}: unexpected or missing entries")


def read_source(root: Path, relative: str) -> str:
    path = plain_path(root, relative)
    if not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
        raise ContractError(f"{relative}: expected bounded regular source file")
    try:
        raw = path.read_bytes()
        if b"\r" in raw:
            raise ContractError(f"{relative}: expected LF line endings")
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ContractError(f"{relative}: expected UTF-8 source") from None


def compare_hcl(root: Path, relative: str, expected: str) -> None:
    try:
        actual = tokens(read_source(root, relative))
    except ContractError:
        raise ContractError(f"{relative}: unreadable or unsupported source") from None
    if actual != tokens(expected):
        raise ContractError(f"{relative}: source contract mismatch")


def verify(root: Path) -> list[str]:
    passed = []
    inventory(root, "infra", set(INFRA))
    passed.append("infra inventory")
    inventory(root, FIXTURE_DIR, {"main.tf"})
    passed.append("fixture inventory")
    for name, expected in INFRA.items():
        relative = f"infra/{name}"
        compare_hcl(root, relative, expected)
        passed.append(relative)
    fixture_path = f"{FIXTURE_DIR}/main.tf"
    compare_hcl(root, fixture_path, FIXTURE)
    passed.append(fixture_path)
    for name, expected in VERSION_FILES.items():
        if read_source(root, name) != expected:
            raise ContractError(f"{name}: version selection mismatch")
        passed.append(name)
    return passed


def main() -> int:
    try:
        results = verify(ROOT)
    except (ContractError, OSError) as error:
        # Never print OS errors, source content, paths outside the repo, etc.
        print(f"FAIL: {error}" if isinstance(error, ContractError)
              else "FAIL: source filesystem access", file=sys.stderr)
        return 1
    for label in results:
        print(f"PASS: {label}")
    print(f"{len(results)} source-contract checks passed; Terraform/Trivy not executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
