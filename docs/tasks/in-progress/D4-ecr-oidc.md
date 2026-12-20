# D4 — ECR repository + GitHub Actions OIDC; CI pushes the image   ★★★

**Goal:** every push to `main` that passes tests builds the backend image and pushes it to a
private ECR repository. GitHub logs in to AWS with **OIDC** (short-lived credentials, valid for
one job run). No AWS keys are stored in GitHub.
**Why it matters:** D5's EC2 server pulls this image. OIDC is the standard way for CI to reach
AWS without stored keys. `.claude/rules/topics/ci.md` already says "from Phase 7, AWS access
uses OIDC, never stored keys."
**Roadmap:** Phase 7 (DevOps), pulled forward for the AWS test server (decided 2026-12-18).
**New dependencies:** none in the app. New GitHub Actions (pin exact versions, ci.md):
`aws-actions/configure-aws-credentials` **v6.3.3** (2026-12-15), `aws-actions/amazon-ecr-login`
**v2.2.1** (11 Dec), `docker/setup-buildx-action` **v4.4.1**, `docker/build-push-action`
**v7.4.0** (release pages, checked 2026-12-20).

## Decisions (made 2026-12-20)
- **Placement (your choice):**
  - `account/` gets the **GitHub OIDC provider**. It's account-wide, so your other projects
    can reuse it, and it gets no tags.
  - A new **`infra/terraform/ci/`** (own state key `ci/terraform.tfstate`, SeatRush
    `default_tags`) holds the **ECR repo, its lifecycle policy and the CI role**. These must
    outlive the test server: if they lived in `envs/dev`, a destroy would delete your images
    and break CI's push step.
  - `envs/dev` stays the disposable server (D5).
- **Who writes it:** you write the Terraform and the workflow. I watch and put checked examples
  in Notes when you're stuck.
- **Image tag:** the commit SHA (`${{ github.sha }}`). Tags are **immutable**
  (`image_tag_mutability = "IMMUTABLE"`), so an image you deployed can never be silently
  replaced by a different one under the same tag.
- **When CI pushes:** only on `push` to `main`, and only after the test/lint job passes. Never
  on pull requests.

## ⚠️ Gotcha: this repo uses the *new* OIDC subject format
GitHub: "repositories created after July 15, 2026 now use an immutable default subject format"
that "includes both the owner ID and repository ID"
([GitHub OIDC reference](https://docs.github.com/en/actions/reference/security/oidc)).
`rahilbshah/seatrush` was created **2026-12-11** (public GitHub API), so its `sub` claim for a
push to `main` is:
```
repo:rahilbshah@98266707/seatrush@1492324471:ref:refs/heads/main
```
(owner ID and repo ID from `api.github.com/repos/rahilbshah/seatrush`; both are public.)
Most tutorials show the old `repo:OWNER/REPO:ref:...` form, which **won't match** here, and
the role assumption fails with an access error.

## Done when
**Terraform**
- [ ] `account/`: `aws_iam_openid_connect_provider` for `https://token.actions.githubusercontent.com`,
      client ID (audience) `sts.amazonaws.com`. Plan shows only this one addition.
- [ ] `ci/`: own `versions.tf` (backend key `ci/terraform.tfstate`).
- [ ] `ci/`: `aws_ecr_repository` with immutable tags, plus `aws_ecr_lifecycle_policy` that
      keeps only the last few images, to stay under the free storage.
- [ ] `ci/`: an IAM role whose **trust policy** allows `sts:AssumeRoleWithWebIdentity` from
      that provider, with `StringEquals` on **both** `...:aud = sts.amazonaws.com` and
      `...:sub =` the exact `main` subject above.
- [ ] The role's **permissions** are only `ecr:GetAuthorizationToken` (on `*`) plus the
      push actions on **this one repository's ARN**.
- [ ] `ci/` outputs the role ARN and the repository URL.
- [ ] `fmt -check -recursive` and `validate` pass. You confirm every `apply` in chat.

**Workflow**
- [ ] A second job in `.github/workflows/ci.yml`. It has `needs:` on the test job and only runs
      on pushes to `main`. It uses `permissions: id-token: write, contents: read`, assumes the
      role and pushes `<repo-url>:<sha>`.
- [ ] Proof: a push to `main` gives a green run, and `aws ecr describe-images` lists the image
      tagged with that commit SHA.
- [ ] A pull request run does **not** run the push job.

## Your steps
1. `account/`: add the OIDC provider → `plan` (expect 1 to add) → (yes) `apply`.
2. `ci/`: `versions.tf` + ECR repo + lifecycle policy → `init`, `plan`, (yes) `apply`.
3. `ci/`: role + trust policy + permissions policy + outputs → `plan`, (yes) `apply`.
4. Workflow job → push → watch the run → check the image in ECR.

**Think first:**
- The trust policy is the *only* thing stopping **any** GitHub repository in the world from
  assuming your role. GitHub's docs: "you must define at least one condition, so that untrusted
  repositories can't request access tokens for your cloud resources." What happens if you check
  only `aud`?
- Why `StringEquals` on the exact `main` subject instead of `StringLike` on `repo:...:*`?
  (Who can push a branch to your public repo? Who can open a pull request?)
- `ci/` needs the OIDC provider's ARN, but the provider lives in `account/`. How do you get it
  across? Options: a `data "aws_iam_openid_connect_provider"` lookup by URL, or building the ARN
  string. Which one fails loudly if `account/` hasn't been applied?
- A pull request run gets a different `sub`. GitHub uses the `ref:refs/heads/...` form only
  "if the workflow is not triggered by a pull request event", so a PR token wouldn't match your
  trust policy anyway. Why still gate the job on `github.event_name == 'push'`?

## Check yourself
```
cd infra/terraform/account && terraform plan          # after apply: No changes
cd ../ci && terraform init && terraform plan          # after apply: No changes
aws ecr describe-images --repository-name <name> --region ap-south-1 \
  --query 'imageDetails[].[imageTags[0],imageSizeInBytes]' --output table
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

There are three IAM pieces: the **provider** (AWS trusts tokens from GitHub), the **role's
trust policy** (which tokens may become this role), and the **role's permissions** (what the
role may do). Get them right in that order.
</details>
<details><summary>Level 2: concept + docs</summary>

- GitHub's AWS guide: provider URL `https://token.actions.githubusercontent.com`, audience
  `sts.amazonaws.com`, workflow needs `permissions: id-token: write`
  ([GitHub: OIDC in AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)).
- Thumbprint: AWS checks GitHub's certificate against its trusted root CAs, so a thumbprint
  isn't needed ([AWS: OIDC thumbprint](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc_verify-thumbprint.html)).
  In provider 6.75.0, `thumbprint_list` is optional (checked with `terraform providers schema`).
- Push permissions: `ecr:GetAuthorizationToken` on `"*"`. On the repo ARN: the set in the
  [amazon-ecr-login README](https://github.com/aws-actions/amazon-ecr-login): `BatchGetImage`,
  `BatchCheckLayerAvailability`, `CompleteLayerUpload`, `GetDownloadUrlForLayer`,
  `InitiateLayerUpload`, `PutImage`, `UploadLayerPart`.
- Policy JSON in Terraform: `data "aws_iam_policy_document"` or `jsonencode({...})`.
</details>
<details><summary>Level 3: shape</summary>

```
account/oidc.tf     aws_iam_openid_connect_provider "github" { url, client_id_list }
ci/versions.tf      pins + backend key "ci/terraform.tfstate" + provider default_tags
ci/ecr.tf           aws_ecr_repository (IMMUTABLE) + aws_ecr_lifecycle_policy (keep last N)
ci/iam.tf           data provider lookup → trust policy doc → aws_iam_role
                    → permissions policy doc → aws_iam_role_policy
ci/outputs.tf       role_arn, repository_url

ci.yml  job "push-image":
          needs: build ; if: push to main
          permissions: id-token write, contents read
          steps: checkout → configure-aws-credentials (role-to-assume, aws-region)
                 → amazon-ecr-login → setup-buildx → build-push-action (context backend/, push, tags)
```
</details>

## Cost and security
- ECR storage: AWS's pricing page says new ECR customers get "500 MB per month of storage for
  your private repositories for one year"; beyond that its example uses $0.10 per GB-month
  ([ECR pricing](https://aws.amazon.com/ecr/pricing/)). The local image is 326 MB uncompressed.
  ECR stores it compressed, so check the real size after the first push before choosing N.
- `terraform_user` has **AdministratorAccess** with long-lived keys (checked read-only). It's
  fine for now, but it's the biggest risk in the account: a leaked key gives full control.
  Moving to IAM Identity Center is a separate task (below).

## Out of scope (next tasks)
- EC2 pulling the image (D5); deploy over SSM (D6).
- Image scanning, signing, multi-arch builds.
- Moving `terraform_user` off long-lived admin keys (IAM Identity Center + MFA).

## Notes
<!-- notes:start -->
Updated 2026-12-20 23:40 (watch mode)
**Status: image pushed by CI ✅. 2 open items (below)**
- ✅ Step 1 applied by you. State has `aws_iam_openid_connect_provider.github`; `plan` →
  **No changes**. Checked in IAM (read-only): URL `token.actions.githubusercontent.com`,
  client `sts.amazonaws.com`, thumbprint filled in by AWS, no tags.
- ✅ `ci/versions.tf`: pins, backend key `ci/terraform.tfstate`, `default_tags`
  (`Project`, `Component = "ci"`, `ManagedBy`, `Owner`); `fmt` passes.
- ✅ `terraform init` in `ci/`: backend key `ci/terraform.tfstate`, `use_lockfile` and `encrypt`
  on; lock file pins aws 6.75.0.
- ✅ **Step 2 applied by you.** `ci/` state: repo + lifecycle policy; `plan` → **No changes**;
  `ci/terraform.tfstate` in the bucket. Checked in ECR (read-only): `seatrush/backend`,
  `IMMUTABLE`, scan on push `true`, lifecycle rule keeps 3 (`imageCountMoreThan`, `expire`).
  Repository policy removed (not needed in the same account, per
  [ECR repository policies](https://docs.aws.amazon.com/AmazonECR/latest/userguide/repository-policies.html)).
- ✅ **Step 3 applied by you** (23:25; the S3 lock blocked my parallel `plan` during your
  apply, as designed). `plan` → **No changes**. Checked in IAM (read-only): role
  `seatrush-ci-ecr-push` has one attached managed policy `seatrush-ci-ecr-push`, no inline
  policies; stored trust conditions = `aud` `sts.amazonaws.com` + exact `main` `sub`.
  Outputs: `role_arn`, `repository_url`.
- ✅ **Step 4 written** (`push-image` job): `needs: build`; `if:` push to `main`;
  `permissions: id-token: write, contents: read`; checkout → `configure-aws-credentials@v6.3.3`
  (`vars.AWS_ROLE_ARN`, `ap-south-1`) → `amazon-ecr-login@v2.2.1` (private, the default) →
  `setup-buildx-action@v4.4.1` → `build-push-action@v7.4.0` (`context: backend`, `push: true`,
  tag `${{ vars.ECR_REPOSITORY_URL }}:${{ github.sha }}`).
  Checked: **actionlint 1.7.12 passes**; YAML parses; `backend/.dockerignore` exists.
- ✅ Repository variables `AWS_ROLE_ARN` and `ECR_REPOSITORY_URL` created by you.
- ✅ **Proof: CI run 50661076085 on `4620bb4` → `build` success, `push-image` success.**
  `aws ecr describe-images` (read-only) shows the image tagged
  `4620bb40eba261901d9e938afe4e0eeb8a474e44`. **Compressed size 71.09 MB** (local was 326 MB
  uncompressed), so 3 builds ≈ 213 MB, under the 500 MB free storage.

**Open for tomorrow (2 items before D4 is done):**
1. **One push creates 3 entries in ECR**, not 1 (checked with `describe-images`): an **image
   index** (the tagged one, `application/vnd.oci.image.index.v1+json`), the real **image
   manifest** (untagged, 71 MB), and a 25 KB **attestation** manifest
   (`application/vnd.docker.attestation.manifest.v1+json`; buildx adds provenance by default
   ⚠️ unverified, check the build-push-action docs).
   - Your lifecycle rule counts `tagStatus = "any"` and keeps 3 → that may be **only ~1 build**.
   - AWS: an image "referenced by a manifest list ... cannot be expired or archived without the
     manifest list being deleted or archived first"
     ([lifecycle policies](https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html)).
     So the tagged image probably won't break, but how the untagged children are counted isn't
     documented (⚠️ unverified).
   - Options to decide: (a) run a **lifecycle policy preview** (read-only) after a 2nd push to
     see exactly what would expire; (b) switch the rule to `tagStatus = "tagged"` +
     `tagPatternList = ["*"]`, so only tagged builds are counted; (c) turn off provenance in
     `build-push-action`, so each push is one plain image.
2. **"A pull request run does not run the push job"**: not proven yet. Open a small PR and
   check that `push-image` shows as skipped.
Then: tick "Done when", move the task to done, commit.
<!-- notes:end -->
