# AGENTS.md

## Project overview

GraphRAG workshop on AWS: a Neo4j hotel knowledge graph, retrieval tools (semantic, full-text,
graph-enriched, Text2Cypher), a grounded Strands booking agent, AgentCore Gateway and Memory,
AgentCore Runtime, and Neo4j agent memory. Modules live in `notebooks/01-*` to `notebooks/06-*`.

## Layout

- `notebooks/` — the module notebooks, plus `requirements.txt` (participant dependencies).
- `notebooks/workshop/` — shared Python package (`uv.lock`, `pyproject.toml`).
- `notebooks/04-production-agent/lambda_tools/` — Lambda code, pinned in its own `requirements.txt`.
- `setup/` — `verify_setup.py` (run first) and `cleanup.py` (deletes Module 4 and 5 resources).
- `workshop-content/` — the public copy of the Workshop Studio content.
- `static/` — data and images. `static/cfn/` and `static/iam_policy.json` are git-ignored, owned by Workshop Studio.

## Setup and commands

```bash
cd notebooks
uv venv && uv pip install -r requirements.txt
uv run python ../setup/verify_setup.py       # must report all checks passed
uv run python ../setup/cleanup.py            # list Module 4-5 resources
uv run python ../setup/cleanup.py --yes      # delete them
cd workshop && uv lock                       # after editing pyproject.toml
```

Syntax check: `python -m py_compile notebooks/workshop/*.py setup/*.py`.
Notebook JSON check: `python -c "import json,sys;json.load(open(sys.argv[1]))" <file.ipynb>`.

## Conventions

- Region is `us-east-1`. Python 3.12+.
- Dependencies are pinned. `notebooks/workshop/uv.lock` is the reference set that the notebooks
  and the Module 5 runtime are verified on. Bump the pins together and re-run Modules 1-4.
- Clear notebook outputs before committing (`jupyter nbconvert --clear-output`).
- Lambdas are arm64 zip packages. Do not add Docker.
- Module 4 reads the Neo4j password from Secrets Manager. Do not pass it as an environment variable.

## Security

Never commit `.env`, credentials, or AWS account IDs. Use `<account-id>` or `AWS_PROFILE` in docs.
