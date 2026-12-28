# Static scan only. Never initialize, plan, apply, or deploy.
terraform {
  required_version = "< 0.0.0"
}

resource "aws_s3_bucket" "static_fixture" {
  bucket = "cloudforge-static-fixture-do-not-deploy"
}

resource "aws_s3_bucket_public_access_block" "static_fixture" {
  bucket                  = aws_s3_bucket.static_fixture.id
  block_public_acls       = false
  block_public_policy     = false
  ignore_public_acls      = false
  restrict_public_buckets = false
}
