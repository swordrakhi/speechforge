# Deployment

## Local: Docker Compose

```bash
cp .env.example .env        # optional: add OPENAI_API_KEY and/or WISPR_API_KEY
docker compose up --build   # landing page at http://localhost:8080, app at /app
```

This runs Postgres 17, the API (it applies migrations on start) and nginx serving the built frontend. nginx proxies `/api` and `/ws`.

- **Default transcriber:** `TRANSCRIBER=mock`. Use the "Paste a transcript" mode, or set a real provider in `.env`.
- **Microphone over plain HTTP:** browsers allow it on `localhost` only.

## AWS

```mermaid
flowchart LR
    U[Browser] -->|HTTPS| CF[CloudFront<br/>*.cloudfront.net]
    CF -->|default| S3[(S3: built frontend<br/>private, OAC)]
    CF -->|"/api/*, /ws/* (no cache)"| ALB[ALB<br/>CloudFront IPs + secret header only]
    ALB --> ECS[ECS Fargate<br/>backend tasks]
    ECS --> RDS[(RDS PostgreSQL 17<br/>private subnets)]
    ECS --> SM[Secrets Manager]
    ECS --> EXT[Wispr Flow / OpenAI]
```

What `infra/terraform` creates:
- **Network:** a VPC across 2 AZs with public and private subnets and no NAT gateway. Tasks get public IPs, but their security group only admits the ALB.
- **Backend:** an ECR repository and an ECS cluster running one backend service (1 vCPU / 2 GB by default) behind an ALB. The ALB idle timeout is 1 hour, for WebSockets.
- **Database:** RDS PostgreSQL 17 (`db.t4g.micro`, encrypted, 7-day backups). Its master password is managed by RDS in Secrets Manager.
- **Secrets:** Secrets Manager containers for the JWT key and the OpenAI and Wispr keys. The values are written by the deploy script, never by Terraform.
- **Frontend:** a private S3 bucket and a CloudFront distribution. CloudFront serves HTTPS on its default domain, which browsers require before they allow microphone access. A CloudFront Function serves `index.html` for app routes.
- **Logs:** a CloudWatch log group with 14-day retention.

### Prerequisites

- AWS CLI v2 with credentials for the target account (`aws sts get-caller-identity` works)
- Terraform ≥ 1.6, Docker, Node 22+, git

### Deploy

```bash
export OPENAI_API_KEY=sk-...       # optional: debate agent + fallback transcription
export WISPR_API_KEY=...           # optional: live transcription via Wispr Flow
./scripts/deploy.sh                # Windows: .\scripts\deploy.ps1
```

The script is safe to re-run. Each run:
1. Creates the ECR repository and the secret containers.
2. Stores any API keys you exported, and generates a JWT secret the first time.
3. Builds the backend image for `linux/amd64`, tags it with the git commit, and pushes it.
4. Runs `terraform apply`, which shows the plan and asks for confirmation. Set `AUTO_APPROVE=1` to skip the prompt.
5. Builds the frontend and uploads it. Hashed assets get immutable caching, and everything else is revalidated.
6. Invalidates CloudFront, waits for the ECS service to become stable, and prints the app URL.

On a first deploy, RDS and CloudFront take roughly 10–15 minutes to create.

**Choosing a transcriber:** set `transcriber` in `infra/terraform/terraform.tfvars` (copy `example.tfvars`).
- With `wispr` but no Wispr key, the API has no live transcriber and live practice fails. Text mode still works.
- Without an OpenAI key, debates use the offline sparring partner.

### Rotate or change a key

```bash
OPENAI_API_KEY=sk-new ./scripts/deploy.sh
```

Alternatively, write the value yourself and restart the service:

```bash
aws secretsmanager put-secret-value --secret-id speechforge/openai-api-key --secret-string file://key.txt
aws ecs update-service --cluster speechforge --service backend --force-new-deployment
```

### Cost

Estimated for us-east-1 at on-demand prices, running 24/7 with light traffic. Check the AWS pricing calculator for current rates.

| Item | ≈ per month |
| --- | --- |
| Fargate backend, 1 vCPU / 2 GB | $36 |
| Application Load Balancer | $18–22 |
| RDS `db.t4g.micro` + 20 GB gp3 | $14 |
| Public IPv4 addresses (ALB ×2, task ×1) | $11 |
| Secrets Manager (4 secrets), CloudWatch Logs, ECR | $3–4 |
| CloudFront + S3 (light traffic) | ~$1 |
| **Total** | **≈ $85–90** |

OpenAI and Wispr usage is billed separately by those providers.

To cut costs:
- Run the backend at 0.5 vCPU / 1 GB (`backend_cpu = 512`, `backend_memory = 1024`) for about $18. The model is small, and scoring stays well under budget.
- Stop the RDS instance when you aren't using it.

### Tear down

```bash
terraform -chdir=infra/terraform destroy
```

This removes everything, including the S3 bucket and ECR images.
- **Database snapshot:** RDS takes a final snapshot (`speechforge-final-…`). Delete it in the RDS console if you don't need it.
- **Secrets:** they're scheduled for deletion with a 7-day recovery window. Set `secret_recovery_window_days = 0` before destroying if you plan to recreate the stack immediately.

## Deploying from GitHub Actions

`.github/workflows/deploy.yml` runs the same script from a manual trigger (`workflow_dispatch`). One-time setup:

1. **State bucket.** Create an S3 bucket for Terraform state and set it as the repository variable `TF_STATE_BUCKET`. Optionally set `AWS_REGION`.
2. **Deploy role.** In IAM, add GitHub's OIDC identity provider (`token.actions.githubusercontent.com`, audience `sts.amazonaws.com`). Then create a role that trusts it, restricted to this repository:
   ```json
   {
     "Effect": "Allow",
     "Principal": { "Federated": "arn:aws:iam::<account>:oidc-provider/token.actions.githubusercontent.com" },
     "Action": "sts:AssumeRoleWithWebIdentity",
     "Condition": {
       "StringEquals": { "token.actions.githubusercontent.com:aud": "sts.amazonaws.com" },
       "StringLike": { "token.actions.githubusercontent.com:sub": "repo:<owner>/<repo>:environment:production" }
     }
   }
   ```
   Terraform manages VPC, ECS, RDS, IAM, CloudFront and the rest, so the role needs permissions to manage those services. Scope it to this project if you can.
3. **Secret.** Store the role ARN as the repository secret `AWS_DEPLOY_ROLE_ARN`.
4. **Initial deploy.** Run the first deploy locally with your API keys exported, so the secrets get their values. The workflow then reuses them.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Task keeps restarting | CloudWatch log group `/ecs/speechforge/backend`. A missing secret value shows up as `ResourceInitializationError`. |
| `JWT_SECRET must be set…` in logs | The JWT secret has no value. Re-run the deploy script. |
| Live practice errors at Start | `GET /api/health` shows the active transcriber. Make sure the matching key is stored and `enable_wispr` / `enable_openai` is true. |
| WebSocket closes after ~60 s idle | The server pings every 20 s (uvicorn `--ws-ping-interval`), so any proxy in between needs a WebSocket idle timeout above that. |
| Microphone blocked | The page must be served over HTTPS, or from `localhost`. |
