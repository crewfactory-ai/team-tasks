# 0006. Pull request previews on Lightsail

- Status: accepted
- Date: 2026-12-09

## Context

Work reaches `master` through pull requests from feature branches. Before a pull request is merged,
the team wants it running somewhere with its own URL, so that it can be tested from outside,
by people or by a test agent.

## Decision

- `.github/workflows/ci.yml` runs `ruff`, `pytest` and a CDK synth on every push and every pull
  request into `master`.
- `.github/workflows/preview.yml` runs on each pull request into `master`, and again on each new
  commit, when its branch is in this repository; a pull request from a fork gets CI but no
  preview. It builds the `Dockerfile` and runs it on its own Amazon Lightsail container service,
  `team-tasks-pr-<n>` in `eu-central-1` (power `nano`, one node), at the HTTPS URL Lightsail gives
  the service.
- The service is an AWS CDK stack in TypeScript, `TeamTasksPreview-pr-<n>` (`infra/`). The image
  is pushed to the service's own registry and deployed with the Lightsail CLI, so the deployment
  is not part of the stack.
- The workflow waits for `/healthz`, then posts the URL on the pull request and records it as a
  GitHub deployment in the environment `preview-pr-<n>`. A test agent reads the URL from the
  `deployment_status` event or from the deployments API.
- Closing the pull request deletes the stack. `.github/workflows/preview-cleanup.yml` deletes,
  once a day, previews of closed pull requests and previews not deployed for 7 days.
- GitHub Actions reaches AWS through OIDC with the role `team-tasks-github-preview`. The AWS
  account ID is the repository secret `AWS_ACCOUNT_ID`, not written in this public repository.
  CDK in this account and region is bootstrapped with an execution policy that allows only
  Lightsail.
- Each preview starts with an empty SQLite database, which a new deployment resets.
- The checks `lint`, `test` and `preview-deploy` are required before a merge into `master`.

## Consequences

Every open pull request costs a `nano` container service, about 7 USD a month billed by the hour.
A preview has no data until a test creates it. Anyone who can push a branch can run code with the
preview role, which can only manage Lightsail in `eu-central-1`. Production deployment is a
separate decision.
