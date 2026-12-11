variable "project" {
  description = "Name prefix for every resource."
  type        = string
  default     = "speechforge"
}

variable "region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

variable "vpc_cidr" {
  type    = string
  default = "10.42.0.0/16"
}

variable "image_tag" {
  description = "Backend image tag to run (the deploy scripts use the git commit SHA)."
  type        = string
  default     = "latest"
}

variable "backend_cpu" {
  description = "Fargate CPU units for one backend task (1024 = 1 vCPU)."
  type        = number
  default     = 1024
}

variable "backend_memory" {
  description = "Fargate memory (MiB) for one backend task."
  type        = number
  default     = 2048
}

variable "backend_desired_count" {
  type    = number
  default = 1
}

variable "transcriber" {
  description = "Live transcription provider: wispr, openai or mock."
  type        = string
  default     = "wispr"

  validation {
    condition     = contains(["wispr", "openai", "mock"], var.transcriber)
    error_message = "transcriber must be wispr, openai or mock."
  }
}

variable "transcriber_fallback" {
  description = "File transcriber used if the live provider fails: openai or none."
  type        = string
  default     = "openai"
}

variable "enable_openai" {
  description = "Inject OPENAI_API_KEY from Secrets Manager. The secret must have a value first (the deploy scripts handle this)."
  type        = bool
  default     = false
}

variable "enable_wispr" {
  description = "Inject WISPR_API_KEY from Secrets Manager. The secret must have a value first."
  type        = bool
  default     = false
}

variable "openai_debate_model" {
  type    = string
  default = "gpt-6.2-sol"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_allocated_storage" {
  type    = number
  default = 20
}

variable "db_deletion_protection" {
  description = "Protect the database from terraform destroy. Turn off before tearing down."
  type        = bool
  default     = false
}

variable "log_retention_days" {
  type    = number
  default = 14
}

variable "secret_recovery_window_days" {
  description = "Days Secrets Manager keeps deleted secrets (0 deletes immediately, which helps when recreating the stack)."
  type        = number
  default     = 7
}

variable "cloudfront_price_class" {
  type    = string
  default = "PriceClass_100"
}
