<#
.SYNOPSIS
  Build and deploy SpeechForge to AWS (ECS Fargate + RDS + S3/CloudFront).
.DESCRIPTION
  Needs AWS CLI v2 with credentials, Terraform >= 1.6, Docker, Node 22+ and git.
  Optional environment: OPENAI_API_KEY, WISPR_API_KEY (stored in Secrets Manager when set),
  AWS_REGION (default us-east-1), PROJECT (default speechforge), IMAGE_TAG (default: git commit).
.PARAMETER AutoApprove
  Skip Terraform's confirmation prompt for the full apply.
#>
param([switch]$AutoApprove)

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$TfDir = Join-Path $Root "infra/terraform"
$Region = if ($env:AWS_REGION) { $env:AWS_REGION } elseif ($env:AWS_DEFAULT_REGION) { $env:AWS_DEFAULT_REGION } else { "us-east-1" }
$Project = if ($env:PROJECT) { $env:PROJECT } else { "speechforge" }
$Tag = if ($env:IMAGE_TAG) { $env:IMAGE_TAG } else { (git -C $Root rev-parse --short=12 HEAD).Trim() }

function Invoke-Checked {
  param([string]$Exe, [string[]]$Arguments)
  & $Exe @Arguments
  if ($LASTEXITCODE -ne 0) { throw "$Exe $($Arguments -join ' ') failed with exit code $LASTEXITCODE" }
}
function Invoke-Tf { param([string[]]$Arguments) Invoke-Checked "terraform" (@("-chdir=$TfDir") + $Arguments) }
function Write-Step { param([string]$Text) Write-Host "`n==> $Text" -ForegroundColor Cyan }
function Test-SecretValue {
  param([string]$Id)
  aws secretsmanager get-secret-value --region $Region --secret-id $Id --query VersionId --output text *> $null
  return ($LASTEXITCODE -eq 0)
}
function Set-SecretValue {
  param([string]$Id, [string]$Value)
  $tmp = New-TemporaryFile
  try {
    [IO.File]::WriteAllText($tmp.FullName, $Value)
    Invoke-Checked "aws" @("secretsmanager", "put-secret-value", "--region", $Region, "--secret-id", $Id, "--secret-string", "file://$($tmp.FullName)") | Out-Null
  } finally { Remove-Item $tmp.FullName -Force }
}

foreach ($cmd in "aws", "terraform", "docker", "npm", "git") {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "'$cmd' is not installed" }
}
Invoke-Checked "aws" @("sts", "get-caller-identity", "--query", "Account", "--output", "text") | Out-Null

Write-Step "Terraform init"
$InitArgs = @("init", "-input=false")
if ($env:TF_INIT_ARGS) { $InitArgs += $env:TF_INIT_ARGS -split "\s+" }
Invoke-Tf $InitArgs

Write-Step "Creating the image registry and secret containers"
Invoke-Tf @("apply", "-input=false", "-auto-approve", "-var", "region=$Region", "-var", "project=$Project",
  "-target=aws_ecr_repository.backend", "-target=aws_secretsmanager_secret.jwt",
  "-target=aws_secretsmanager_secret.openai", "-target=aws_secretsmanager_secret.wispr")

Write-Step "Secrets"
if (-not (Test-SecretValue "$Project/jwt-secret")) {
  $bytes = New-Object byte[] 48
  [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  Set-SecretValue "$Project/jwt-secret" ([Convert]::ToBase64String($bytes))
  Write-Host "generated a new JWT secret"
}
if ($env:OPENAI_API_KEY) { Set-SecretValue "$Project/openai-api-key" $env:OPENAI_API_KEY; Write-Host "stored OPENAI_API_KEY" }
if ($env:WISPR_API_KEY) { Set-SecretValue "$Project/wispr-api-key" $env:WISPR_API_KEY; Write-Host "stored WISPR_API_KEY" }
$EnableOpenAI = if (Test-SecretValue "$Project/openai-api-key") { "true" } else { "false" }
$EnableWispr = if (Test-SecretValue "$Project/wispr-api-key") { "true" } else { "false" }
Write-Host "OpenAI: $EnableOpenAI   Wispr: $EnableWispr"

Write-Step "Building and pushing the backend image ($Tag)"
$Repo = (aws ecr describe-repositories --region $Region --repository-names "$Project/backend" --query "repositories[0].repositoryUri" --output text).Trim()
$Registry = $Repo.Split("/")[0]
aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin $Registry
if ($LASTEXITCODE -ne 0) { throw "docker login failed" }
Invoke-Checked "docker" @("build", "--platform", "linux/amd64", "-f", (Join-Path $Root "backend/Dockerfile"), "-t", "${Repo}:$Tag", $Root)
Invoke-Checked "docker" @("push", "${Repo}:$Tag")

Write-Step "Applying the full stack"
$ApplyArgs = @("apply", "-input=false", "-var", "region=$Region", "-var", "project=$Project", "-var", "image_tag=$Tag",
  "-var", "enable_openai=$EnableOpenAI", "-var", "enable_wispr=$EnableWispr")
if ($AutoApprove) { $ApplyArgs += "-auto-approve" }
Invoke-Tf $ApplyArgs

$Bucket = (terraform "-chdir=$TfDir" output -raw web_bucket).Trim()
$Dist = (terraform "-chdir=$TfDir" output -raw cloudfront_distribution_id).Trim()
$Cluster = (terraform "-chdir=$TfDir" output -raw ecs_cluster).Trim()
$Service = (terraform "-chdir=$TfDir" output -raw ecs_service).Trim()

Write-Step "Building and uploading the frontend"
$Frontend = Join-Path $Root "frontend"
Invoke-Checked "npm" @("--prefix", $Frontend, "ci", "--no-audit", "--no-fund")
Invoke-Checked "npm" @("--prefix", $Frontend, "run", "build:site")   # landing page at /, app at /app/
$DistDir = Join-Path $Frontend "dist-site"
Invoke-Checked "aws" @("s3", "sync", $DistDir, "s3://$Bucket", "--region", $Region, "--delete", "--exclude", "*",
  "--include", "assets/*", "--include", "app/assets/*", "--cache-control", "public,max-age=31536000,immutable")
Invoke-Checked "aws" @("s3", "sync", $DistDir, "s3://$Bucket", "--region", $Region, "--delete", "--exclude", "assets/*",
  "--exclude", "app/assets/*", "--cache-control", "no-cache")
Invoke-Checked "aws" @("cloudfront", "create-invalidation", "--distribution-id", $Dist, "--paths", "/*") | Out-Null

Write-Step "Waiting for the backend service to become stable"
Invoke-Checked "aws" @("ecs", "wait", "services-stable", "--region", $Region, "--cluster", $Cluster, "--services", $Service)

Write-Step "Done"
Write-Host "SpeechForge is live at $((terraform "-chdir=$TfDir" output -raw app_url).Trim())"
Write-Host "(a brand-new CloudFront distribution can take a few more minutes to reach every edge)"
