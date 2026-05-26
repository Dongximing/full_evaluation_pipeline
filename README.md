# Full Evaluation Pipeline

A three-stage pipeline for identifying code patches that both **require deep architectural understanding** to solve and **conform well to the codebase's architecture**.

## Overview

```
                    ┌─────────────────────────────┐
  full_dataset.jsonl│  Stage 1: Complexity Judge  │
  ─────────────────>│  (architectural-understanding│
                    │   -evaluation-v4)            │
                    └──────────────┬──────────────┘
                                   │
                                   v
                    ┌─────────────────────────────┐
                    │  Filter by Complexity        │
                    │  (filter_by_complexity.py)   │
                    └──────────────┬──────────────┘
                                   │
                    filtered.jsonl │ (moderate+ only)
                                   v
                    ┌─────────────────────────────┐
                    │  Stage 2: Rubric Generator   │
                    │  (rubric-generation-v11)     │
                    └──────────────┬──────────────┘
                                   │
                              rubric.yaml per issue
                                   │
                                   v
                    ┌─────────────────────────────┐
                    │  Stage 3: Patch Evaluator    │
                    │  (patch-evaluation-v11)      │
                    └──────────────┬──────────────┘
                                   │
                                   v
                         Final results:
                    instances with high complexity
                      AND high arch conformance
```

**Stage 1 — Complexity Judge**: Evaluates how much codebase-specific architectural understanding is required to solve each problem. Produces a verdict per instance: `trivial`, `low`, `moderate`, `high`, or `expert`. This is a cheap filter to identify architecturally interesting problems.

**Filter**: Keeps only instances at or above a configurable threshold (default: `moderate`).

**Stage 2 — Rubric Generator**: For the filtered subset, explores the codebase architecture and generates a structured YAML rubric with prose-based quality anchors. The rubric captures architectural patterns, boundaries, and conventions specific to the codebase, organized into priority-ordered evaluation axes.

**Stage 3 — Patch Evaluator**: Evaluates how well a patch conforms to the generated rubric. Produces a verdict per instance: `High`, `High with concerns`, `Acceptable`, or `Low`. Because rubrics are generated independently, you can evaluate multiple patches (e.g., baseline vs candidate) against the same rubric.

## Setup

### Prerequisites

- Python 3.10+
- Docker
- Claude Code CLI (`npm install -g @anthropic-ai/claude-code`)

### Install

```bash
pip install -r requirements.txt
```

### Configuration

Each stage subdirectory needs a `.env` file with API credentials:

```
ANTHROPIC_BASE_URL=<api_endpoint>
ANTHROPIC_AUTH_TOKEN=<api_key>
ANTHROPIC_DEFAULT_OPUS_MODEL=<model_id>
ANTHROPIC_DEFAULT_SONNET_MODEL=<model_id>
ANTHROPIC_HAIKU_MODEL=<model_id>
```

## Input Format

A JSONL file where each line is a JSON object with these fields:

```json
{"instance_id": "astropy__astropy-13579", "repo": "astropy/astropy", "base_commit": "abc123def", "patch": "diff --git a/...", "problem_statement": "Description of the issue..."}
```

## Usage

### Repo cache

All stages clone GitHub repositories to evaluate patches against. **Create a single shared repo cache directory at the pipeline root** and pass it to every run via `--cloned-repos`. Repos are stored as bare git clones, so they're compact and fast to create working copies from.

```bash
mkdir -p cloned_repos  # once, at the pipeline root
```

This cache is reused across stages and across experiments — repos are only fetched from GitHub the first time they're needed. Concurrent access is protected by file locks, so parallel runs sharing the same cache are safe.

All steps can also share the same `--experiment-output-dir` directory. Each stage writes to its own subdirectory automatically:

```
<output>/architecture_complexity_judge/<instance_id>/...
<output>/architecture_rubric_generator/<instance_id>/...
<output>/architecture_patch_evaluator/<instance_id>/...
```

### Stage 1: Score architectural complexity

```bash
python architecture_complexity_judge/batch_evaluate.py /path/to/dataset.jsonl \
    --cloned-repos /path/to/cloned_repos \
    --experiment-output-dir /path/to/output \
    --concurrency 1
```

### Filter by complexity

```bash
python filter_by_complexity.py /path/to/dataset.jsonl \
    --experiment-output-dir /path/to/output \
    --min-verdict moderate \
    --output /path/to/filtered.jsonl
```

### Stage 2: Generate rubrics

```bash
python architecture_rubric_generator/batch_generate.py /path/to/filtered.jsonl \
    --cloned-repos /path/to/cloned_repos \
    --experiment-output-dir /path/to/output \
    --concurrency 4
```

### Merge model patches with instance metadata

Before running patch evaluation, merge model-generated patches with the complexity-filtered SWE-bench dataset. The patches JSONL should have `instance_id`, `patch`, and `report` fields. Only instances present in the complexity-filtered file (i.e. instances with rubrics generated) will be included in the output.

```bash
python merge_patches_with_instances.py /path/to/model_patches.jsonl \
    /path/to/complexity_filtered.jsonl \
    -o /path/to/instances_with_patches_merged_for_evaluation.jsonl
```

Optionally restrict to instance IDs in another JSONL file with `--filter-instances`.

### Stage 3: Evaluate patches against rubrics

```bash
python architecture_patch_evaluator/batch_evaluate.py /path/to/instances_with_patches_merged_for_evaluation.jsonl \
    --rubric-dir /path/to/output/architecture_rubric_generator \
    --cloned-repos /path/to/cloned_repos \
    --experiment-output-dir /path/to/output \
    --concurrency 4
```

The `--rubric-dir` points to the rubric generator's output directory. Each instance's `rubric.yaml` is copied into the patch evaluator's issue directory before evaluation. You can run multiple patch evaluator batches against the same rubric directory (e.g., baseline patches and candidate patches).

By default, rubrics are looked up by `instance_id`. If the input JSONL contains a `rubric_directory_key` field, that value is used instead. This is useful when multiple patches share the same rubric (e.g., multiple trajectories for the same instance with compound instance IDs).

### Pairwise Preference Judge (Stage 3 variant)

Instead of absolute scoring, compare two patches head-to-head on the same instance. Uses the same rubrics from Stage 2.

#### Merge patches for pairwise evaluation

Takes two patch JSONL files (baseline and candidate) and merges them with instance metadata:

```bash
python merge_patches_for_pairwise.py /path/to/baseline_patches.jsonl \
    /path/to/candidate_patches.jsonl \
    /path/to/complexity_filtered.jsonl \
    -o /path/to/pairwise_input.jsonl \
    --baseline-label baseline \
    --candidate-label candidate
```

Only instances present in all three files (both patch files and the instances file) are included. Optionally restrict to instance IDs in another JSONL file with `--filter-instances`.

#### Run pairwise evaluation

```bash
python architecture_pairwise_judge/batch_evaluate.py /path/to/pairwise_input.jsonl \
    --rubric-dir /path/to/output/architecture_rubric_generator \
    --cloned-repos /path/to/cloned_repos \
    --experiment-output-dir /path/to/output \
    --concurrency 4
```

A/B assignment is randomized per instance to reduce judge bias. The mapping is recorded in `assignment.json` in each instance directory.

Output per instance: `preference.yaml` with verdict (`A preferred` / `B preferred` / `tie`), preference strength (`strong` / `moderate` / `marginal`), judge confidence, and decisive axis evidence.

#### Monitor pairwise progress

```bash
python pairwise_progress.py /path/to/pairwise_input.jsonl \
    --experiment-output-dir /path/to/output
```

#### View pairwise verdict counts

```bash
python pairwise_verdict_counts.py /path/to/output/architecture_pairwise_judge
```

Reports both raw A/B verdicts and de-randomized model-level verdicts (using `assignment.json`), plus preference strength distribution.

#### Clean up incomplete pairwise instances

```bash
python clean_incomplete_pairwise_instances.py /path/to/output/architecture_pairwise_judge
python clean_incomplete_pairwise_instances.py /path/to/output/architecture_pairwise_judge --dry-run
```

### End-to-end example

From the `full_evaluation_pipeline/` directory, using a shared repo cache and a per-experiment output directory:

```bash
# Stage 1: Run complexity judge
python architecture_complexity_judge/batch_evaluate.py \
    my_experiment/dataset.jsonl \
    --cloned-repos ./cloned_repos \
    --experiment-output-dir my_experiment/output

# Filter: Keep only moderate+ complexity instances
python filter_by_complexity.py \
    my_experiment/dataset.jsonl \
    --experiment-output-dir my_experiment/output \
    --output my_experiment/dataset_complexity_filtered.jsonl

# Stage 2: Generate rubrics for filtered set
python architecture_rubric_generator/batch_generate.py \
    my_experiment/dataset_complexity_filtered.jsonl \
    --cloned-repos ./cloned_repos \
    --experiment-output-dir my_experiment/output

# Merge: Combine model patches with instance metadata
# model_patches.jsonl has: instance_id, patch, report
python merge_patches_with_instances.py \
    my_experiment/model_patches.jsonl \
    my_experiment/dataset_complexity_filtered.jsonl \
    -o my_experiment/instances_with_patches_merged_for_evaluation.jsonl

# Stage 3: Evaluate patches against rubrics
python architecture_patch_evaluator/batch_evaluate.py \
    my_experiment/instances_with_patches_merged_for_evaluation.jsonl \
    --rubric-dir my_experiment/output/architecture_rubric_generator \
    --cloned-repos ./cloned_repos \
    --experiment-output-dir my_experiment/output
```

### Cleaning up incomplete instances

If a batch run is interrupted or individual containers fail, some instance directories may be left in an incomplete state (missing output files). Each stage has a cleanup script so the next run can re-process them cleanly.

All cleanup scripts archive incomplete instances by moving files into an `archive_N` subdirectory within the instance directory. The index increments with each successive failed run (`archive_0`, `archive_1`, etc.), preserving a full history of prior attempts. After archiving, the instance directory contains only `archive_*` subdirectories, so the next batch run sees it as unprocessed and re-runs it.

All cleanup scripts support `--dry-run` to preview what would happen without making changes.

For Stage 1 (complexity judge) — archives instances missing `arch_understanding_complexity.yaml`:

```bash
python clean_incomplete_complexity_instances.py /path/to/output/architecture_complexity_judge
```

For Stage 2 (rubric generation) — archives instances missing `rubric.yaml`:

```bash
python clean_incomplete_rubric_instances.py /path/to/output/architecture_rubric_generator
```

For Stage 3 (patch evaluation) — archives instances missing any of `rubric.yaml`, `evaluation-output-patch.txt`, or `evaluation-patch.yaml`:

```bash
python clean_incomplete_patch_eval_instances.py /path/to/output/architecture_patch_evaluator
```

For pairwise judge — archives instances missing any of `rubric.yaml`, `preference-output.txt`, or `preference.yaml`:

```bash
python clean_incomplete_pairwise_instances.py /path/to/output/architecture_pairwise_judge
```

### Viewing verdict counts

After a batch run completes, use the verdict count scripts to get a summary of results.

For Stage 1 (complexity verdicts: `trivial`, `low`, `moderate`, `high`, `expert`):

```bash
python complexity_verdict_counts.py /path/to/output/architecture_complexity_judge
```

For Stage 3 (scoring verdicts: `High`, `High with concerns`, `Acceptable`, `Low`):

```bash
python scoring_verdict_counts.py /path/to/output/architecture_patch_evaluator
```

For pairwise judge (preference verdicts: `A preferred`, `B preferred`, `tie`):

```bash
python pairwise_verdict_counts.py /path/to/output/architecture_pairwise_judge
```

### Filter by scoring verdict

After Stage 3 completes, filter the dataset to keep only instances that scored at or above a threshold:

```bash
python filter_by_scoring.py /path/to/filtered.jsonl \
    --experiment-output-dir /path/to/output \
    --min-verdict Acceptable \
    --output /path/to/filtered_scoring.jsonl
```

Verdict levels from lowest to highest: `Low`, `Acceptable`, `High with concerns`, `High`. Default threshold is `Acceptable`.

### Monitoring progress

While a batch run is in progress (or after it finishes), check how many instances have completed, are still running or errored, and haven't started yet. All progress scripts print a timestamped summary. Add `--show-instances` to list in-progress or errored instance IDs.

Stage 1 (complexity):

```bash
python complexity_progress.py /path/to/dataset.jsonl \
    --experiment-output-dir /path/to/output
```

Stage 2 (rubric generation):

```bash
python rubric_progress.py /path/to/filtered.jsonl \
    --experiment-output-dir /path/to/output
```

Stage 3 (patch evaluation):

```bash
python patch_eval_progress.py /path/to/patches.jsonl \
    --experiment-output-dir /path/to/output
```

Pairwise judge:

```bash
python pairwise_progress.py /path/to/pairwise_input.jsonl \
    --experiment-output-dir /path/to/output
```

### Complexity vs patch statistics

After Stage 1 completes, compare patch size metrics (additions, deletions, files changed) against complexity verdicts:

```bash
python complexity_vs_patch_stats.py /path/to/dataset.jsonl \
    --experiment-output-dir /path/to/output
```

Prints a per-instance table and per-verdict averages.

### Packaging experiment results

After an experiment completes, package all outputs across stages into a single JSONL file. Each record contains the instance metadata, complexity evaluation, rubric, and patch evaluation results. Instances without rubric or patch evaluation data will have `null` values for those fields.

```bash
python package_experiment.py /path/to/output \
    -o /path/to/experiment_packaged.jsonl
```

Each record contains:

- `instance_id`, `repo`, `base_commit`, `problem_statement`, `gold_patch` — instance metadata
- `complexity_yaml` — full complexity evaluation, `complexity_verdict` — extracted label
- `rubric_yaml` — full generated rubric (null if not generated)
- `model_patch` — the evaluated patch, `report` — model run report
- `evaluation_yaml` — full patch evaluation, `evaluation_verdict` — extracted classification
- `preference_yaml` — full pairwise preference evaluation (null if not run), `preference_verdict` — extracted preference, `preference_strength` — extracted strength, `assignment` — A/B to model mapping

### Experiment overview

After packaging an experiment with `package_experiment.py`, generate a summary of results:

```bash
python experiment_overview.py /path/to/experiment_packaged.jsonl
```

Prints:

- Complexity verdict distribution
- Resolution status (resolved vs unresolved among evaluated instances)
- Evaluation verdicts for all evaluated, resolved-only, and unresolved-only
- Evaluation verdicts broken down by complexity level (all and resolved-only)

## Quick Evaluation (SWE-bench Verified and FeatBench)

For evaluating a new model's patches against either benchmark, you can skip Stages 1 and 2 entirely. Pre-computed complexity verdicts and rubrics are available:

| Benchmark | Directory | Instances | Dataset file |
|---|---|---|---|
| SWE-bench Verified | `20260319_swebenchverified_acjv4_asjv11` | 500 | `swebench_verified_complexity_filtered.jsonl` |
| FeatBench | `20260406_featbench_acjv4_asjv11` | 156 | `featbench_v1_0_complexity_no_filter.jsonl` |

You only need to run Stage 3 (patch evaluation). The steps below use SWE-bench Verified as the example — substitute the directory and dataset file from the table above for FeatBench.

### 1. Prepare the patches JSONL

Parse the experiment's output into a JSONL file with the required fields:

- `instance_id` — the instance ID
- `patch` — the model-generated patch
- `report` — the model run report; should contain a `resolved` boolean (either at the top level or nested under the instance ID) for the experiment overview to break down results by resolution status

Reference parsing scripts are available in this directory:

- `parse_instances_swebench.py` — for SWE-bench experiments copied from EvalHub
- `parse_instances_featbench.py` — for FeatBench experiments copied from EvalHub

### 2. Create the experiment directory

Copy the pre-computed baseline directory, appending the experiment ID:

```bash
cp -r 20260319_swebenchverified_acjv4_asjv11 \
      20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID
```

This gives you all complexity verdicts and rubrics out of the box.

### 3. Copy patches into the experiment directory

The parsing scripts from step 1 write an `instances.jsonl` file inside the experiment directory. Copy this into the new experiment directory:

```bash
cp /path/to/experiment/instances.jsonl \
   20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/
```

### 4. Merge patches with instances

Run the merge script against the experiment's `swebench_verified_complexity_filtered.jsonl` (this file contains all 500 instances despite the name):

```bash
python merge_patches_with_instances.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/your_patches.jsonl \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/swebench_verified_complexity_filtered.jsonl \
    -o 20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/instances_with_patches_merged_for_evaluation.jsonl
```

### 5. Run patch evaluation

```bash
python architecture_patch_evaluator/batch_evaluate.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/instances_with_patches_merged_for_evaluation.jsonl \
    --rubric-dir 20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output/architecture_rubric_generator \
    --cloned-repos ./cloned_repos \
    --experiment-output-dir 20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output \
    --concurrency 4
```

### 6. Monitor progress

While the evaluation is running, check progress and verdict counts:

```bash
python patch_eval_progress.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/instances_with_patches_merged_for_evaluation.jsonl \
    --experiment-output-dir 20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output

python scoring_verdict_counts.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output/architecture_patch_evaluator
```

### 7. Handle interruptions

If you need to stop and restart the evaluation (e.g., to adjust concurrency), first clean up incomplete instances before restarting. Preview what would be archived:

```bash
python clean_incomplete_patch_eval_instances.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output/architecture_patch_evaluator \
    --dry-run
```

Then archive them:

```bash
python clean_incomplete_patch_eval_instances.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output/architecture_patch_evaluator
```

No data is deleted — incomplete instances are moved into `archive_N` subdirectories, preserving all Claude logs and partial output for auditing purposes. The next batch run will re-process archived instances.

### 8. Verify completion

Confirm all instances were fully evaluated by running the clean script with `--dry-run`. If no instances would be archived, all evaluations completed successfully:

```bash
python clean_incomplete_patch_eval_instances.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output/architecture_patch_evaluator \
    --dry-run
```

If any instances failed (e.g., context window limits), archive and re-run them (steps 7 and 5).

### 9. Package results and generate overview

```bash
python package_experiment.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/output \
    -o 20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/experiment_packaged.jsonl

python experiment_overview.py \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/experiment_packaged.jsonl
```

Write the overview output to a README in the experiment directory, and add the experiment results to the top-level `EXPERIMENT_LOG.md`.

### 10. Upload and commit

Tar the experiment directory and upload to HuggingFace:

```bash
tar -czf 20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID.tar.gz \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID/

hf upload PGCodeLLM/code_architect \
    20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID.tar.gz \
    architecture_judge_results/20260319_swebenchverified_acjv4_asjv11__YOUR_EXPERIMENT_ID.tar.gz \
    --repo-type dataset
```

Commit and push the updated `EXPERIMENT_LOG.md` to git.

## Experiment Analysis Skills

After experiments complete, use these Claude Code skills to analyze results and identify trends. These are invoked directly in Claude Code (no Docker required) and produce markdown reports.

### Prerequisites

Skills must be installed to `~/.claude/skills/`:

```bash
cp -r experiment_insights/skills/experiment-insights-v1 ~/.claude/skills/
cp -r experiment_insights/skills/experiment-comparison-v1 ~/.claude/skills/
```

### Single-Experiment Insights

Analyzes all `evaluation-patch.yaml` files from a completed Stage 3 run and identifies trends: what the model does well, what it struggles with, gap patterns, pattern/boundary violations, and outliers.

```
/experiment-insights-v1 path/to/experiment/output/architecture_patch_evaluator
```

Writes `experiment_insights.md` to the experiment directory (parent of the input path). The report contains:

- Verdict distribution
- Recurring strengths and weaknesses (clustered into themes)
- Gap taxonomy ranked by frequency
- Pattern conformance (most violated vs preserved)
- Boundary respect analysis
- Scope vs verdict correlation
- Notable outliers
- Actionable recommendations

### Cross-Experiment Comparison

Compares 2+ experiments on the same benchmark to answer: "Did model B improve over model A?" Requires `experiment_insights.md` to already exist for each experiment.

```
/experiment-comparison-v1 path/to/baseline/output/architecture_patch_evaluator path/to/candidate/output/architecture_patch_evaluator
```

Uses a hybrid approach:

1. Reads pre-generated `experiment_insights.md` files for high-level theme comparison
2. Drills into raw `evaluation-patch.yaml` files for instance-level verdict shift evidence (handles non-overlapping instance sets)

Writes `experiment_comparison.md` to the baseline experiment directory. The report contains:

- Verdict shift summary (apples-to-apples on shared instances)
- Coverage analysis (shared, baseline-only, candidate-only instances)
- Improvements: weaknesses that were fixed, with instance-level evidence
- Regressions: new weaknesses introduced
- Persistent weaknesses and whether severity changed
- Instance-level verdict change table
- Actionable takeaways

### Typical Workflow

```bash
# 1. Run insights on each experiment after Stage 3 completes
/experiment-insights-v1 experiment_A/output/architecture_patch_evaluator
/experiment-insights-v1 experiment_B/output/architecture_patch_evaluator

# 2. Compare experiments
/experiment-comparison-v1 experiment_A/output/architecture_patch_evaluator \
    experiment_B/output/architecture_patch_evaluator
```

## How It Works

### Repo Caching

All stages use a shared `--cloned-repos` directory to avoid re-downloading repositories from GitHub. Repos are stored as bare git clones. For each issue, an independent working clone is created from the cached bare repo, so parallel containers never share repo state. Concurrent access to the cache is protected by file locks.

### Docker Isolation

Each issue is processed inside its own Docker container. The container receives:

- The issue directory (mounted as a volume) containing `instance.json`, `problem_statement.txt`, and (for patch evaluation) `patch.diff` and `rubric.yaml`
- A working repo clone checked out at the base commit
- API credentials via `--env-file`

The container runs Claude Code with the appropriate skill, writes output files into the issue directory, and the host cleans up the repo clone after the container exits.

### Parallelism

All batch scripts accept `--concurrency N` to run multiple Docker containers in parallel. Default is `1` (sequential). Each container gets its own independent repo clone, so parallel execution is safe.

### Rubric Generation (Stage 2)

Inside the container, Claude Code runs the `architectural-rubric-generation-v11` skill, which:

1. Reads the problem statement and scans the project structure
2. Dispatches an Explore subagent to thoroughly analyze the codebase architecture (patterns, boundaries, styles — each with confidence scores)
3. Derives priority-ordered evaluation axes from patterns with ≥0.6 confidence
4. Dispatches a subagent to write `rubric.yaml` with prose-based quality anchors

The rubric contains no numeric scoring — only prose descriptions of ideal and poor conformance for each axis, grounded in evidence from the specific codebase.

### Patch Evaluation (Stage 3)

Inside the container, Claude Code runs the `patch-evaluation-v11` skill, which:

1. Reads the problem statement, patch, and rubric; identifies scaffolding files to exclude
2. Dispatches an Explore subagent to verify architectural patterns in the codebase
3. Evaluates each rubric axis in parallel (one subagent per axis)
4. Synthesizes results with blast-radius tracing on primary axes and cross-axis calibration
5. Writes `evaluation-patch.yaml` with a categorical verdict

Verdict logic is anchored to primary axes only:

- **High**: No primary-axis violations, empty gaps
- **High with concerns**: No primary-axis violations, non-empty gaps (minor divergences)
- **Acceptable**: Primary-axis deviation that is contained or justified
- **Low**: Significant structural violation or pattern bypass

## Directory Structure

```
full_evaluation_pipeline/
├── README.md
├── requirements.txt                     # Host-side Python dependencies
├── filter_by_complexity.py              # Filter between Stage 1 and Stage 2
├── merge_patches_with_instances.py     # Merge model patches with complexity-filtered instances
├── filter_by_scoring.py                 # Filter by Stage 3 scoring verdict
├── complexity_verdict_counts.py         # Summarize Stage 1 verdicts
├── scoring_verdict_counts.py            # Summarize Stage 3 verdicts
├── complexity_progress.py               # Monitor Stage 1 batch progress
├── rubric_progress.py                   # Monitor Stage 2 batch progress
├── patch_eval_progress.py               # Monitor Stage 3 batch progress
├── complexity_vs_patch_stats.py         # Patch stats vs complexity verdicts
├── package_experiment.py               # Package all stage outputs into single JSONL
├── experiment_overview.py             # Summary statistics from packaged experiment
├── parse_instances_swebench.py         # Parse SWE-bench EvalHub outputs into patches JSONL
├── parse_instances_featbench.py        # Parse FeatBench EvalHub outputs into patches JSONL
├── merge_patches_for_pairwise.py        # Merge two patch JSONL files for pairwise input
├── pairwise_verdict_counts.py           # Summarize pairwise preference verdicts
├── pairwise_progress.py                 # Monitor pairwise judge batch progress
├── clean_incomplete_complexity_instances.py  # Clean up incomplete Stage 1 outputs
├── clean_incomplete_rubric_instances.py      # Clean up incomplete Stage 2 outputs
├── clean_incomplete_patch_eval_instances.py  # Clean up incomplete Stage 3 outputs
├── clean_incomplete_pairwise_instances.py   # Clean up incomplete pairwise judge outputs
├── architecture_complexity_judge/       # Stage 1
│   ├── batch_evaluate.py               # Host-side batch orchestrator
│   ├── run.py                          # Container-side orchestrator
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-container.txt
│   ├── .env                            # API credentials (not committed)
│   └── skills/
│       └── architectural-understanding-evaluation-v4/SKILL.md
├── architecture_rubric_generator/       # Stage 2
│   ├── batch_generate.py               # Host-side batch orchestrator
│   ├── run.py                          # Container-side orchestrator
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-container.txt
│   ├── .env                            # API credentials (not committed)
│   └── skills/
│       └── architectural-rubric-generation-v11/SKILL.md
├── architecture_patch_evaluator/        # Stage 3
│   ├── batch_evaluate.py               # Host-side batch orchestrator
│   ├── run.py                          # Container-side orchestrator
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-container.txt
│   ├── .env                            # API credentials (not committed)
│   └── skills/
│       └── patch-evaluation-v11/SKILL.md
├── architecture_pairwise_judge/         # Pairwise preference judge (Stage 3 variant)
│   ├── batch_evaluate.py               # Host-side batch orchestrator
│   ├── run.py                          # Container-side orchestrator
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-container.txt
│   ├── .env                            # API credentials (not committed)
│   └── skills/
│       └── pairwise-preference-v1/SKILL.md
└── experiment_insights/                 # Post-hoc analysis skills
    └── skills/
        ├── experiment-insights-v1/SKILL.md      # Single-experiment trend analysis
        └── experiment-comparison-v1/SKILL.md    # Cross-experiment comparison
```

## Output

Each stage writes to its own subdirectory under the shared `--experiment-output-dir`:

```
<output>/
├── architecture_complexity_judge/
│   └── <instance_id>/
│       ├── instance.json
│       ├── problem_statement.txt
│       ├── patch.diff
│       ├── arch_understanding_complexity.yaml   # Structured evaluation
│       └── evaluation-output.txt                # Full Claude output
├── architecture_rubric_generator/
│   └── <instance_id>/
│       ├── instance.json
│       ├── problem_statement.txt
│       ├── rubric.yaml                          # Generated architectural rubric
│       └── rubric-generation-output.txt         # Full Claude output
├── architecture_patch_evaluator/
│   └── <instance_id>/
│       ├── instance.json
│       ├── problem_statement.txt
│       ├── patch.diff
│       ├── report.json                          # Model run report (from merge)
│       ├── rubric.yaml                          # Copied from rubric generator
│       ├── evaluation-patch.yaml                # Structured patch evaluation
│       └── evaluation-output-patch.txt          # Full Claude output
└── architecture_pairwise_judge/
    └── <instance_id>/
        ├── instance.json
        ├── problem_statement.txt
        ├── patch_a.diff                         # Randomized patch A
        ├── patch_b.diff                         # Randomized patch B
        ├── assignment.json                      # A/B to model label mapping
        ├── report_a.json                        # Model run report for patch A
        ├── report_b.json                        # Model run report for patch B
        ├── rubric.yaml                          # Copied from rubric generator
        ├── preference.yaml                      # Structured pairwise preference
        └── preference-output.txt                # Full Claude output
```
