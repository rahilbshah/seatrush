output "role_arn" {
  value = aws_iam_role.github.arn
}

output "repository_url" {
  value = aws_ecr_repository.backend.repository_url
}
