# D6 — Deploy from CI over SSM, `make` targets   ★★★

**Goal:** a push to `main` that changes the app builds the image **and** deploys it to the test
server, with no typing on the server. `make` targets cover the rest: apply, destroy, deploy,
tunnel, stop, start.
**Why it matters:** a deploy that only works by hand depends on one person's memory. A scripted
one can be repeated, reviewed and rolled back, also on a server that was created a minute ago.
**Roadmap:** Phase 7 (DevOps), pulled forward (decided 2026-12-18).
**New dependencies:** none.

## Decisions
- **Keep the D5 server while building D6** (Rahil, 2026-12-22). Stop it during breaks. The
  `destroy` check from D5 moves here: the last step deploys to a brand-new server.
- **Proposed, change it if you disagree:**
  - **One script does the deploy**, `infra/deploy/deploy.sh`. It runs on the server and gets the
    commit SHA as input. CI and `make deploy` both send the same script, so there is one way to
    deploy.
  - **One SHA for everything.** Add `compose.yaml`, `compose.prod.yaml` and the deploy script to
    CI's `paths:` filter. Then every change that affects a deploy has an image with the same SHA.
    Today that isn't true: `9d3a7d8` changed `compose.prod.yaml` but has no image.
  - **The existing CI role gets a second policy** for deploying. A separate role would have the
    same trust (any job on `main`), so it wouldn't protect more.
- **Who writes it:** you write the script, the IAM policy and the CI job. I watch and check. The
  `make` targets are plumbing: say "write it" if you'd rather not.

## Done when
**The script**
- [ ] Repeats the D5 steps: compose files at the SHA, `.env` (600) from Parameter Store, ECR
      login, pull, migrate, `up` without building, wait until healthy.
- [ ] Stops at the first error and returns a non-zero exit code. Running it twice is safe.
- [ ] Never prints the password (Run Command keeps the output).

**CI**
- [ ] Policy: `ssm:SendCommand` only with `AWS-RunShellScript` and only on the server tagged
      `Name = seatrush-dev`, plus what's needed to read the result.
- [ ] `deploy` job after `push-image`; only one deploy runs at a time.
- [ ] The job fails when the script fails, and never shows a deploy that didn't happen as
      successful.

**Make**
- [ ] `apply`, `destroy`, `deploy`, `tunnel`, `stop`, `start` for the test server, in `make help`.

**Proof**
- [ ] A small backend change pushed to `main` is live on the server without touching it.
- [ ] A broken deploy turns the job red (try a SHA that has no image).
- [ ] Rollback: deploying the previous SHA works.
- [x] `terraform destroy`: ECR images and the password parameter are still there (2026-12-22: server,
      VPC and disk gone; 3 images and the parameter kept).
- [ ] `apply`, then a deploy to the empty server works with no manual step.

## Your steps
1. **Script:** write `infra/deploy/deploy.sh` and try it on the server by hand first.
2. **Send it from your Mac** with `aws ssm send-command`. This is `make deploy`.
3. **IAM:** add the policy in `infra/terraform/ci/` → `plan` → (yes) `apply`.
4. **CI:** add the `paths:` entries and the `deploy` job → push → watch it.
5. **Break it:** a SHA without an image, then a rollback.
6. **Make targets.**
7. **Fresh server:** `destroy` → check what stayed → `apply` → deploy.

**Think first:**
- `SendCommand` runs as **root** on the server. So who can now become root there, and how?
- If the migration works but the new backend doesn't become healthy, what is running? What does
  that mean for how you write migrations?
- CI pushes while the server is stopped. Should the job be red, or skipped with a clear message?

## Gotchas (checked 2026-12-22)
- **No server = `Success`.** `send-command` to a tag that matches nothing returned status
  `Success`, details `NoInstancesInTag`, `TargetCount 0` (tested). Check the target count.
- **`send-command` doesn't wait.** It returns an ID, and you fetch the result later.
  `aws ssm wait command-executed` checks every 5 seconds and gives up after 20 tries, about
  100 seconds (`aws ssm wait command-executed help`).
- **What the script gets over SSM** (tested on the server): user `root`, `HOME` empty, a working
  folder inside the SSM agent, and `sh` is `dash`, so bash-only syntax fails unless you ask for
  bash.
- **The running stack belongs to `/home/ubuntu`.** Compose named the project `ubuntu` after the
  folder. Deploying from another folder makes a second project with its own empty database, and
  port 8000 is already taken. Pick the folder, and take the old stack down first if it changes.
- **A new server is online before it's ready.** SSM can answer while `user_data.sh` is still
  installing Docker (51 seconds in D5). Look at `cloud-init status`.
- **Full SHA only:** GitHub's raw file links return 404 for a short SHA (tested).
- **Rollback reaches back 3 images**, because the ECR lifecycle rule keeps 3.
- **Don't add `environment:` to the deploy job** without changing the role's trust: "The subject
  claim includes the environment name when the job references an environment"
  ([GitHub OIDC](https://docs.github.com/en/actions/reference/security/oidc)), and your trust
  policy expects `ref:refs/heads/main`.
- **Re-running a job uses the same commit:** "The workflow will also use the same `GITHUB_SHA`"
  ([re-running jobs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)).
  Useful for deploying again to a new server.

## Check yourself
```
bash -n infra/deploy/deploy.sh
actionlint
cd infra/terraform/ci && terraform fmt -check && terraform validate && terraform plan
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

You already ran every step of the script by hand in D5. Write them down in the same order, then
ask of each line: what if it fails, and what if it runs twice?
</details>
<details><summary>Level 2: concept + docs</summary>

- `SendCommand` needs permission on **two** resources, the document and the instance. The
  instance can be limited by tag with `ssm:resourceTag/...`
  ([Run Command setup](https://docs.aws.amazon.com/systems-manager/latest/userguide/run-command-setting-up.html)).
  Put the tag condition only on the instance statement.
- `ssm:GetCommandInvocation` has no resource type, so it needs `"*"`
  ([SSM actions](https://docs.aws.amazon.com/service-authorization/latest/reference/list_awssystemsmanager.html)).
- `send-command` can find the server by tag (`--targets`), so the instance ID, which changes with
  every new server, doesn't have to be stored anywhere.
- `concurrency` lets "only a single job or workflow using the same concurrency group" run at a
  time ([workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)).
</details>
<details><summary>Level 3: shape</summary>

```
deploy.sh <sha>
  stop on any error; check that <sha> was given
  wait until the boot script has finished
  go to the app folder
  download both compose files at <sha>
  write .env with only-owner permissions (password from Parameter Store)
  log in to ECR → pull → migrate → up (no build, wait until healthy)

deploy job (needs push-image, main only, one at a time)
  AWS credentials through OIDC
  send deploy.sh + sha to the server found by tag
  no server found → don't pretend it worked
  wait for the result → print the output → fail if the script failed
```
</details>

## Cost and security
- Server on: about **$0.03/hour**. Stopped: about **$1.46/month** for the disk. **Stop it when
  you take a break.**
- While it's stopped, don't `apply` without reading the plan: a new Ubuntu AMI replaces the
  server and its data.
- After this task, anyone who can push to `main` can run commands as root on the test server.
  Fine for one owner and test data; production needs an approval step.

## Out of scope
- D7: Packer AMI, CloudWatch logs + alarm. Zero-downtime deploys, automatic rollback, HTTPS.

## Notes
<!-- notes:start -->
**Parked 2026-12-22 (Rahil): features first.** Nothing built yet. To resume: `terraform apply` a
new server, then start at step 1. The manual deploy steps are in D5.

**Next step:** step 1, the deploy script.

**Nudge:** which of the commands you ran by hand would behave differently as `root`, with no
`HOME` and in another folder?
<!-- notes:end -->
