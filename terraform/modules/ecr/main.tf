variable "project_name" {}

resource "aws_ecr_repository" "app" {
  name         = "${var.project_name}-app"
  force_delete = true
  image_scanning_configuration {
    scan_on_push = true
  }
}

output "repository_url" { value = aws_ecr_repository.app.repository_url }