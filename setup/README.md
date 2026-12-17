# Setup

This folder contains the participant-facing setup check and the cleanup script. Run the check after the
Neo4j dump has been restored, the notebook dependencies are installed, and the
required AWS and Neo4j environment variables are set.

## Quick start

```bash
cd notebooks
uv venv && uv pip install -r requirements.txt
uv run python ../setup/verify_setup.py
```

Continue to Module 1 only when it reports that all checks passed.

## Scripts, by importance and frequency

1. `verify_setup.py` — **required; run once per environment, and again after
   changing credentials, Neo4j, AWS region, or Bedrock model access.** Verifies
   Python dependencies, the AWS identity, Neo4j connectivity and expected graph
   data, embedding access, and chat-model access.

2. `cleanup.py` — **run it when you finish Modules 4 and 5.** Lists the Gateway,
   Memory, Lambdas, Runtime, secrets, code bucket and IAM roles the workshop creates, and deletes
   the ones tagged `WorkshopResource=graphrag-with-neo4j` with `--yes`. Without `--yes` it only lists them.
Module 4 resources created before the tag was added are untagged. `cleanup.py` skips them and prints `Skipped`; delete those in the console.

Maintenance and release tooling deliberately lives under the ignored
`workfolder/maintenance/` tree so it does not complicate the workshop setup.
