import { CfnOutput, Duration, Stack, type StackProps } from "aws-cdk-lib";
import * as iam from "aws-cdk-lib/aws-iam";
import type { Construct } from "constructs";

export interface CiAccessStackProps extends StackProps {
  /**
   * The start of the OIDC `sub` claim of the GitHub repository allowed to assume the role.
   * This repository uses immutable subjects: `repo:<owner>@<owner id>/<name>@<repo id>`
   * (`gh api repos/<owner>/<name>/actions/oidc/customization/sub`).
   */
  githubSubjectPrefix: string;
}

/** The role the GitHub Actions workflows assume through OIDC. */
export class CiAccessStack extends Stack {
  constructor(scope: Construct, id: string, props: CiAccessStackProps) {
    super(scope, id, props);

    // The account already has the GitHub OIDC provider; reference it, do not create it.
    const provider = iam.OpenIdConnectProvider.fromOpenIdConnectProviderArn(
      this,
      "GitHub",
      `arn:aws:iam::${this.account}:oidc-provider/token.actions.githubusercontent.com`,
    );

    const role = new iam.Role(this, "PreviewDeployRole", {
      roleName: "team-tasks-github-preview",
      description: "GitHub Actions in team-tasks: deploy and delete pull request previews",
      maxSessionDuration: Duration.hours(1),
      assumedBy: new iam.WebIdentityPrincipal(provider.openIdConnectProviderArn, {
        StringEquals: { "token.actions.githubusercontent.com:aud": "sts.amazonaws.com" },
        StringLike: {
          "token.actions.githubusercontent.com:sub": [
            // Pull request runs (deploy, delete on close)...
            `${props.githubSubjectPrefix}:pull_request`,
            // ...and the scheduled cleanup, which runs on the default branch.
            `${props.githubSubjectPrefix}:ref:refs/heads/master`,
          ],
        },
      }),
    });

    // cdk deploy: assume the bootstrap roles. What those may create is limited by the
    // execution policy given to `cdk bootstrap` (Lightsail only; see infra/README.md).
    role.addToPolicy(
      new iam.PolicyStatement({
        actions: ["sts:AssumeRole"],
        resources: [`arn:aws:iam::${this.account}:role/cdk-hnb659fds-*-${this.account}-${this.region}`],
      }),
    );

    // Push the image, deploy it, and watch it come up.
    role.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          "lightsail:CreateContainerServiceRegistryLogin",
          "lightsail:RegisterContainerImage",
          "lightsail:CreateContainerServiceDeployment",
          "lightsail:GetContainerServices",
          "lightsail:GetContainerServiceDeployments",
          "lightsail:GetContainerImages",
          "lightsail:GetContainerLog",
        ],
        resources: ["*"],
        conditions: { StringEquals: { "aws:RequestedRegion": this.region } },
      }),
    );

    // Delete previews. The stack's own CloudFormation role deletes the service.
    role.addToPolicy(
      new iam.PolicyStatement({
        actions: ["cloudformation:DescribeStacks", "cloudformation:DeleteStack"],
        resources: [`arn:aws:cloudformation:${this.region}:${this.account}:stack/TeamTasksPreview-pr-*/*`],
      }),
    );
    role.addToPolicy(
      new iam.PolicyStatement({ actions: ["cloudformation:ListStacks"], resources: ["*"] }),
    );

    new CfnOutput(this, "RoleArn", { value: role.roleArn });
  }
}
