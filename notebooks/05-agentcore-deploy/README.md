[< Back to the workshop README](../../README.md)

# Module 5: Deploy to AgentCore Runtime

The grounded booking agent from Module 3.1 runs in the Workshop Studio notebook kernel. The notebook environment holds the Neo4j password, and its AWS credentials authorize the Bedrock calls. This module packages a deployment-oriented version of that agent as a `.zip` file and deploys it to Amazon Bedrock AgentCore Runtime with [direct code deployment](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-code-deploy.html). There is no container image, Dockerfile, ECR repository, or CodeBuild project. It reuses the retrieval code, grounding instructions, and reservation command. It also exposes the command as an agent tool and adds Runtime request handling.

**At a Glance**

- **Goal:** run the booking agent outside Jupyter and invoke it through an AWS API.
- **Neo4j:** The deployed agent reads its credentials from AWS Secrets Manager, then reads hotel data and writes reservation requests. Neo4j checks the maximum-guests rule in the write transaction. A uniqueness constraint on `request_id` prevents duplicate reservation nodes.
- **AWS:** the deployment uses one IAM execution role, one Secrets Manager secret, one private S3 bucket for the code package, and one AgentCore Runtime (`PYTHON_3_13`, ARM64). The agent invokes Claude on Amazon Bedrock through a cross-region inference profile.
- **Result:** a running AgentCore Runtime named `GraphRagBookingAgent`, available through `InvokeAgentRuntime` and tagged for cleanup.

---

## The notebook

| Notebook | What it verifies |
|---|---|
| [`5.1_deploy.ipynb`](5.1_deploy.ipynb) | Deploys the agent and runs five smoke tests against the tools' structured results |

The notebook builds `build/deployment_package.zip` from `runtime_app/`, the shared `workshop` package, and `reservation_command.py`, with dependencies installed as Linux ARM64 wheels by `uv pip install --python-platform aarch64-manylinux2014`. It stores the Neo4j connection in a Secrets Manager secret, uploads the package to a private, TLS-only S3 bucket, creates the execution role, and creates the Runtime with boto3 `create_agent_runtime(agentRuntimeArtifact={"codeConfiguration": ...})`. It then verifies the Runtime tag, runs five smoke tests against the live endpoint, and reads recent Runtime logs through boto3.

The notebook can be launched from the repository root, `notebooks/`, or this
module directory. The package is always built in this module's `build/`
directory.

The cells that create or invoke AWS resources check `DEPLOY_READY` first. They skip when AWS credentials or any of the four Neo4j environment variables are missing. The package build step still runs so you can inspect the `.zip` without deploying.

## Prerequisites

- Module 3.1's grounded booking agent working end to end.
- AWS credentials with permission to create an IAM role (and pass it to AgentCore), a Secrets Manager secret, an S3 bucket, and an AgentCore Runtime. AgentCore reads the package with your credentials, so you also need `s3:GetObject` on the bucket.
- The execution role has no S3 permissions, following the direct deploy execution role on the [AgentCore Runtime permissions page](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-permissions.html). The [Python getting-started guide](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-code-deploy-python.html) also lists S3 access for the execution role, so if the Runtime cannot read the package, add `s3:GetObject` on the one package object (`arn:aws:s3:::<bucket>/<key>`) to the role.
- If you ran the container version of this module before, delete the old `GraphRagBookingAgent` Runtime first. The notebook updates a Runtime with that name in place.
- `uv` on the `PATH`. No Docker is needed.
- The same four `NEO4J_*` values every other module reads from `.env`.

## Files in this folder

| File | Purpose |
|---|---|
| `5.1_deploy.ipynb` | The module notebook |
| `runtime_app/` | The agent source: `booking_agent.py` and the pinned `agent_requirements.txt` |
| `build/` | Created by the notebook and ignored by git. Holds `deployment_package.zip`, which also records the git commit in `BUILD_INFO.txt`. |

## Cleanup

Runtime use, the Secrets Manager secret, and S3 storage can incur AWS charges. This module does not delete its resources automatically. The notebook applies the `WorkshopResource` tag to each resource so you can find and remove them when you finish. At an AWS Workshop Studio event, the account is reclaimed when the event ends.

## The workshop page

`workshop-content/content/05-agentcore-deploy/index.en.md`
