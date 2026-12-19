# D2 — Terraform remote state in S3 (and your budget under Terraform)   ★★★

**Goal:** Terraform state for SeatRush lives in a private, versioned S3 bucket with native
locking, and the first real resource managed through it is the budget you already have.
**Why it matters:** state is Terraform's memory of what it created. On your laptop only, it's
lost with the laptop and CI can't use it; two runs at once can corrupt it. Every later task
(ECR, OIDC role, EC2) writes to this state, so it comes first.
**Roadmap:** Phase 7, "Terraform remote state in S3 with state locking", pulled forward for the
AWS test server (decided 2026-12-18).
**New dependencies:** none in the app. Tools: Terraform v1.17.1 and AWS CLI 2.39.6 (installed);
AWS provider: latest is **6.75.0** (registry, 2026-12-03).

**D1 (budget) is already covered:** checked with the AWS CLI (read-only): "My Monthly Cost
Budget", $10 monthly, alerts at 85% and 100% actual and 100% forecast. Part 2 below brings it
under Terraform instead of creating a second one.

## Decisions (defaults are fine)
- **Region:** `ap-south-1` (Mumbai), your AWS CLI default. Budgets are global anyway.
- **Bucket name:** globally unique, e.g. `seatrush-tfstate-<random>`. ⚠️ This repo is **public**
  (GitHub's API answers without login), so don't put your account ID in committed files,
  including the bucket name and import IDs.

## Done when
**Part 1: the state bucket**
- [ ] `infra/terraform/bootstrap/` (its own small config, **local** state): one S3 bucket with
      versioning on, server-side encryption, all public access blocked, and
      `prevent_destroy` so a stray `destroy` can't delete everyone's state.
- [ ] `infra/terraform/envs/dev/`: `backend "s3"` pointing at that bucket, with
      `use_lockfile = true` and `encrypt = true`. Provider pinned (`~> 6.75`), Terraform version
      pinned. `terraform init` succeeds and `.terraform.lock.hcl` is committed.

**Part 2: D1 under Terraform**
- [ ] `envs/dev` has an `aws_budgets_budget` matching your existing budget (amount, monthly,
      the 3 alerts), brought in with an `import` block. `terraform plan` shows **no changes**
      after the import, and the state file appears in the bucket.
- [ ] The import ID (`AccountID:BudgetName`) is **not** committed: remove the `import` block
      after the import, or use the `terraform import` command instead.

**Both**
- [ ] `terraform fmt -check -recursive` and `terraform validate` pass in both folders.
- [ ] Every `apply` is confirmed by you in chat first (CLAUDE.md).

## Your steps
1. `bootstrap/`: versions + provider + bucket resources → `init`, `plan`, (you say yes) `apply`.
2. `envs/dev/`: versions + backend + provider → `init`.
3. Budget: write the resource to match the console, add the `import` block, `plan` until it shows
   "1 to import, 0 to add, 0 to change", (yes) `apply`, then remove the `import` block.

**Think first:**
- Chicken and egg: the backend bucket has to exist before any config can store state in it.
  Where does the *bootstrap* config's own state live, and is that OK? (It's tiny and rarely
  changes.)
- `use_lockfile`: Terraform's docs say DynamoDB locking "is deprecated and will be removed in a
  future minor version"
  ([S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3)). What does the
  lock protect against, concretely?
- Your AWS CLI user is `terraform_user` (long-lived access keys). What's the least it needs for
  this task (S3 on one bucket, Budgets)? Does it have MFA?

## Check yourself
```
cd infra/terraform/bootstrap && terraform fmt -check && terraform validate && terraform plan
cd ../envs/dev && terraform init && terraform plan     # after import: "No changes."
aws s3 ls s3://<bucket>/ --recursive                    # the state file (and a .tflock only during runs)
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Two folders, two states: a tiny `bootstrap` that makes the bucket (state on your laptop), and
`envs/dev` whose state goes *into* that bucket. Everything later lives in `envs/dev`.
</details>
<details><summary>Level 2: concept + docs</summary>

- Bucket pieces are separate resources in provider v6: `aws_s3_bucket`,
  `aws_s3_bucket_versioning`, `aws_s3_bucket_server_side_encryption_configuration`,
  `aws_s3_bucket_public_access_block`
  ([AWS provider docs](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/s3_bucket)).
- `lifecycle { prevent_destroy = true }`
  ([Terraform: lifecycle](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)).
- Backend block arguments: `bucket`, `key`, `region`, `use_lockfile`, `encrypt`
  ([S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3)). The backend
  block can't use variables.
- Import: [`import` blocks](https://developer.hashicorp.com/terraform/language/import); the
  budget's import ID is `AccountID:BudgetName` (provider docs, "Import").
</details>
<details><summary>Level 3: shape</summary>

```
infra/terraform/
  bootstrap/
    versions.tf   terraform { required_version, required_providers aws ~> 6.75 }
    main.tf       provider "aws" { region } ; s3 bucket + versioning + SSE + public access block
                  (bucket has lifecycle { prevent_destroy = true })
    outputs.tf    bucket name
  envs/dev/
    versions.tf   same pins + backend "s3" { bucket, key = "dev/terraform.tfstate",
                                             region, use_lockfile = true, encrypt = true }
    providers.tf  provider "aws" { region, default_tags { tags = { project = "seatrush" } } }
    budget.tf     resource "aws_budgets_budget" "monthly" { ... 3 notification blocks ... }
```
</details>

## Out of scope (next tasks)
- `modules/`: created when a second environment or a repeated block needs one.
- ECR + GitHub OIDC role (D4), EC2 (D5), deploy (D6), Packer AMI + CloudWatch (D7).
- Moving off long-lived keys to IAM Identity Center: worth doing, separate task.

## Notes
<!-- notes:start -->
(Claude writes here in watch mode.)
<!-- notes:end -->
