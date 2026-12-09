import { App } from "aws-cdk-lib";
import { CiAccessStack } from "../lib/ci-access-stack.ts";
import { PreviewStack, previewStackName } from "../lib/preview-stack.ts";

const app = new App();
const env = {
  // The account of the credentials in use (the AWS_ACCOUNT_ID secret in CI), kept out of the repository.
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: app.node.getContext("region") as string,
};

// Deployed once by hand: the role GitHub Actions assumes.
new CiAccessStack(app, "TeamTasksCiAccess", {
  env,
  githubSubjectPrefix: app.node.getContext("githubSubjectPrefix") as string,
});

// Deployed by the preview workflow: `cdk deploy -c pr=42 TeamTasksPreview-pr-42`.
const pr = app.node.tryGetContext("pr") as string | undefined;
if (pr !== undefined) {
  if (!/^[1-9][0-9]*$/.test(pr)) {
    throw new Error(`context "pr" must be a pull request number, got "${pr}"`);
  }
  new PreviewStack(app, previewStackName(pr), { env, pr });
}
