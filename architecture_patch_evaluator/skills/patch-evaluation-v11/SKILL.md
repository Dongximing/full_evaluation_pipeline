---
name: patch-evaluation-v11
description: Evaluate patches against an architectural rubric using prose assessments, priority-ordered axes, categorical verdicts, blast-radius tracing, explicit gap enumeration, scaffolding-file exclusion, and severity-language calibration — no numeric scoring
allowed-tools: Bash, Read, Edit, Glob, Grep, Write, Task
argument-hint: path/to/issue.md path/to/patch.patch path/to/rubric.yaml [optional: path/to/codebase]
context: fork
agent: general-purpose
---

# Patch Evaluation Against Architectural Rubric v11

## Overview

Evaluate whether a patch **maintains architectural conformance and design integrity** according to a YAML rubric with prose-based quality anchors and priority-ordered axes. Produces qualitative assessments, explicit gap enumeration, and a categorical verdict — no numeric scores.

**Core Principle**: Assess architectural impact through evidence-based prose analysis. Every claim must be justified with concrete structural evidence matched to the rubric's qualitative anchors.

**Critical Scope Boundary**: This evaluation assesses **architectural conformance and design integrity**, NOT implementation correctness. The evaluation measures whether the patch follows architectural patterns and boundaries, not whether it works correctly or is bug-free.

**Key Design Choices (v11)**:
- No numeric scores are assigned. The evaluator writes prose assessments per axis and produces a categorical verdict (High / High with concerns / Acceptable / Low).
- Verdict boundaries are anchored to primary axes: a patch is High unless a primary axis identifies a structural violation or pattern bypass.
- "High with concerns" distinguishes patches that have no primary-axis violations but do have non-empty gaps — making within-High discrimination machine-parseable without adding new verdict tiers.
- Every verdict includes a `gaps` field enumerating concrete structural differences from ideal conformance.
- Blast-radius tracing, cross-axis calibration, and synthesis are performed by the main agent in Step 4 (no additional sub-agent dispatches).
- Scaffolding files (debug scripts, reproduce scripts, test files in repo root) are excluded from architectural assessment.

## Scope Clarification

**IN SCOPE (Architecture & Design):**

- Does the patch follow established architectural styles?
- Does it respect architectural boundaries?
- Does it maintain design patterns used in the system?
- Does it preserve the structural relationships established in the codebase?
- Does it align with the system's structural organization?
- Does it maintain appropriate structural complexity?

**OUT OF SCOPE (Implementation Correctness):**

- Does the patch work correctly at runtime?
- Are there bugs in the implementation?
- Are there syntax errors?
- Does it handle edge cases properly?
- Is error handling complete and correct?
- Does it pass functional tests?

**OUT OF SCOPE (Scaffolding Files):**

- Non-functional files such as debug scripts, `reproduce_issue.py`, test files committed to the repo root, or any other files whose purpose is process scaffolding rather than production architecture are **excluded from the architectural verdict**.
- Their presence should be **noted in the `patch_summary` section** (under `scaffolding_files`) as a process-hygiene observation, but they must NOT influence axis assessments or the overall verdict.
- Examples: `debug_*.py`, `reproduce_*.py`, `test_*.py` in the repo root (not in the project's test directory), temporary investigation scripts.

**The Distinction**: A patch can be assessed as "High" quality (follows patterns, respects boundaries, maintains structure) while having bugs. Conversely, a patch can work perfectly but violate architectural principles. This evaluation measures ONLY architectural conformance.

**IMPORTANT**: This is a **static structural analysis** evaluation. Do NOT execute any code:

- **YES**: Analyze code structure, dependencies, and organization
- **NO**: Run tests, execute test runners, run the application, or execute any code
- **Focus**: Structural analysis of code, not runtime behavior or functional correctness

## Arguments

**Usage**: `/patch-evaluation-v11 path/to/issue.md path/to/patch.patch path/to/rubric.yaml [optional: path/to/codebase]`

- **First argument (required)**: Path to the issue report file
- **Second argument (required)**: Path to the patch file to evaluate
- **Third argument (required)**: Path to the YAML architectural rubric file
- **Fourth argument (optional)**: Path to the codebase directory (defaults to current working directory)

## When to Use

Use when:

- You have a patch that attempts to resolve an issue
- You have a YAML architectural rubric (with `evaluation_format: "prose"`)
- You want qualitative, prose-based assessment of architectural conformance
- You want to assess a patch without numeric scoring constraints
- You want static structural analysis of architectural impact

Do NOT use for:

- Evaluating whether the patch works correctly (functional correctness)
- Checking for bugs or syntax errors (implementation correctness)
- Running tests or verifying runtime behavior (no test execution)
- Running the application or executing any code (no runtime analysis)
- Performance benchmarking (different evaluation)
- Security assessment (separate concern)
- Creating rubrics (use architectural-rubric-generation-v11)

## Workflow

### Step 1: Read Inputs and Analyze Patch

Read all three input files in a single parallel tool call:

- **Issue report**: $ARGUMENTS[0] (first argument)
- **Patch file**: $ARGUMENTS[1] (second argument)
- **YAML rubric**: $ARGUMENTS[2] (third argument)

**From the issue report**, extract:

- What problem is being solved
- Expected behavior or requirements
- Affected components mentioned
- Any architectural constraints noted

**From the patch file**, extract:

- Modified files (from `diff --git` lines)
- Line changes (additions with `+`, deletions with `-`)
- Change patterns (new methods, refactoring, imports)
- Scope of changes
- Scaffolding files: classify any debug scripts (`debug_*.py`), reproduce scripts (`reproduce_*.py`), test files in the repo root (not in the project's test directory), or temporary investigation scripts. These are excluded from architectural assessment but noted in the output.

**From the YAML rubric**, extract:

- `metadata`: issue_summary, issue_type, issue_type_rationale, risk_level, affected_components, evaluation_scope, evaluation_format (should be "prose"), rubric_version
- `architectural_context`: primary_style, key_patterns, critical_boundaries
- `axes`: evaluation dimensions grouped by priority (each with description, baseline_context, ideal_conformance, poor_conformance)
- `evaluation_guidance`: how to use the rubric

**Rubric structure validation**:

- Must have `evaluation_format: "prose"` in metadata
- `rubric_version` should be present
- Each axis must have a priority (primary / secondary / minor) and both prose anchors (ideal_conformance, poor_conformance)
- No numeric weights, no 0-5 levels, no scoring guide

**Validation**: If rubric has `scoring_scale: "0-5"` or numeric weights, STOP — this rubric is incompatible. Inform the user to regenerate with architectural-rubric-generation-v11.

### Step 2: Explore Codebase

**Codebase path**: $ARGUMENTS[3] (fourth argument, or current directory if not provided)

Use Task tool with `subagent_type="Explore"` to verify architectural context and assess architectural impact.

**Thoroughness level:**

- `"very thorough"` if high-risk or complex rubric
- `"medium"` if straightforward changes

**Exploration prompt:**

```
Perform targeted architecture verification for patch evaluation.

## Context
Evaluating a patch against a YAML architectural rubric (prose-based, no numeric scoring). Need to verify patterns and assess architectural impact.

**CRITICAL SCOPE**: Evaluate ARCHITECTURAL CONFORMANCE only, not implementation correctness. Ignore bugs, syntax errors, or whether the code works correctly. Focus exclusively on structural properties and design patterns.

**SCAFFOLDING FILES**: The following files have been classified as scaffolding (debug scripts, reproduce scripts, etc.) and are EXCLUDED from architectural evaluation. Do not include them in pattern verification or boundary checks:
[List scaffolding_files from Step 1 patch analysis, or "None identified" if empty]

## Issue Context
[Brief summary from issue report - the problem being solved and expected behavior]

## Patch Summary
[Paste the patch analysis from Step 1]

## Rubric Context

**Issue Type**: [from rubric metadata]
**Evaluation Scope**: [from rubric metadata - "architectural_conformance"]
**Evaluation Format**: prose (no numeric scoring)
**Primary Architectural Style**: [from rubric]
**Key Patterns to Verify**:
[List key_patterns from rubric with evidence locations]

**Critical Boundaries**:
[List critical_boundaries from rubric with violation checks]

## Exploration Goals

### 1. Pattern Verification
For each pattern in rubric:
- Verify pattern exists at stated location
- Check if patch follows or violates pattern structurally
- Provide evidence (file paths, line numbers)
- Focus on structural conformance, not correctness

### 2. Boundary Verification
For each boundary in rubric:
- Verify boundary exists as described
- Check if patch crosses boundary inappropriately
- Cite specific structural violations if any
- Boundary violations are about dependencies and layer structure

### 3. Component Analysis
For each modified component:
- Current architectural role
- Dependencies (incoming/outgoing, project-internal)
- How patch changes the structure
- Structural responsibility changes

### 4. Rubric-Specific Checks
[Copy evaluation_guidance from rubric and execute each verification step]

Focus all checks on structural properties and architectural conformance.

## Output Requirements
- Concrete evidence for all claims (file:line references)
- Structural change impact using structural chain traversal only
- Pattern conformance
- Boundary violation detection (structural violations only)
- NO evaluation of implementation correctness
```

**Critical**: Exploration provides evidence about structure, not judgment about correctness. Evaluation happens in Step 3.

### Step 3: Evaluate Each Axis (parallel sub-agents)

Launch one Task sub-agent per axis defined in the rubric, **all in a single message** so they run in parallel. Each sub-agent evaluates exactly one axis in isolation, producing a prose assessment rather than a numeric score.

For each axis in `rubric.axes`, construct the following prompt and launch it simultaneously:

**Per-axis sub-agent prompt template:**

```
You are evaluating a single axis of an architectural rubric. Your ONLY job is
to write a prose assessment of the patch on the [AXIS_NAME] axis. Do not evaluate
other axes. Do not evaluate implementation correctness — only structural conformance.
Do not assign any numeric scores.

**SCAFFOLDING FILE EXCLUSION**: The following files have been classified as scaffolding
(debug scripts, reproduce scripts, test files in repo root, etc.) and are EXCLUDED
from architectural assessment. Do not consider them when evaluating this axis. They
are not part of the production architecture:
[List scaffolding_files from Step 1 patch analysis, or "None identified" if empty]

## Issue context
[issue_summary from rubric metadata]
Issue type: [issue_type]

## Patch summary
[paste patch analysis from Step 1]

## Codebase exploration findings
[paste full exploration output from Step 2]

## Axis definition
Name: [axis_name]
Priority: [primary | secondary | minor]
Description: [axis description from rubric]
Baseline context: [baseline_context from rubric]

## Quality anchors (read BOTH before writing your assessment)

Ideal conformance:
[paste ideal_conformance from rubric]

Poor conformance:
[paste poor_conformance from rubric]

## Assessment instructions

1. Read BOTH quality anchors (ideal and poor) before writing anything.
2. Analyze the patch's structural characteristics on this dimension.
3. Write a prose assessment that describes:
   - What the patch does on this dimension (specific structural changes)
   - How the patch's characteristics compare to the ideal anchor
   - How the patch's characteristics compare to the poor anchor
   - Where on the spectrum between ideal and poor this patch falls
   - Any nuances, trade-offs, or context that affect the assessment
4. Cite specific evidence for every claim (file:line references).
5. Focus on structural conformance ONLY. Ignore bugs, syntax errors, runtime behavior.
6. Do NOT include scaffolding files in your assessment — they are out of scope.

## Required output format

Return ONLY the following YAML block. No prose before or after it.

[axis_name]:
  priority: "[primary | secondary | minor]"
  assessment: |
    [Your prose assessment — multiple paragraphs as needed. Describe what the
    patch does structurally on this dimension, how it compares to the ideal
    and poor anchors, and where it falls on the spectrum. Be specific and
    cite evidence.]
  evidence:
    - "[file:line — description of structural evidence]"
    - "[file:line — description of structural evidence]"
```

**After all parallel sub-agents complete**, collect their YAML results. Each result provides one fully-assessed axis block for use in Step 4.

### Step 4: Blast-Radius Tracing, Cross-axis Calibration, and Synthesis

At this point you have one prose assessment per axis from the Step 3 parallel sub-agents. Perform three analyses in sequence before writing the final report.

#### 4a. Blast-Radius Tracing

For each **primary** axis, trace the downstream structural effects of the mechanisms the patch uses:

1. Identify the structural mechanism the patch uses on this axis (e.g., adding a method override, introducing a new mixin, modifying a base class, changing an import chain, altering a signal/hook registration).

2. Trace what code paths, classes, or modules BEYOND the patch's direct file scope are affected by this mechanism. Consider:
   - Subclasses or implementers of modified base classes/interfaces
   - Callers of modified methods or functions
   - Modules that import modified symbols
   - Components registered in the same registry or signal system
   - Downstream consumers of modified data structures

3. For each affected context, state whether the mechanism introduces unintended structural side effects (unexpected coupling, broken invariants, layer violations). Focus on structural effects, NOT runtime bugs.

4. If no blast radius beyond the direct patch scope exists, state that explicitly.

Record a `blast_radius` block for each primary axis (mechanism, affected_beyond_patch, summary) for inclusion in the output YAML.

#### 4b. Cross-axis Calibration

Review all axis assessments together (with blast-radius findings appended to primary axes) for internal consistency. Check for:

1. **Inconsistent severity language**: The same violation described with meaningfully different severity across axes.
2. **Double-counting**: The same structural artifact cited in multiple axes as if it were independent evidence.
3. **Contradictory assessments**: Axes making incompatible claims about the same evidence.
4. **Severity language vs. verdict consistency**: If any axis uses high-severity language ("notable deviation," "structural concern," "pattern bypass"), ensure the verdict is consistent. If a High verdict is warranted, soften the language or lower the verdict — they must be mutually consistent.

**Acting on calibration results:**

- **If no discrepancies**: proceed to synthesis. No annotation needed in the output.
- **If discrepancies found**: adjudicate each by picking the more defensible position from the existing axis evidence. Do not re-evaluate from scratch. If an assessment is revised, update the affected axis block. Add a `calibration_notes` section to the output YAML documenting what was flagged, what was decided, and why.

#### 4c. Synthesis

Synthesize the axis assessments, blast-radius findings, and calibration results into an overall assessment.

Read all axis assessments together, considering their priority levels and blast-radius findings. Write an overall prose summary that:

- Highlights the most significant findings from primary axes (including blast-radius implications)
- Notes relevant findings from secondary axes
- Mentions minor axis findings only if they reinforce or complicate the primary picture
- Identifies any cross-cutting themes (e.g., the patch consistently respects boundaries but introduces coupling)
- Reaches a categorical verdict

**Categorical verdict (primary-axis-anchored rule):**

Based on the overall assessment, assign one of four verdicts using the following heuristic:

- **High**: No primary axis identifies a structural violation or pattern bypass, AND the gaps list is empty — the patch perfectly matches all ideal conformance anchors. This is the highest classification and signals a patch with no noted architectural divergences.
- **High with concerns**: No primary axis identifies a structural violation or pattern bypass, but the gaps list is non-empty — the patch has minor divergences from ideal conformance that do not constitute structural violations. This is still a strong verdict but signals that the patch is not a perfect match for the ideal. The qualifier makes within-High discrimination machine-parseable.
- **Acceptable**: A primary axis identifies a deviation that is contained, justified, or represents a reasonable trade-off — but does not constitute a fundamental structural problem. Also applies when a primary axis identifies a pattern bypass that is minor in scope.
- **Low**: A primary axis identifies a significant structural violation, fundamental pattern bypass, or boundary crossing that would warrant revision.

The verdict is determined by primary axes. Secondary and minor axes provide nuance and populate the `gaps` field but do not independently drive the verdict classification. The distinction between "High" and "High with concerns" is determined solely by whether the gaps list is empty.

**Enumerate gaps:**

Regardless of the verdict, enumerate concrete structural differences between the patch and the ideal conformance anchors. These are the `gaps` — specific ways the patch diverges from perfect architectural conformance, even if those divergences are minor or well-justified.

- For a **High** verdict: the gaps list is empty — the patch perfectly matches all ideal conformance anchors.
- For a **High with concerns** verdict: gaps are minor divergences that do not constitute structural violations (e.g., "Does not remove the now-redundant temporal detection in `as_sql()`", "Uses `try/except FieldError` instead of the cleaner `_output_field_or_none` safe accessor"). The non-empty gaps list is what distinguishes "High with concerns" from "High".
- For an **Acceptable** verdict: gaps include both the primary-axis deviation(s) that prevented a High verdict and any secondary/minor divergences.
- For a **Low** verdict: gaps include all structural violations and pattern bypasses identified.

Always list gaps explicitly. The classification follows mechanically from the gaps: no primary-axis violations + empty gaps = "High"; no primary-axis violations + non-empty gaps = "High with concerns".

**Information-passing style guidance:**

When a patch achieves the correct structural property (e.g., correct layer separation, proper boundary respect) through an unconventional information-passing style (dynamic attributes, monkey-patching, global state, thread-local storage), apply the following framework before weighting it in the verdict:

1. Check whether the rubric's `architectural_context.key_patterns` identifies "explicit parameter passing" (or a similar explicit-flow pattern) as a key pattern for the affected component or layer.
2. **If yes**: the unconventional information-passing style is a **secondary concern** — it should be noted as a gap and discussed in the relevant axis assessment, but it is NOT a primary-axis violation. It does not by itself lower the verdict below "High with concerns".
3. **If no**: the information-passing style choice is **neutral** — do not penalize the patch for using an unconventional mechanism if the rubric does not identify explicit parameter passing as a key pattern. The structural property achieved is what matters.

This framework prevents penalizing patches that achieve correct structural outcomes through stylistically unconventional means, unless the rubric explicitly identifies the conventional style as architecturally significant.

**Verdict must follow from prose**: The verdict should follow naturally from the overall assessment and the primary-axis-anchored rule — it is a summary label derived from the analysis, not an independent judgment.

### Step 5: Generate Evaluation Report

Assemble the YAML evaluation report from the collected sub-agent outputs:

- Patch analysis from Step 1 → populates `patch_summary` (including `scaffolding_files`)
- Exploration output from Step 2 → populates `architectural_impact`
- Axis prose blocks from Step 3 (post-calibration, with blast-radius from Step 4a) → populates `assessments.axes`
- Synthesized overall from Step 4c → populates `assessments.overall` and `verdict` (including `gaps`)
- Calibration result from Step 4b → populates `calibration_notes` (if discrepancies were found)

**Before writing the file**, verify it satisfies all of the following. If any check fails, fix before writing.

- All required top-level keys present: metadata, assessments, verdict, patch_summary, architectural_impact, recommendation, verification_checklist
- metadata has: issue_file, patch_file, rubric_file, evaluated_date, issue_summary, evaluation_scope ("architectural_conformance"), evaluation_format ("prose")
- Each axis has: priority, assessment (non-empty), evidence (non-empty list), blast_radius (primary axes only)
- verdict.classification is one of: High, High with concerns, Acceptable, Low
- If "High", gaps is empty list; if "High with concerns", gaps is non-empty
- No numeric scoring fields anywhere (no "score", "weight", "grade", "level_label")
- patch_summary.scaffolding_files is present (may be empty list)
- recommendation.decision is one of: Accept, Accept with Revisions, Reject

Do not re-read the file after writing.

```yaml
metadata:
  issue_file: "[issue filename]"
  patch_file: "[patch filename]"
  rubric_file: "[rubric filename]"
  evaluated_date: "YYYY-MM-DD"
  issue_summary: "[from rubric metadata]"
  evaluation_scope: "architectural_conformance"
  evaluation_format: "prose"

assessments:
  scope_note: |
    This evaluation assesses ARCHITECTURAL CONFORMANCE only. The assessment reflects
    how well the patch follows system design patterns and structural principles.
    It does NOT evaluate implementation correctness, bugs, or functional behavior.
    Non-functional scaffolding files (debug scripts, reproduce scripts, test files
    in repo root) are excluded from axis assessments and the verdict; any such files
    are noted in the patch_summary.scaffolding_files section.

  axes:
    # One entry per axis defined in the rubric. Axis names match those in rubric.axes exactly.
    [axis_name]:
      priority: "[primary | secondary | minor]"
      assessment: |
        [Prose assessment from the per-axis sub-agent, describing what the patch
        does on this dimension, how it compares to ideal/poor anchors, and where
        it falls on the spectrum. Multiple paragraphs as needed.]
      evidence:
        - "[structural evidence point 1 with file:line]"
        - "[structural evidence point 2 with file:line]"
      # blast_radius is included ONLY for primary-priority axes
      blast_radius:
        mechanism: "[structural mechanism used by the patch on this axis]"
        affected_beyond_patch:
          - context: "[class/module/path affected beyond patch scope]"
            effect: "[structural effect in this context]"
            concern: "[none | minor | significant — and why]"
        summary: |
          [One paragraph on whether the mechanism is structurally safe beyond
          the patch's direct scope.]
    # [Repeat for each additional axis in rubric.axes]

  overall: |
    [Prose summary synthesizing all axis assessments, including blast-radius
    findings for primary axes. Highlights primary axis findings, notes secondary
    findings, mentions minor findings only if relevant. Identifies cross-cutting
    themes. Reaches the categorical verdict naturally using the primary-axis-
    anchored rule.]

verdict:
  classification: "High | High with concerns | Acceptable | Low"
  rationale: |
    [One paragraph explaining why this verdict was reached, grounded in the
    axis assessments and the primary-axis-anchored rule. References specific
    axes and findings. Explains how the verdict follows from whether primary
    axes identified structural violations or pattern bypasses. If "High with
    concerns", explains why the gaps are minor enough to not constitute
    structural violations.]
  gaps:
    - "[Concrete structural difference between the patch and ideal conformance anchor 1]"
    - "[Concrete structural difference 2]"
    # Empty list [] for "High" (perfect match to ideal conformance anchors).
    # Non-empty list for "High with concerns" (minor divergences, no structural violations).
    # "High with concerns" vs "High" is determined mechanically by whether gaps is empty.

  scope_clarification: |
    This verdict is based on ARCHITECTURAL QUALITY only. A verdict of "High" or
    "High with concerns" means the patch is architecturally sound, but does not
    guarantee the patch is bug-free or functionally correct. Separate testing is
    required for implementation correctness.

patch_summary:
  modified_files: [...]
  total_additions: XX
  total_deletions: XX
  scope: "[Localized | Moderate | Wide-reaching]"
  structural_changes:
    - "[change description 1]"
    - "[change description 2]"
  scaffolding_files:
    - path: "[file path]"
      reason: "[why classified as scaffolding]"
    # Empty list [] if no scaffolding files were identified in the patch.

architectural_impact:
  patterns_affected:
    - pattern: "[pattern name]"
      status: "Preserved | Violated | Modified"
      details: "[specific structural details]"

  boundaries_affected:
    - boundary: "[boundary name]"
      status: "Preserved | Violated"
      details: "[structural details]"

recommendation:
  decision: "Accept | Accept with Revisions | Reject"

  decision_rationale: |
    [Explain why this decision follows from the verdict and assessments.
    Reference specific architectural strengths and concerns.]

  strengths:
    - "[architectural strength 1]"
    - "[architectural strength 2]"

  concerns:
    - "[architectural concern 1 if any]"
    - "[architectural concern 2 if any]"

  suggested_improvements:
    - "[specific structural improvement, if any]"

verification_checklist:
  rubric_guidance_followed: "[Yes/No - list which steps from evaluation_guidance were executed]"
  all_axes_assessed: true/false
  both_anchors_considered: true/false
  evidence_provided_for_all_assessments: true/false
  scope_boundary_respected: true/false
  no_numeric_scores_assigned: true/false
  blast_radius_traced: true/false
  gaps_enumerated: true/false
  scaffolding_files_excluded: true/false

# calibration_notes is included ONLY if Step 4b found discrepancies_found
calibration_notes:
  flagged_discrepancies:
    - axes_involved: [axis_1, axis_2]
      inconsistency_type: severity_language | double_counting | contradictory_assessments | severity_verdict_mismatch
      description: "[what the calibration agent flagged]"
      decision: "[what the main agent decided]"
      rationale: "[why that position is more defensible]"
      assessment_revised: true/false
      revision_detail: "[which axis and what changed, if assessment_revised is true]"
```

**Output location**:
Write to `evaluation-<stem>.yaml` in the same directory as the patch file, where `<stem>` is the patch filename without its extension.

Example: if the patch file is `claudecode.patch`, the output file is `evaluation-claudecode.yaml`.


## Validation Checklist

- [ ] **Completeness**: All axes assessed
- [ ] **Evidence-backed**: Every assessment has concrete structural evidence (file:line references)
- [ ] **Both anchors considered**: Each assessment references both ideal and poor conformance anchors
- [ ] **No numeric scores**: No weights, no 0-5 scores, no grade calculations anywhere
- [ ] **Verdict alignment**: Categorical verdict follows from primary-axis-anchored rule; "High" iff gaps empty, "High with concerns" iff gaps non-empty with no primary-axis violations
- [ ] **Gaps enumerated**: Verdict includes concrete gaps list
- [ ] **Recommendation alignment**: Decision matches verdict
- [ ] **Specificity**: Evaluation is specific to THIS patch, not generic
- [ ] **Rubric guidance followed**: evaluation_guidance from rubric executed
- [ ] **Blast-radius traced**: Primary axes have blast-radius annotations from Step 4a
- [ ] **Calibration completed**: Cross-axis calibration performed (including severity-verdict consistency check); discrepancies adjudicated if found
- [ ] **Output file verified**: File exists, is valid YAML, and contains all required sections
- [ ] **Scope boundary respected**: NO evaluation of implementation correctness
- [ ] **Scaffolding files excluded**: Non-functional files excluded from axis assessments and verdict, noted in patch_summary
- [ ] **Structural focus**: All assessments based on architectural conformance only
- [ ] **Scope clarifications**: Output includes notes about evaluation scope and scaffolding exclusion
- [ ] **Priority respected**: Overall assessment reflects axis priority ordering and primary-axis-anchored verdict rule
- [ ] **Severity language consistent**: Severity language in axis assessments is consistent with the verdict classification

## Red Flags - When You're Violating Scope

If you include any of these in your assessment justifications, STOP and revise:

- Penalizing for bugs or syntax errors
- Assessing based on whether code "works correctly"
- Considering test results or runtime behavior
- Evaluating error handling correctness
- Judging edge case handling
- Assessing functional completeness
- Including scaffolding files in axis assessments or verdict rationale

**These are implementation correctness criteria, not architectural conformance criteria.**

## Common Mistakes to Avoid

| Mistake | Fix |
|---------|-----|
| Sneaking in numeric scores | No scores, no levels, no grades — prose and verdict only |
| Skipping axes | Assess ALL axes in rubric |
| Generic assessments | Cite specific patch lines and codebase locations |
| Ignoring priority ordering | Primary axes drive the verdict via the primary-axis-anchored rule |
| Not considering both anchors | Each axis assessment must reference both ideal and poor conformance |
| Counting behavioral change impact | Use structural chain (import/inheritance) only |
| Skipping cross-axis calibration | Step 4b is mandatory |
| Skipping blast-radius tracing | Step 4a is mandatory for primary axes |
| Running tests or executing code | Analyze code structure only — do NOT run tests or execute code |
| Assessment without evidence | Every claim needs file:line references |
| Not following evaluation_guidance | Execute guidance steps from rubric |
| Not verifying output file | Use Read tool to confirm file exists and is valid YAML |
| Penalizing for bugs/syntax | Focus ONLY on structural conformance, not correctness |
| Verdict doesn't match primary axes | Verdict is anchored to primary axes — secondary axes add nuance, not verdict changes |
| Missing gaps field | Every verdict must have a gaps list, even if empty |
| Wrong High/High with concerns | "High" requires empty gaps; non-empty gaps with no primary-axis violations = "High with concerns" |
| Assessing scaffolding files | Exclude debug scripts, reproduce scripts, repo-root test files from axis assessments |
| Severity language inconsistent with verdict | If verdict is High, axis language must not say "notable deviation" or "structural concern" |
| Penalizing unconventional info-passing | Check rubric key_patterns before treating info-passing style as a concern |

## Output

Single file: `evaluation-<stem>.yaml` in the same directory as the patch file, where `<stem>` is the patch filename without its extension.
