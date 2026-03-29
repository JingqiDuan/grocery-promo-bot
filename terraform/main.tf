terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# Zip the Lambda deployment package from src/ + pyproject.toml
data "archive_file" "lambda_package" {
  type        = "zip"
  output_path = "${path.module}/.build/grocery_bot.zip"

  source_dir = "${path.module}/../src"
}

data "archive_file" "pyproject" {
  type        = "zip"
  output_path = "${path.module}/.build/pyproject.zip"

  source {
    content  = file("${path.module}/../pyproject.toml")
    filename = "pyproject.toml"
  }
}
