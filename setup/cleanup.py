# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Delete the AWS resources that Modules 4 and 5 create.

Matches the fixed names the notebooks use. A resource is deleted only if it
carries the WorkshopResource=graphrag-with-neo4j tag, the same gate as the
Module 5.1 teardown. Untagged resources are skipped and listed as such. Without
--yes it only lists the candidates.

    cd notebooks
    uv run python ../setup/cleanup.py        # list
    uv run python ../setup/cleanup.py --yes  # delete
"""

import argparse
import sys
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

NOTEBOOKS = Path(__file__).resolve().parent.parent / "notebooks"
if str(NOTEBOOKS) not in sys.path:
    sys.path.insert(0, str(NOTEBOOKS))

from workshop.aws_region import aws_region  # noqa: E402

REGION = aws_region()
TAG_KEY = "WorkshopResource"
TAG_VALUE = "graphrag-with-neo4j"
GATEWAY_NAME = "hotel-booking-gateway"
MEMORY_PREFIX = "hotel_booking_memory-"  # list_memories returns name + "-<suffix>"
RUNTIME_NAME = "GraphRagBookingAgent"
LAMBDA_NAMES = ["hotel-booking-search-hotel-knowledge", "hotel-booking-graph-query"]
SECRET_NAME = "neo4j-ws-retrieval"
RUNTIME_SECRET_NAME = "workshop-graphrag-runtime-neo4j"  # Module 5.1 secret
CODE_BUCKET_PREFIX = "workshop-graphrag-code"  # Module 5.1 bucket, plus "-<account>-<region>"
ECR_REPO = "workshop-graphrag-booking-agent"  # Module 5 container path only
CODEBUILD_PROJECT = "bedrock-agentcore-graphragbookingagent-builder"  # Module 5 container path only
ROLE_NAMES = [
    "workshop-hotel-lambda-role",
    "workshop-hotel-gateway-role",
    "workshop-graphrag-runtime-role",
]
MISSING = {
    "ResourceNotFoundException",
    "NoSuchEntity",
    "RepositoryNotFoundException",
    "NoSuchBucket",
    "NoSuchTagSet",
}


def paginate(client, operation, key, **kwargs):
    for page in client.get_paginator(operation).paginate(**kwargs):
        yield from page.get(key, [])


def pairs_to_dict(pairs):
    return {pair.get("Key", pair.get("key")): pair.get("Value", pair.get("value")) for pair in pairs}


def ignore_missing(delete, **kwargs):
    try:
        delete(**kwargs)
    except ClientError as error:
        if error.response["Error"]["Code"] not in MISSING:
            raise


def delete_if_tagged(read_tags, delete, label, **kwargs):
    try:
        tags = read_tags()
    except ClientError as error:
        if error.response["Error"]["Code"] in MISSING:
            return
        raise
    if tags.get(TAG_KEY) != TAG_VALUE:
        print(f"Skipped (no {TAG_KEY}={TAG_VALUE} tag): {label}")
        return
    print(f"Deleting: {label}")
    ignore_missing(delete, **kwargs)


def delete_role(iam, name):
    for policy in paginate(iam, "list_attached_role_policies", "AttachedPolicies", RoleName=name):
        iam.detach_role_policy(RoleName=name, PolicyArn=policy["PolicyArn"])
    for policy_name in paginate(iam, "list_role_policies", "PolicyNames", RoleName=name):
        iam.delete_role_policy(RoleName=name, PolicyName=policy_name)
    iam.delete_role(RoleName=name)


def empty_and_delete_bucket(s3, name):
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=name):
        keys = [{"Key": obj["Key"]} for obj in page.get("Contents", [])]
        if keys:
            s3.delete_objects(Bucket=name, Delete={"Objects": keys})
    s3.delete_bucket(Bucket=name)


def delete_gateway(agentcore, gateway_id):
    for target in paginate(agentcore, "list_gateway_targets", "items", gatewayIdentifier=gateway_id):
        agentcore.delete_gateway_target(gatewayIdentifier=gateway_id, targetId=target["targetId"])
    agentcore.delete_gateway(gatewayIdentifier=gateway_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--yes", action="store_true", help="delete the resources (default: only list them)")
    if not parser.parse_args().yes:
        print(f"Would delete in {REGION} if tagged {TAG_KEY}={TAG_VALUE}:")
        for name in [RUNTIME_NAME, MEMORY_PREFIX + "*", GATEWAY_NAME, *LAMBDA_NAMES, SECRET_NAME,
                     RUNTIME_SECRET_NAME, f"{CODE_BUCKET_PREFIX}-<account-id>-{REGION}",
                     ECR_REPO, CODEBUILD_PROJECT, *ROLE_NAMES]:
            print(f"  {name}")
        print("Re-run with --yes to delete.")
        return

    agentcore = boto3.client("bedrock-agentcore-control", region_name=REGION)
    for runtime in paginate(agentcore, "list_agent_runtimes", "agentRuntimes"):
        if runtime["agentRuntimeName"] == RUNTIME_NAME:
            arn = runtime["agentRuntimeArn"]
            delete_if_tagged(lambda: agentcore.list_tags_for_resource(resourceArn=arn)["tags"],
                             agentcore.delete_agent_runtime, f"Runtime {RUNTIME_NAME}",
                             agentRuntimeId=runtime["agentRuntimeId"])
    for memory in paginate(agentcore, "list_memories", "memories"):
        if memory["id"].startswith(MEMORY_PREFIX):
            arn = memory["arn"]
            delete_if_tagged(lambda: agentcore.list_tags_for_resource(resourceArn=arn)["tags"],
                             agentcore.delete_memory, f"Memory {memory['id']}", memoryId=memory["id"])
    for gateway in paginate(agentcore, "list_gateways", "items"):
        if gateway["name"] == GATEWAY_NAME:
            arn = gateway["gatewayArn"]
            delete_if_tagged(lambda: agentcore.list_tags_for_resource(resourceArn=arn)["tags"],
                             delete_gateway, f"Gateway {GATEWAY_NAME}",
                             agentcore=agentcore, gateway_id=gateway["gatewayId"])

    lambda_client = boto3.client("lambda", region_name=REGION)
    for name in LAMBDA_NAMES:
        delete_if_tagged(lambda: lambda_client.get_function(FunctionName=name).get("Tags", {}),
                         lambda_client.delete_function, f"Lambda {name}", FunctionName=name)

    secrets = boto3.client("secretsmanager", region_name=REGION)
    for name in [SECRET_NAME, RUNTIME_SECRET_NAME]:
        delete_if_tagged(lambda: pairs_to_dict(secrets.describe_secret(SecretId=name).get("Tags", [])),
                         secrets.delete_secret, f"Secret {name}",
                         SecretId=name, ForceDeleteWithoutRecovery=True)

    ecr = boto3.client("ecr", region_name=REGION)

    def read_ecr_tags():
        arn = ecr.describe_repositories(repositoryNames=[ECR_REPO])["repositories"][0]["repositoryArn"]
        return pairs_to_dict(ecr.list_tags_for_resource(resourceArn=arn)["tags"])

    delete_if_tagged(read_ecr_tags, ecr.delete_repository, f"ECR {ECR_REPO}",
                     repositoryName=ECR_REPO, force=True)

    codebuild = boto3.client("codebuild", region_name=REGION)

    def read_codebuild_tags():
        projects = codebuild.batch_get_projects(names=[CODEBUILD_PROJECT])["projects"]
        return pairs_to_dict(projects[0].get("tags", [])) if projects else {}

    delete_if_tagged(read_codebuild_tags, codebuild.delete_project, f"CodeBuild {CODEBUILD_PROJECT}",
                     name=CODEBUILD_PROJECT)

    s3 = boto3.client("s3", region_name=REGION)
    account = boto3.client("sts").get_caller_identity()["Account"]
    bucket = f"{CODE_BUCKET_PREFIX}-{account}-{REGION}"
    delete_if_tagged(lambda: pairs_to_dict(s3.get_bucket_tagging(Bucket=bucket)["TagSet"]),
                     empty_and_delete_bucket, f"S3 bucket {bucket}", s3=s3, name=bucket)

    iam = boto3.client("iam")
    for name in ROLE_NAMES:
        delete_if_tagged(lambda: pairs_to_dict(iam.get_role(RoleName=name)["Role"].get("Tags", [])),
                         delete_role, f"IAM role {name}", iam=iam, name=name)
    print("Cleanup finished. Check the console for anything left behind.")


if __name__ == "__main__":
    main()
