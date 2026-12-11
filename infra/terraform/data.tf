# --- RDS PostgreSQL 17 --------------------------------------------------------
# The master password is generated and rotated by RDS and kept in Secrets
# Manager (manage_master_user_password), so it never appears in Terraform state.

resource "aws_db_subnet_group" "main" {
  name       = var.project
  subnet_ids = aws_subnet.private[*].id
}

resource "random_id" "final_snapshot" {
  byte_length = 4
}

resource "aws_db_instance" "main" {
  identifier     = var.project
  engine         = "postgres"
  engine_version = "17"
  instance_class = var.db_instance_class

  allocated_storage     = var.db_allocated_storage
  max_allocated_storage = 100
  storage_type          = "gp3"
  storage_encrypted     = true

  db_name                     = "speechforge"
  username                    = "speechforge"
  manage_master_user_password = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.db.id]
  publicly_accessible    = false
  multi_az               = false

  backup_retention_period    = 7
  auto_minor_version_upgrade = true
  deletion_protection        = var.db_deletion_protection
  skip_final_snapshot        = false
  final_snapshot_identifier  = "${var.project}-final-${random_id.final_snapshot.hex}"
}

# --- application secrets -----------------------------------------------------
# Terraform creates the containers only. Values are written by the deploy
# scripts (aws secretsmanager put-secret-value), so they stay out of state.

resource "aws_secretsmanager_secret" "jwt" {
  name                    = "${var.project}/jwt-secret"
  description             = "SpeechForge: HMAC key for user session tokens"
  recovery_window_in_days = var.secret_recovery_window_days
}

resource "aws_secretsmanager_secret" "openai" {
  name                    = "${var.project}/openai-api-key"
  description             = "SpeechForge: OpenAI API key (debate agent, fallback transcription)"
  recovery_window_in_days = var.secret_recovery_window_days
}

resource "aws_secretsmanager_secret" "wispr" {
  name                    = "${var.project}/wispr-api-key"
  description             = "SpeechForge: Wispr Flow API key (live transcription)"
  recovery_window_in_days = var.secret_recovery_window_days
}

# --- ECR ------------------------------------------------------------------------

resource "aws_ecr_repository" "backend" {
  name                 = "${var.project}/backend"
  image_tag_mutability = "MUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "backend" {
  repository = aws_ecr_repository.backend.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the 15 most recent images"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 15 }
      action       = { type = "expire" }
    }]
  })
}

resource "aws_cloudwatch_log_group" "backend" {
  name              = "/ecs/${var.project}/backend"
  retention_in_days = var.log_retention_days
}
