# infra

AWS CDK (TypeScript) for the pull request previews ([ADR 0006](../docs/adr/0006-pull-request-previews.md)).
Region `eu-central-1`. The account is the one of your AWS credentials; in GitHub Actions its ID is
the repository secret `AWS_ACCOUNT_ID`. Below, `<account-id>` stands for it.

| Stack | Content | Deployed by |
| --- | --- | --- |
| `TeamTasksCiAccess` | The role `team-tasks-github-preview`, assumed by GitHub Actions through OIDC | Hand, once |
| `TeamTasksPreview-pr-<n>` | The Lightsail container service `team-tasks-pr-<n>` | `.github/workflows/preview.yml` |

## Check

```sh
npm ci
npm run build
npx cdk synth -c pr=1
```

## One-time setup

Done on 2026-12-09; repeat only in a new account or region. Needs admin credentials.

```sh
# 1. A CloudFormation execution policy that allows only Lightsail
#    (and reading the bootstrap version, which every CDK template checks).
aws iam create-policy --policy-name cdk-exec-lightsail-only --policy-document '{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "lightsail:*", "Resource": "*",
      "Condition": { "StringEquals": { "aws:RequestedRegion": "eu-central-1" } } },
    { "Effect": "Allow", "Action": "ssm:GetParameters",
      "Resource": "arn:aws:ssm:eu-central-1:<account-id>:parameter/cdk-bootstrap/hnb659fds/version" }
  ]
}'

# 2. Bootstrap CDK with it.
npx cdk bootstrap aws://<account-id>/eu-central-1 \
  --cloudformation-execution-policies arn:aws:iam::<account-id>:policy/cdk-exec-lightsail-only

# 3. The role stack creates IAM, which the bootstrap policy does not allow,
#    so deploy its template with your own credentials.
npx cdk synth TeamTasksCiAccess --quiet
aws cloudformation deploy --region eu-central-1 --stack-name TeamTasksCiAccess \
  --template-file cdk.out/TeamTasksCiAccess.template.json --capabilities CAPABILITY_NAMED_IAM
```

The account already had the GitHub OIDC provider (`token.actions.githubusercontent.com`); the
stack references it and does not create it.

## By hand

```sh
npx cdk deploy -c pr=42 TeamTasksPreview-pr-42
aws cloudformation delete-stack --region eu-central-1 --stack-name TeamTasksPreview-pr-42
```
