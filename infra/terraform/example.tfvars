# Copy to terraform.tfvars (gitignored) and adjust.
region                = "us-east-1"
transcriber           = "wispr" # or "openai" / "mock"
transcriber_fallback  = "openai"
backend_desired_count = 1
db_instance_class     = "db.t4g.micro"
# enable_openai / enable_wispr / image_tag are set by scripts/deploy.{sh,ps1}
