resource "aws_ecs_cluster" "main" {
  name = var.project
}

locals {
  db_secret_arn = aws_db_instance.main.master_user_secret[0].secret_arn

  backend_secrets = concat(
    [
      { name = "DB_USER", valueFrom = "${local.db_secret_arn}:username::" },
      { name = "DB_PASSWORD", valueFrom = "${local.db_secret_arn}:password::" },
      { name = "JWT_SECRET", valueFrom = aws_secretsmanager_secret.jwt.arn },
    ],
    var.enable_openai ? [{ name = "OPENAI_API_KEY", valueFrom = aws_secretsmanager_secret.openai.arn }] : [],
    var.enable_wispr ? [{ name = "WISPR_API_KEY", valueFrom = aws_secretsmanager_secret.wispr.arn }] : [],
  )
}

resource "aws_ecs_task_definition" "backend" {
  family                   = "${var.project}-backend"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.backend_cpu
  memory                   = var.backend_memory
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([{
    name         = "backend"
    image        = "${aws_ecr_repository.backend.repository_url}:${var.image_tag}"
    essential    = true
    portMappings = [{ containerPort = 8000, protocol = "tcp" }]
    environment = [
      { name = "ENVIRONMENT", value = "prod" },
      { name = "DB_HOST", value = aws_db_instance.main.address },
      { name = "DB_PORT", value = tostring(aws_db_instance.main.port) },
      { name = "DB_NAME", value = aws_db_instance.main.db_name },
      { name = "DB_SSL", value = "true" },
      { name = "CORS_ORIGINS", value = "https://${aws_cloudfront_distribution.main.domain_name}" },
      { name = "TRANSCRIBER", value = var.transcriber },
      { name = "TRANSCRIBER_FALLBACK", value = var.enable_openai ? var.transcriber_fallback : "none" },
      { name = "OPENAI_DEBATE_MODEL", value = var.openai_debate_model },
      { name = "OPENAI_JUDGE_MODEL", value = var.openai_debate_model },
      { name = "SCORER_THREADS", value = tostring(max(1, floor(var.backend_cpu / 512))) },
    ]
    secrets = local.backend_secrets
    healthCheck = {
      command     = ["CMD-SHELL", "python -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)\" || exit 1"]
      interval    = 15
      timeout     = 5
      retries     = 3
      startPeriod = 60
    }
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.backend.name
        awslogs-region        = var.region
        awslogs-stream-prefix = "backend"
      }
    }
  }])
}

resource "aws_ecs_service" "backend" {
  name                              = "backend"
  cluster                           = aws_ecs_cluster.main.id
  task_definition                   = aws_ecs_task_definition.backend.arn
  desired_count                     = var.backend_desired_count
  launch_type                       = "FARGATE"
  health_check_grace_period_seconds = 90

  network_configuration {
    subnets         = aws_subnet.public[*].id
    security_groups = [aws_security_group.backend.id]
    # no NAT gateway: tasks reach ECR, OpenAI and Wispr through their public IPs
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "backend"
    container_port   = 8000
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  depends_on = [aws_lb_listener.http]
}
