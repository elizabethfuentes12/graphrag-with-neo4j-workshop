# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Delete the AWS resources that Modules 4 and 5 create.

Matches the fixed names the notebooks use. Without --yes it only lists them.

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
GATEWAY_NAME = "hotel-booking-gateway"
MEMORY_PREFIX = "hotel_booking_memory-"  # list_memories returns name + "-<suffix>"
RUNTIME_NAME = "GraphRagBookingAgent"
LAMBDA_NAMES = ["hotel-booking-search-hotel-knowledge", "hotel-booking-graph-query"]
SECRET_NAME = "neo4j-ws-retrieval"
ECR_REPO = "workshop-graphrag-booking-agent"  # Module 5 container path only
CODEBUILD_PROJECT = "bedrock-agentcore-graphragbookingagent-builder"  # Module 5 container path only
ROLE_NAMES = [
    "workshop-hotel-lambda-role",
    "workshop-hotel-gateway-role",
    "workshop-graphrag-runtime-role",
]
MISSING = {"ResourceNotFoundException", "NoSuchEntity", "RepositoryNotFoundException"}


def paginate(client, operation, key, **kwargs):
    for page in client.get_paginator(operation).paginate(**kwargs):
        yield from page.get(key, [])


def ignore_missing(delete, **kwargs):
    try:
        delete(**kwargs)
    except ClientError as error:
        if error.response["Error"]["Code"] not in MISSING:
            raise


def delete_role(iam, name):
    for policy in paginate(iam, "list_attached_role_policies", "AttachedPolicies", RoleName=name):
        iam.detach_role_policy(RoleName=name, PolicyArn=policy["PolicyArn"])
    for policy_name in paginate(iam, "list_role_policies", "PolicyNames", RoleName=name):
        iam.delete_role_policy(RoleName=name, PolicyName=policy_name)
    iam.delete_role(RoleName=name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--yes", action="store_true", help="delete the resources (default: only list them)")
    if not parser.parse_args().yes:
        print(f"Would delete in {REGION}:")
        for name in [RUNTIME_NAME, MEMORY_PREFIX + "*", GATEWAY_NAME, *LAMBDA_NAMES, SECRET_NAME,
                     ECR_REPO, CODEBUILD_PROJECT, *ROLE_NAMES]:
            print(f"  {name}")
        print("Re-run with --yes to delete.")
        return

    agentcore = boto3.client("bedrock-agentcore-control", region_name=REGION)
    for runtime in paginate(agentcore, "list_agent_runtimes", "agentRuntimes"):
        if runtime["agentRuntimeName"] == RUNTIME_NAME:
            ignore_missing(agentcore.delete_agent_runtime, agentRuntimeId=runtime["agentRuntimeId"])
    for memory in paginate(agentcore, "list_memories", "memories"):
        if memory["id"].startswith(MEMORY_PREFIX):
            ignore_missing(agentcore.delete_memory, memoryId=memory["id"])
    for gateway in paginate(agentcore, "list_gateways", "items"):
        if gateway["name"] == GATEWAY_NAME:
            gateway_id = gateway["gatewayId"]
            for target in paginate(agentcore, "list_gateway_targets", "items", gatewayIdentifier=gateway_id):
                agentcore.delete_gateway_target(gatewayIdentifier=gateway_id, targetId=target["targetId"])
            agentcore.delete_gateway(gatewayIdentifier=gateway_id)

    lambda_client = boto3.client("lambda", region_name=REGION)
    for name in LAMBDA_NAMES:
        ignore_missing(lambda_client.delete_function, FunctionName=name)

    secrets = boto3.client("secretsmanager", region_name=REGION)
    ignore_missing(secrets.delete_secret, SecretId=SECRET_NAME, ForceDeleteWithoutRecovery=True)
    ignore_missing(boto3.client("ecr", region_name=REGION).delete_repository,
                   repositoryName=ECR_REPO, force=True)
    ignore_missing(boto3.client("codebuild", region_name=REGION).delete_project, name=CODEBUILD_PROJECT)

    iam = boto3.client("iam")
    for name in ROLE_NAMES:
        ignore_missing(delete_role, iam=iam, name=name)
    print("Cleanup finished. Check the console for anything left behind.")


if __name__ == "__main__":
    main()
