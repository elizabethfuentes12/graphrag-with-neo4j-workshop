# AGENTS.md

Workshop repo: six modules of Jupyter notebooks that build a hotel knowledge graph in Neo4j and a
grounded booking agent on Amazon Bedrock and AgentCore. `README.md` explains the modules; each
`notebooks/NN-*/README.md` explains its folder. Python 3.11+ with `uv`, `neo4j` 6.2.0,
`neo4j-graphrag` 1.18.0, `strands-agents` 1.69.0 (runtime package), `bedrock-agentcore` 1.30.0,
AWS region `us-east-1`.

## Commands

Run from `notebooks/` unless noted. Setup, `verify_setup.py` and `prepare_graph.py` need AWS and Neo4j.

```bash
cd notebooks && uv venv && uv pip install -r requirements.txt   # workshop dependencies
cd notebooks && uv run python ../setup/verify_setup.py          # must report all checks passed before Module 1
cd notebooks && uv run python 02-connected-context/prepare_graph.py --check-only   # readiness report, no rebuild
cd notebooks && uv run jupyter lab                               # run notebooks interactively
python3 -m py_compile setup/*.py notebooks/*/*.py                # offline syntax check
python3 -c "import tomllib; tomllib.load(open('notebooks/workshop/pyproject.toml','rb'))"   # offline manifest check
```

Costs money or changes AWS, so run only when asked:

```bash
cd notebooks && uv pip install nbconvert nbformat ipykernel
cd notebooks && uv run python ../setup/run_notebooks.py --list           # no cost: lists notebooks
cd notebooks && uv run python ../setup/run_notebooks.py --modules 1-3    # live Bedrock and Neo4j calls
cd notebooks && uv run python ../setup/run_notebooks.py --modules 4,5 --include-deploy   # creates AWS resources
```

## Gotchas

- `notebooks/workshop/` is the shared package every notebook imports. Its install path is
  `notebooks/requirements.txt`; `pyproject.toml` lists the same packages with lower bounds.
- `prepare_graph.py --rebuild` clears the whole graph. Module 1 uses the additive path on purpose
  so it never deletes what a participant built.
- The lambda and runtime packages are pinned on purpose. `notebooks/04-production-agent/lambda_tools/requirements.txt`
  and `notebooks/05-agentcore-deploy/runtime_app/agent_requirements.txt` are built into deployment
  artifacts and must not float. Keep `neo4j` and `neo4j-graphrag` in step between the two.
- `boto3` and `botocore` are left out of `lambda_tools/requirements.txt` because the Lambda Python
  runtime ships them. Do not add them back.
- `neo4j-rust-ext` is left out of the Lambda requirements on purpose: it is a compiled artifact.
- Native dependencies are installed as Linux ARM64 wheels, the way `5.1_deploy.ipynb` does it
  (`uv pip install --python-platform aarch64-manylinux2014`). Do not install them for the host platform.
- `fixtures.py` holds the hero constants that Module 3 and `verify_setup.py` depend on.
  Import them; never copy them into another file.
- `workshop-content/content/*.md` quotes the notebooks and the setup steps. Changing a notebook
  cell, file name or command means updating the matching page in the same change.
- `notebooks/workshop/fixtures/hotel_ids.json` is package data read through `importlib.resources`.
  Keep it in the folder.

## Conventions

- Notebooks resolve paths from three launch directories (repo root, `notebooks/`, module folder).
  Keep that working when you change path setup. `WORKSHOP_NOTEBOOKS_DIR` covers other launchers.
- Region: read it with `aws_region()` from `notebooks/workshop/aws_region.py`, not a hard-coded string.
- Lambda code ships as zip assets. Never add Docker: no `DockerImageFunction`, no bundling images.

## Boundaries

- Always: run `python3 -m py_compile` on the files you touch and `run_notebooks.py --list` after
  changing the notebook registry. Update the module `README.md` when a file's purpose changes.
- Ask first: adding or changing a dependency pin; renaming a notebook, cell, file or CLI flag that
  the README or workshop pages quote; running notebooks 4 or 5 or any `--include-deploy` run;
  `prepare_graph.py --rebuild`.
- Never: commit `.env`, credentials, account IDs or ARNs; hand-edit `static/neo4j-hotel-graph.dump`;
  change `.github/workflows`; add Docker.
