import { CfnOutput, Stack, type StackProps, Tags } from "aws-cdk-lib";
import * as lightsail from "aws-cdk-lib/aws-lightsail";
import type { Construct } from "constructs";

export const previewStackName = (pr: string) => `TeamTasksPreview-pr-${pr}`;
export const previewServiceName = (pr: string) => `team-tasks-pr-${pr}`;

export interface PreviewStackProps extends StackProps {
  pr: string;
}

/**
 * One pull request's preview: an empty Lightsail container service.
 * The workflow pushes the image into the service's registry and deploys it
 * with the Lightsail CLI, so the deployment is not part of this stack.
 */
export class PreviewStack extends Stack {
  constructor(scope: Construct, id: string, props: PreviewStackProps) {
    super(scope, id, props);

    const service = new lightsail.CfnContainer(this, "Service", {
      serviceName: previewServiceName(props.pr),
      power: "nano",
      scale: 1,
    });

    Tags.of(this).add("app", "team-tasks");
    Tags.of(this).add("preview-pr", props.pr);

    new CfnOutput(this, "ServiceName", { value: service.serviceName });
    new CfnOutput(this, "Url", { value: service.attrUrl });
  }
}
