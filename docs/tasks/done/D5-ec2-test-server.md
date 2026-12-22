# D5 — EC2 test server (own VPC, SSM only), first deploy by hand   ★★★

**Goal:** `terraform apply` in `infra/terraform/envs/dev` creates a small, disposable test
server: one **t3.small** in **your own VPC**, **no inbound ports**, reached only through
**SSM**. You deploy the stack once **by hand** (Postgres + Redis + the backend image from ECR)
and call the API from your Mac through **SSM port forwarding**. `terraform destroy` removes it
all.
**Why it matters:** this is the "push → image → server" path that D6 automates. Doing each
command by hand first means you know exactly what the D6 script does and why.
**Roadmap:** Phase 7 (DevOps), pulled forward (decided 2026-12-18).
**New dependencies:** none in the app. On the server: Docker from the Amazon Linux 2023
packages, plus the **Docker Compose plugin v5.8.1** (latest release, 2026-11-27, GitHub API,
checked 2026-12-21). Both are ⚠️ to be confirmed on the box in step 4 (see Gotchas).

## Decisions (made 2026-12-21)
- **Size: `t3.small`** (2 GiB RAM, x86_64, Free Plan eligible). Your argon2 hasher uses
  **64 MiB per hash** (`memory_cost=65536`, pwdlib defaults, checked in the venv), and the box
  also runs Postgres, Redis and 2 uvicorn workers. x86_64 matters: CI builds `linux/amd64`
  only (seen in the image index), so `t4g` (ARM) can't run the image.
- **Network: your own VPC** (one public subnet, internet gateway, route table). No NAT
  gateway: the box has a public IPv4 for **outbound** traffic only.
- **Access: SSM only.** The security group has **no inbound rules**. You get a shell with
  `aws ssm start-session` and reach the API with port forwarding.
  `session-manager-plugin` is already installed on your Mac (`/opt/homebrew/bin`).
- **Split:** D5 = server + first deploy **by hand**. D6 = the same deploy from CI over SSM
  Run Command + `make` targets.
- **Who writes it:** you write the Terraform, `compose.prod.yaml` and the CI change. I watch,
  check and put verified examples in Notes when you're stuck.
- **Secrets:** one secret, the Postgres password, lives in **SSM Parameter Store** as a
  `SecureString`. You create it **once with the CLI**, not in Terraform: a value set in
  Terraform is stored in the state file. It survives `destroy` (standard parameters are
  free).

## Step 0 (5 min): CI builds images only when the backend changes (Option A)
Add a `paths:` filter to the `push:` trigger in `.github/workflows/ci.yml`. GitHub: "If at
least one path matches a pattern in the `paths` filter, the workflow runs". With `branches`
too, "the workflow will only run when both filters are satisfied"
([workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)).
Pick the paths that affect the build/test job (hint: what does the job read?). Leave
`pull_request:` unfiltered. **Proof:** a docs-only push to `main` starts no run.

## Done when
(Built with Ubuntu 24.04 instead of AL2023, so outbound port 80 is open too; see Notes.)

**Terraform (`envs/dev/`)**
- [x] VPC + one public subnet + internet gateway + route table (`0.0.0.0/0` → IGW) + association.
- [x] Security group with **no ingress** and egress allowing HTTPS out (SSM, ECR, packages).
- [x] IAM role for EC2 + instance profile:
      `AmazonSSMManagedInstanceCore` **plus** your own policy for **pulling from the
      `seatrush/backend` repo only** (not the `*`-wide ECR read-only managed policy).
- [x] `aws_instance`: t3.small, AMI from the public SSM parameter (latest AL2023 x86_64),
      `metadata_options { http_tokens = "required" }`, encrypted gp3 root volume,
      `user_data` that installs Docker + the Compose plugin and starts Docker.
- [x] Outputs: instance ID (you'll need it for every SSM command).
- [x] `fmt -check -recursive` and `validate` pass; you confirm every `apply` in chat.

**The stack**
- [x] `compose.prod.yaml` at the repo root: backend uses `image:` from ECR (no build on the
      server), `restart: unless-stopped` on all three services, backend published on
      **`127.0.0.1:8000`** only. Works together with `compose.yaml`
      (`docker compose -f compose.yaml -f compose.prod.yaml ...`).
- [x] `/seatrush/dev/postgres_password` exists in Parameter Store (`SecureString`).

**Proof (by hand, over SSM)**
- [x] On the box: `docker version`, `docker compose version`, SSM agent running.
- [x] Stack up: migrations run, all three containers healthy.
- [x] From your Mac through port forwarding: `/healthz` and `/readyz` answer 200; register +
      login + `/me` work.
- **Moved to D6:** `terraform destroy` → everything in `envs/dev` gone; ECR images and the parameter
      still there. (`apply` again later = a fresh server in minutes.)

## Your steps
1. **Step 0** (CI paths filter) → push → check a docs-only push starts no run.
2. **Secret:** create the parameter with the CLI (see Hints L2). Make the password
   **hex only** (`openssl rand -hex 24`): it goes inside `DATABASE_URL`, and characters like
   `@ / :` would break the URL.
3. **Network:** VPC, subnet, IGW, route table, association, security group → `plan` → (yes)
   `apply`. All of these are free.
4. **Server:** IAM role + profile + pull policy + instance + `user_data` + outputs → `plan` →
   (yes) `apply`. Then `aws ssm start-session --target <id>` and check Docker, Compose and the
   agent (the Gotchas below are what to look at).
5. **`compose.prod.yaml`** (on your Mac) → I check it with `docker compose config`.
6. **First deploy by hand** on the box: get the compose files, write `.env`, log in to ECR,
   pull, migrate, up. Then port forwarding from your Mac → curl the API.
7. `destroy` → check what's gone and what stayed.

**Think first:**
- With **no inbound rules**, how does the SSM agent receive your commands? (Which way does
  the connection open?) What does that mean for the security group's **egress**?
- The box needs ECR, the SSM endpoints and the OS package repo. What's the narrowest egress
  that still works? Is 443 enough? (Watch for anything that uses port 80.)
- `AmazonSSMManagedInstanceCore` allows `ssm:GetParameter` and `ssm:GetParameters` on
  **`Resource: "*"`** (read with `aws iam get-policy-version`). So the box can read **every**
  parameter in the account. Is that OK for a test server holding only SeatRush values? What
  would you do in production?
- `user_data` runs **once**, at first boot, as root. What happens if you change it after
  apply? (Look up `user_data_replace_on_change` in the provider docs.)
- Your session cookie gets `Secure` when `ENVIRONMENT=production` (`routers/auth.py:62`). The
  port-forwarded URL is `http://localhost:8000`. Do browsers and curl send `Secure` cookies to
  `http://localhost`? (⚠️ unverified; we'll find out in step 6. Decide then whether the test
  server runs as `production`.)
- The image is ~71 MB compressed and Postgres + Redis come from Docker Hub. The AL2023 root
  volume defaults to **8 GiB gp3** (from `describe-images`). Enough? What fills a disk on a
  long-running Docker host?

## Gotchas (checked 2026-12-21)
- **AMI:** latest AL2023 x86_64 via the public parameter
  `/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64` (today:
  `al2023-ami-2023.12.20261219.0-kernel-6.18-x86_64`). Use `data "aws_ssm_parameter"`, so you
  never hard-code an AMI ID.
- **IMDSv2:** that AMI has `ImdsSupport = v2.0`, and AWS says such AMIs launch with
  `HttpTokens` `required`
  ([EC2 IMDS](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-new-instances.html)).
  Set it explicitly anyway, so the config shows it.
- **SSM agent:** AL2023 is on AWS's list of AMIs with the agent preinstalled, but "might not
  have SSM Agent preinstalled" in some cases
  ([preinstalled agent](https://docs.aws.amazon.com/systems-manager/latest/userguide/ami-preinstalled-agent.html)).
  Check: `sudo systemctl status amazon-ssm-agent`.
- **Docker + Compose on AL2023: ⚠️ unverified.** AWS's AL2023 Docker page didn't load for me,
  and the package repo refuses requests from outside AWS (403). Check on the box:
  `dnf info docker`, then whether a Compose plugin package exists. If none, install the binary
  from the [docker/compose v5.8.1 release](https://github.com/docker/compose/releases/tag/v5.8.1)
  (`docker-compose-linux-x86_64` + `checksums.txt`) into the CLI plugins folder.
- **Session Manager needs** the instance profile with `AmazonSSMManagedInstanceCore` and
  "HTTPS (port 443) outbound traffic" to the `ssm`, `ssmmessages` and `ec2messages` endpoints.
  **No inbound ports**
  ([prerequisites](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-prerequisites.html)).
- **Region:** every SSM/ECR command needs `--region ap-south-1` (or `AWS_REGION`).

## Check yourself
```
cd infra/terraform/envs/dev && terraform plan                  # after apply: No changes
aws ssm describe-instance-information --region ap-south-1 \
  --query 'InstanceInformationList[].[InstanceId,PingStatus,PlatformName]' --output table
aws ssm start-session --region ap-south-1 --target <instance-id>
aws ssm start-session --region ap-south-1 --target <instance-id> \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["8000"],"localPortNumber":["8000"]}'
curl -i http://localhost:8000/healthz                          # in another terminal
```
(Port forwarding document and parameter format from the
[Session Manager docs](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html).)

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Build it in layers, applying after each one: **network** (can the box reach the internet?),
then **identity** (what may the box do in AWS?), then **compute** (the instance and its boot
script). The box only talks *out*: SSM, ECR and the package repo all work over outbound
HTTPS.
</details>
<details><summary>Level 2: concept + docs</summary>

- Public subnet = a route `0.0.0.0/0` to an internet gateway, plus a public IPv4 on the
  instance (`map_public_ip_on_launch` on the subnet, or `associate_public_ip_address` on the
  instance).
- Security group rules: the provider has separate `aws_vpc_security_group_egress_rule`
  resources (present in 6.75.0, checked with `terraform providers schema`). With **no**
  ingress rule resources, nothing can connect in.
- Pull permissions: `ecr:GetAuthorizationToken` on `"*"` (it has no resource type, same as
  D4), plus `ecr:BatchGetImage`, `ecr:GetDownloadUrlForLayer`,
  `ecr:BatchCheckLayerAvailability` on the repo ARN. The AWS managed
  `AmazonEC2ContainerRegistryReadOnly` gives those and more, on `Resource: "*"` (read with
  `aws iam get-policy-version`). Get the repo ARN with `data "aws_ecr_repository"`, the same
  cross-folder lookup trick as D4's OIDC provider.
- Instance profile: `aws_iam_instance_profile { role = ... }`. The trust policy principal is
  `Service = "ec2.amazonaws.com"`.
- Create the secret (once, from your Mac):
  `aws ssm put-parameter --region ap-south-1 --name /seatrush/dev/postgres_password
  --type SecureString --value "$(openssl rand -hex 24)"`. Never paste the value in chat.
- [Parameter Store pricing](https://aws.amazon.com/systems-manager/pricing/): "Standard
  parameters are available at no additional charge."
</details>
<details><summary>Level 3: shape</summary>

```
envs/dev/network.tf   aws_vpc (10.x.0.0/16, dns support + hostnames)
                      aws_subnet (one AZ, /24, public IP on launch)
                      aws_internet_gateway → aws_route_table (0.0.0.0/0 → igw)
                      → aws_route_table_association
                      aws_security_group (no ingress) + aws_vpc_security_group_egress_rule (443)
envs/dev/iam.tf       trust doc (ec2.amazonaws.com) → aws_iam_role
                      → attach AmazonSSMManagedInstanceCore
                      → data aws_ecr_repository → pull policy doc → policy + attachment
                      → aws_iam_instance_profile
envs/dev/server.tf    data aws_ssm_parameter (AL2023 AMI) → aws_instance
                        (t3.small, subnet, sg, profile, metadata_options, root_block_device,
                         user_data = file(...) or templatefile(...))
envs/dev/outputs.tf   instance_id

compose.prod.yaml     backend: image ${BACKEND_IMAGE}, restart, 127.0.0.1:8000:8000,
                               DATABASE_URL built from ${POSTGRES_PASSWORD}
                      postgres/redis: restart
on the box (step 6)   fetch compose files at a commit SHA (public repo)
                      → .env from Parameter Store (chmod 600)
                      → ECR login → compose pull → alembic upgrade head → compose up -d
```
</details>

## Cost and security
- **Prices, ap-south-1, AWS Pricing API (2026-12-21):** t3.small **$0.0224/hour**;
  public IPv4 **$0.005/hour**; gp3 **$0.0912 per GB-month**. A 4-hour session costs about
  **$0.11**. **Left running for a month, about $20**, which is over your $10 budget alarm.
  **Destroy when you stop working.**
- **Free Plan:** EC2's usage limit on the Free plan is "USD $100 sign-up credit and earn up
  to $100 in additional credits" ([EC2 free tier](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html)),
  so this uses your credits ($159.19 left on 2026-12-18; the plan ends May 26, 2027).
- **SSM:** Session Manager and Run Command have "No additional charges for usage on Amazon
  EC2 instances" ([Systems Manager pricing](https://aws.amazon.com/systems-manager/pricing/)).
- **No NAT gateway, no ALB, no RDS/ElastiCache** in this slice (decided 2026-12-18).
- **Postgres data lives on the instance's disk and is lost on destroy.** Fine for a test
  server; never for real data.
- The ECR login on the box stores a token in the root user's Docker config. Fine on a
  single-purpose box with no inbound access.

## Out of scope (next tasks)
- D6: deploy from CI (SSM Run Command: pull + migrate + restart), `make` targets for
  apply / destroy / deploy / tunnel.
- D7: Packer AMI with Docker baked in, CloudWatch logs + alarm.
- HTTPS, a domain, a load balancer; backups; moving secrets into the app (it reads env vars).

## Notes
<!-- notes:start -->
Closed 2026-12-22 14:00
**Decision 2026-12-22 (Rahil): Ubuntu 24.04 instead of Amazon Linux 2023**, because you know
Ubuntu well. Where the task above says AL2023 or "HTTPS out only", this replaces it.
**Decision 2026-12-22 (Rahil): keep this server for D6**, stop it during breaks, and destroy it
at the end of D6. Stopping costs about $1.46/month for the disk and keeps the data. A new Ubuntu
AMI would still replace the server on `apply`, so read the plan first.

**Status:**
- ✅ Network, IAM role + instance profile: applied
- ✅ Security group: no inbound; outbound 443 and 80 (Ubuntu packages)
- ✅ **Server applied by you:** `t3.small`, Ubuntu 24.04, IMDSv2 required; `plan` → No changes
- ✅ On the server (checked over SSM): SSM **Online**; boot script finished in 51 s with no
  errors; Docker 29.1.3 active and enabled; Compose 2.40.3; AWS CLI 2.44.6; `ubuntu` is in the
  `docker` group; 12 GB disk free
- ✅ `outputs.tf` · ✅ `ci.yml` `paths:` filter (`d7495b4`)
- ✅ Filter proof: pushing `9d3a7d8` (only `compose.prod.yaml` + docs) started no CI run
- ✅ `/seatrush/dev/postgres_password`: `SecureString`, version 1, created by you. The server
  can read and decrypt it with its role (checked by length only: 48 hex characters)
- ✅ `compose.prod.yaml`: image from ECR by `${TAG}`, port on the server only, `DATABASE_URL`
  built from the password, restart on all three. Tested merged with a dummy `.env`
- ➡️ `destroy` check moved to D6

- ✅ first deploy by hand, image `342f702`: all three containers healthy, `/healthz` and
  `/readyz` return 200, migrations at the latest version (`1d81dc403193`)
- ✅ `.env` on the server is `600` (only `ubuntu` can read it)
- ✅ from your Mac through the SSM tunnel (port 8001): register 201, login 200, me 200. The
  session is in Redis on the server
- ✅ `ENVIRONMENT` defaults to `production` in `compose.prod.yaml` (seen in the merged config)
- ✅ server runs as `production`: the login cookie is `Secure`. Through the tunnel: login 200,
  me 200, logout 204, me after logout 401. So curl 8.7.1 does send `Secure` cookies to
  `http://localhost` (browsers not tested)
- Download compose files with the **full** commit SHA; the short one gives a 404

**Done.** Continue with [D6](../in-progress/D6-deploy-from-ci.md).

**Good to know:** the server is **replaced** (Postgres data lost) when you change the script,
or when Canonical publishes a new AMI and you apply. Read the plan first.
SSM logs you in as `ssm-user`; `sudo -iu ubuntu` switches to the user you're used to.
<!-- notes:end -->
