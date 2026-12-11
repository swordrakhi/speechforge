output "app_url" {
  description = "Open this in a browser."
  value       = "https://${aws_cloudfront_distribution.main.domain_name}"
}

output "cloudfront_distribution_id" {
  value = aws_cloudfront_distribution.main.id
}

output "web_bucket" {
  description = "Upload the built frontend (frontend/dist) here."
  value       = aws_s3_bucket.web.bucket
}

output "backend_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "ecs_cluster" {
  value = aws_ecs_cluster.main.name
}

output "ecs_service" {
  value = aws_ecs_service.backend.name
}

output "secret_names" {
  description = "Write values with: aws secretsmanager put-secret-value --secret-id <name> --secret-string <value>"
  value = {
    jwt    = aws_secretsmanager_secret.jwt.name
    openai = aws_secretsmanager_secret.openai.name
    wispr  = aws_secretsmanager_secret.wispr.name
  }
}

output "db_endpoint" {
  value = aws_db_instance.main.address
}

output "backend_log_group" {
  value = aws_cloudwatch_log_group.backend.name
}
