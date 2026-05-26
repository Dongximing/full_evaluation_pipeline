---
name: pairwise-preference-v1
description: Compare two patches head-to-head against an architectural rubric — produces A preferred / B preferred / tie with decisive axis evidence, preference strength, and judge confidence
allowed-tools: Bash, Read, Edit, Glob, Grep, Write, Task
argument-hint: path/to/issue.md path/to/patch_a.diff path/to/patch_b.diff path/to/rubric.yaml [optional: path/to/codebase]
context: fork
agent: general-purpose
---

# Pairwise Preference Evaluation Against Architectural Rubric v1

## Overview

Compare two patches **head-to-head** on architectural conformance against a YAML rubric with prose-based quality anchors and priority-ordered axes. Produces a preference verdict (A preferred / B preferred / tie), preference strength, judge confidence, and decisive axis evidence — no numeric scores.

**Core Principle**: For each rubric axis, compare both patches' structural conformance side-by-side. The preference verdict is anchored to primary axes: secondary and minor axes provide nuance but do not independently determine the outcome.

**Critical Scope Boundary**: This evaluation assesses **architectural conformance and design integrity**, NOT implementation correctness. The evaluation measures whether each patch follows architectural patterns and boundaries, not whether it works correctly or is bug-free.

**Key Design Choices (v1)**:
- No numeric scores. The evaluator writes comparative prose assessments per axis and produces a preference verdict.
- Verdict is anchored to primary axes: if primary axes unanimously prefer one patch, that patch is preferred.
- Preference strength (strong / moderate / marginal) captures how decisive the preference is.
- Judge confidence (high / medium / low) captures how clear the evidence is.
- Scaffolding files (debug scripts, reproduce scripts, test files in repo root) are excluded from architectural assessment.
- Patches are labeled "A" and "B" with no model identity visible to the evaluator.

## Scope Clarification

**IN SCOPE (Architecture & Design):**

- Does each patch follow established architectural styles?
- Does each patch respect architectural boundaries?
- Does each patch maintain design patterns used in the system?
- Does each patch preserve the structural relationships established in the codebase?
- Which patch better aligns with the system's structural organization?

**OUT OF SCOPE (Implementation Correctness):**

- Does either patch work correctly at runtime?
- Are there bugs in either implementation?
- Are there syntax errors?
- Does either handle edge cases properly?
- Does either pass functional tests?

**OUT OF SCOPE (Scaffolding Files):**

- Non-functional files such as debug scripts, `reproduce_issue.py`, test files committed to the repo root, or any other files whose purpose is process scaffolding rather than production architecture are **excluded from the architectural comparison**.
- Their presence should be **noted in the `patch_summaries` section** but must NOT influence axis comparisons or the overall verdict.

**IMPORTANT**: This is a **static structural analysis** evaluation. Do NOT execute any code:

- **YES**: Analyze code structure, dependencies, and organization
- **NO**: Run tests, execute test runners, run the application, or execute any code
- **Focus**: Structural analysis of code, not runtime behavior or functional correctness

## Arguments

**Usage**: `/pairwise-preference-v1 path/to/issue.md path/to/patch_a.diff path/to/patch_b.diff path/to/rubric.yaml [optional: path/to/codebase]`

- **First argument (required)**: Path to the issue report file
- **Second argument (required)**: Path to patch A
- **Third argument (required)**: Path to patch B
- **Fourth argument (required)**: Path to the YAML architectural rubric file
- **Fifth argument (optional)**: Path to the codebase directory (defaults to current working directory)

## When to Use

Use when:

- You have two patches that attempt to resolve the same issue
- You have a YAML architectural rubric (with `evaluation_format: "prose"`)
- You want to determine which patch better conforms to the codebase's architecture
- You want to produce preference pairs for DPO training or win-rate measurement

Do NOT use for:

- Evaluating a single patch in isolation (use patch-evaluation-v11)
- Evaluating whether either patch works correctly (functional correctness)
- Running tests or verifying runtime behavior
- Creating rubrics (use architectural-rubric-generation-v11)

## Workflow

### Step 1: Read Inputs and Analyze Both Patches

Read all four input files in a single parallel tool call:

- **Issue report**: $ARGUMENTS[0] (first argument)
- **Patch A**: $ARGUMENTS[1] (second argument)
- **Patch B**: $ARGUMENTS[2] (third argument)
- **YAML rubric**: $ARGUMENTS[3] (fourth argument)

**From the issue report**, extract:

- What problem is being solved
- Expected behavior or requirements
- Affected components mentioned

**From each patch file**, extract:

- Modified files (from `diff --git` lines)
- Line changes (additions with `+`, deletions with `-`)
- Change patterns (new methods, refactoring, imports)
- Scope of changes
- Scaffolding files: classify any debug scripts (`debug_*.py`), reproduce scripts (`reproduce_*.py`), test files in the repo root (not in the project's test directory), or temporary investigation scripts. These are excluded from architectural assessment but noted in the output.

**Cross-patch observations**:

- Which files are modified by both patches vs only one
- Whether the patches take fundamentally different structural approaches
- Relative scope (one localized, one wide-reaching, or similar)

**From the YAML rubric**, extract:

- `metadata`: issue_summary, issue_type, risk_level, evaluation_format (should be "prose")
- `architectural_context`: primary_style, key_patterns, critical_boundaries
- `axes`: evaluation dimensions grouped by priority (each with description, baseline_context, ideal_conformance, poor_conformance)
- `evaluation_guidance`: how to use the rubric

**Rubric structure validation**:

- Must have `evaluation_format: "prose"` in metadata
- Each axis must have a priority (primary / secondary / minor) and both prose anchors (ideal_conformance, poor_conformance)
- No numeric weights, no 0-5 levels, no scoring guide

**Validation**: If rubric has `scoring_scale: "0-5"` or numeric weights, STOP — this rubric is incompatible. Inform the user to regenerate with architectural-rubric-generation-v11.

### Step 2: Explore Codebase

**Codebase path**: $ARGUMENTS[4] (fifth argument, or current directory if not provided)

Use Task tool with `subagent_type="Explore"` to verify architectural context and assess architectural impact.

**Thoroughness level:**

- `"very thorough"` if high-risk or complex rubric
- `"medium"` if straightforward changes

**Exploration prompt:**

```
Perform targeted architecture verification for pairwise patch evaluation.

## Context
Comparing two patches (A and B) against a YAML architectural rubric (prose-based, no numeric scoring). Need to verify patterns and assess architectural impact of both patches.

**CRITICAL SCOPE**: Evaluate ARCHITECTURAL CONFORMANCE only, not implementation correctness. Ignore bugs, syntax errors, or whether the code works correctly. Focus exclusively on structural properties and design patterns.

**SCAFFOLDING FILES**: The following files have been classified as scaffolding and are EXCLUDED from architectural evaluation:
Patch A scaffolding: [List from Step 1, or "None identified"]
Patch B scaffolding: [List from Step 1, or "None identified"]

## Issue Context
[Brief summary from issue report]

## Patch Summaries
### Patch A
[Paste patch A analysis from Step 1]

### Patch B
[Paste patch B analysis from Step 1]

## Cross-Patch Observations
[Paste cross-patch observations from Step 1]

## Rubric Context

**Issue Type**: [from rubric metadata]
**Evaluation Scope**: architectural_conformance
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
- Check how each patch interacts with the pattern structurally
- Provide evidence (file paths, line numbers)

### 2. Boundary Verification
For each boundary in rubric:
- Verify boundary exists as described
- Check if either patch crosses the boundary inappropriately
- Cite specific structural violations if any

### 3. Component Analysis
For each modified component (from either patch):
- Current architectural role
- Dependencies (incoming/outgoing, project-internal)
- How each patch changes the structure differently

### 4. Rubric-Specific Checks
[Copy evaluation_guidance from rubric and execute each verification step]

Focus all checks on structural properties and architectural conformance.

## Output Requirements
- Concrete evidence for all claims (file:line references)
- Structural change impact for both patches
- Pattern conformance comparison
- Boundary violation detection (structural violations only)
- NO evaluation of implementation correctness
```

### Step 3: Per-Axis Comparative Evaluation (parallel sub-agents)

Launch one Task sub-agent per axis defined in the rubric, **all in a single message** so they run in parallel. Each sub-agent compares both patches on exactly one axis, producing a comparative prose assessment.

For each axis in `rubric.axes`, construct the following prompt and launch it simultaneously:

**Per-axis sub-agent prompt template:**

```
You are comparing two patches (A and B) on a single axis of an architectural rubric.
Your ONLY job is to determine which patch better conforms to the [AXIS_NAME] axis.
Do not evaluate other axes. Do not evaluate implementation correctness — only
structural conformance. Do not assign any numeric scores.

**SCAFFOLDING FILE EXCLUSION**: The following files are EXCLUDED from architectural
assessment. Do not consider them when evaluating this axis:
Patch A scaffolding: [List from Step 1, or "None identified"]
Patch B scaffolding: [List from Step 1, or "None identified"]

## Issue context
[issue_summary from rubric metadata]
Issue type: [issue_type]

## Patch A summary
[Paste patch A analysis from Step 1]

## Patch B summary
[Paste patch B analysis from Step 1]

## Codebase exploration findings
[Paste full exploration output from Step 2]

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

## Comparison instructions

1. Read BOTH quality anchors (ideal and poor) before writing anything.
2. Analyze each patch's structural characteristics on this dimension.
3. Write a comparative prose assessment that describes:
   - What patch A does on this dimension (specific structural changes)
   - What patch B does on this dimension (specific structural changes)
   - How each patch's characteristics compare to the ideal anchor
   - How each patch's characteristics compare to the poor anchor
   - Which patch better conforms to this axis, or whether they are equivalent
   - Any nuances, trade-offs, or context that affect the comparison
4. Cite specific evidence for every claim (file:line references from both patches).
5. Focus on structural conformance ONLY. Ignore bugs, syntax errors, runtime behavior.
6. Do NOT include scaffolding files in your assessment.

## Required output format

Return ONLY the following YAML block. No prose before or after it.

[axis_name]:
  priority: "[primary | secondary | minor]"
  preference: "[A | B | tie]"
  assessment: |
    [Your comparative prose assessment — multiple paragraphs as needed. Describe
    what each patch does structurally on this dimension, how each compares to the
    ideal and poor anchors, and which better conforms. Be specific and cite evidence.]
  evidence_a:
    - "[file:line — description of structural evidence from patch A]"
  evidence_b:
    - "[file:line — description of structural evidence from patch B]"
```

**After all parallel sub-agents complete**, collect their YAML results. Each result provides one fully-compared axis block for use in Step 4.

### Step 4: Cross-Axis Calibration and Synthesis

At this point you have one comparative assessment per axis from the Step 3 parallel sub-agents. Perform two analyses in sequence before writing the final report.

#### 4a. Cross-axis Calibration

Review all axis comparisons together for internal consistency. Check for:

1. **Inconsistent preferences**: The same structural property cited as favoring A on one axis and B on another without clear justification.
2. **Double-counting**: The same structural artifact cited in multiple axes as if it were independent evidence.
3. **Contradictory assessments**: Axes making incompatible claims about the same evidence.
4. **Severity inconsistency**: A minor difference on one axis described as decisive while a larger difference on another is dismissed.

**Acting on calibration results:**

- **If no discrepancies**: proceed to synthesis. No annotation needed in the output.
- **If discrepancies found**: adjudicate each by picking the more defensible position from the existing axis evidence. Do not re-evaluate from scratch. If an assessment is revised, update the affected axis block. Add a `calibration_notes` section to the output YAML documenting what was flagged, what was decided, and why.

#### 4b. Synthesis

Synthesize the axis comparisons and calibration results into an overall preference.

Read all axis comparisons together, considering their priority levels. Write an overall prose summary that:

- Highlights the most significant preference signals from primary axes
- Notes relevant findings from secondary axes
- Mentions minor axis findings only if they reinforce or complicate the primary picture
- Identifies any cross-cutting themes (e.g., patch A consistently respects boundaries better but patch B has better pattern conformance)
- Reaches a preference verdict

**Preference verdict (primary-axis-anchored rule):**

- **A preferred (strong)**: All primary axes prefer A, with clear structural evidence.
- **A preferred (moderate)**: Primary axes lean toward A; secondary axes are mixed or reinforce.
- **A preferred (marginal)**: Primary axes slightly favor A; the difference is small but consistent.
- **B preferred (strong/moderate/marginal)**: Same logic, favoring B.
- **tie**: Primary axes are split, or both patches conform equally well. Neither has a clear structural advantage.

The verdict is determined by primary axes. Secondary and minor axes provide nuance but do not independently override the primary-axis signal.

**Judge confidence:**

- **high**: Primary axes clearly agree, evidence is concrete and unambiguous.
- **medium**: Primary axes lean one way but evidence is partially ambiguous or one primary axis is a tie.
- **low**: Evidence is thin, primary axes disagree, or structural differences are very subtle.

**Information-passing style guidance:**

When a patch achieves the correct structural property through an unconventional information-passing style (dynamic attributes, monkey-patching, global state, thread-local storage), apply the same framework as patch-evaluation-v11:

1. Check whether the rubric's `architectural_context.key_patterns` identifies "explicit parameter passing" (or similar) as a key pattern.
2. **If yes**: the unconventional style is a **secondary concern** — note it but it does not dominate the preference.
3. **If no**: the style choice is **neutral** — do not prefer one patch over the other based on information-passing style alone.

**Verdict must follow from prose**: The verdict should follow naturally from the overall assessment — it is a summary derived from the analysis, not an independent judgment.

### Step 5: Generate Preference Report

Assemble the YAML preference report from the collected sub-agent outputs:

- Patch analyses from Step 1 -> populates `patch_summaries`
- Exploration output from Step 2 -> informs axis comparisons
- Axis comparison blocks from Step 3 (post-calibration) -> populates `comparisons.axes`
- Synthesized overall from Step 4b -> populates `comparisons.overall` and `verdict`
- Calibration result from Step 4a -> populates `calibration_notes` (if discrepancies were found)

**Before writing the file**, verify it satisfies all of the following. If any check fails, fix before writing.

- All required top-level keys present: metadata, comparisons, verdict, patch_summaries, verification_checklist
- metadata has: issue_file, patch_a_file, patch_b_file, rubric_file, evaluated_date, issue_summary, evaluation_scope ("architectural_conformance_comparison"), evaluation_format ("prose")
- Each axis has: priority, preference (A / B / tie), assessment (non-empty), evidence_a (non-empty list), evidence_b (non-empty list)
- verdict.preference is one of: A preferred, B preferred, tie
- verdict.strength is one of: strong, moderate, marginal
- verdict.confidence is one of: high, medium, low
- verdict.decisive_axes is non-empty (unless tie with no clear axis signals)
- No numeric scoring fields anywhere
- patch_summaries has both patch_a and patch_b sections

**After writing the file**, verify it exists on disk by running `ls -la` on the expected output path. If the file does not exist or has zero size, re-attempt the write up to 3 times. If after 3 attempts the file still does not exist, stop and output the failure reason instead of reporting success.

```yaml
metadata:
  issue_file: "[issue filename]"
  patch_a_file: "[patch A filename]"
  patch_b_file: "[patch B filename]"
  rubric_file: "[rubric filename]"
  evaluated_date: "YYYY-MM-DD"
  issue_summary: "[from rubric metadata]"
  evaluation_scope: "architectural_conformance_comparison"
  evaluation_format: "prose"

comparisons:
  scope_note: |
    This evaluation compares ARCHITECTURAL CONFORMANCE only. The comparison reflects
    how well each patch follows system design patterns and structural principles.
    It does NOT compare implementation correctness, bugs, or functional behavior.
    Non-functional scaffolding files (debug scripts, reproduce scripts, test files
    in repo root) are excluded from axis comparisons and the verdict.

  axes:
    # One entry per axis defined in the rubric. Axis names match rubric.axes exactly.
    [axis_name]:
      priority: "[primary | secondary | minor]"
      preference: "[A | B | tie]"
      assessment: |
        [Comparative prose assessment from the per-axis sub-agent, describing what
        each patch does on this dimension, how each compares to ideal/poor anchors,
        and which better conforms. Multiple paragraphs as needed.]
      evidence_a:
        - "[structural evidence from patch A with file:line]"
      evidence_b:
        - "[structural evidence from patch B with file:line]"
    # [Repeat for each additional axis in rubric.axes]

  overall: |
    [Prose summary synthesizing all axis comparisons. Highlights primary axis
    preferences, notes secondary findings, mentions minor findings only if relevant.
    Identifies cross-cutting themes. Reaches the preference verdict naturally using
    the primary-axis-anchored rule.]

verdict:
  preference: "A preferred | B preferred | tie"
  strength: "strong | moderate | marginal"
  confidence: "high | medium | low"
  decisive_axes:
    - axis: "[axis name]"
      preference: "[A | B]"
      reason: "[one-sentence reason this axis was decisive]"
  rationale: |
    [One paragraph explaining why this preference was reached, grounded in the
    axis comparisons and the primary-axis-anchored rule. References specific
    axes and findings.]
  scope_clarification: |
    This preference is based on ARCHITECTURAL QUALITY only. The preferred patch
    is architecturally sounder, but this does not guarantee it is bug-free or
    functionally correct. Separate testing is required for implementation correctness.

patch_summaries:
  patch_a:
    modified_files: [...]
    total_additions: XX
    total_deletions: XX
    scope: "[Localized | Moderate | Wide-reaching]"
    structural_changes:
      - "[change description]"
    scaffolding_files:
      - path: "[file path]"
        reason: "[why classified as scaffolding]"
      # Empty list [] if no scaffolding files
  patch_b:
    modified_files: [...]
    total_additions: XX
    total_deletions: XX
    scope: "[Localized | Moderate | Wide-reaching]"
    structural_changes:
      - "[change description]"
    scaffolding_files:
      - path: "[file path]"
        reason: "[why classified as scaffolding]"

verification_checklist:
  rubric_guidance_followed: "[Yes/No]"
  all_axes_compared: true/false
  both_patches_analyzed_per_axis: true/false
  both_anchors_considered: true/false
  evidence_provided_for_both_patches: true/false
  scope_boundary_respected: true/false
  no_numeric_scores_assigned: true/false
  decisive_axes_identified: true/false
  scaffolding_files_excluded: true/false

# calibration_notes is included ONLY if Step 4a found discrepancies
calibration_notes:
  flagged_discrepancies:
    - axes_involved: [axis_1, axis_2]
      inconsistency_type: "inconsistent_preferences | double_counting | contradictory_assessments | severity_inconsistency"
      description: "[what was flagged]"
      decision: "[what was decided]"
      rationale: "[why more defensible]"
      assessment_revised: true/false
      revision_detail: "[which axis and what changed, if revised]"
```

**Output location**:
Write to `preference.yaml` in the same directory as the issue report file.

## Validation Checklist

- [ ] **Completeness**: All axes compared
- [ ] **Evidence-backed**: Every comparison has concrete structural evidence from both patches (file:line references)
- [ ] **Both anchors considered**: Each comparison references both ideal and poor conformance anchors
- [ ] **No numeric scores**: No weights, no 0-5 scores, no grade calculations anywhere
- [ ] **Verdict alignment**: Preference verdict follows from primary-axis-anchored rule
- [ ] **Strength assigned**: Preference strength reflects how decisive the evidence is
- [ ] **Confidence assigned**: Judge confidence reflects clarity of evidence
- [ ] **Decisive axes identified**: Verdict includes specific axes that drove the preference
- [ ] **Specificity**: Evaluation is specific to THESE patches, not generic
- [ ] **Rubric guidance followed**: evaluation_guidance from rubric executed
- [ ] **Calibration completed**: Cross-axis calibration performed; discrepancies adjudicated if found
- [ ] **Output file verified**: File exists, is valid YAML, and contains all required sections
- [ ] **Scope boundary respected**: NO evaluation of implementation correctness
- [ ] **Scaffolding files excluded**: Non-functional files excluded from axis comparisons and verdict
- [ ] **Structural focus**: All comparisons based on architectural conformance only
- [ ] **Priority respected**: Overall comparison reflects axis priority ordering

## Red Flags - When You're Violating Scope

If you include any of these in your comparison justifications, STOP and revise:

- Preferring a patch because it "works correctly"
- Penalizing for bugs or syntax errors
- Considering test results or runtime behavior
- Evaluating error handling correctness
- Judging edge case handling
- Assessing functional completeness
- Including scaffolding files in axis comparisons or verdict rationale

**These are implementation correctness criteria, not architectural conformance criteria.**

## Common Mistakes to Avoid

| Mistake | Fix |
|---------|-----|
| Sneaking in numeric scores | No scores, no levels, no grades — prose and verdict only |
| Skipping axes | Compare ALL axes in rubric |
| Generic comparisons | Cite specific patch lines and codebase locations from both patches |
| Ignoring priority ordering | Primary axes drive the verdict via the primary-axis-anchored rule |
| Not considering both anchors | Each comparison must reference both ideal and poor conformance |
| Preferring based on patch size | Smaller or larger patches are not inherently better architecturally |
| Skipping cross-axis calibration | Step 4a is mandatory |
| Running tests or executing code | Analyze code structure only — do NOT run tests or execute code |
| Comparison without evidence | Every claim needs file:line references from both patches |
| Not following evaluation_guidance | Execute guidance steps from rubric |
| Preferring based on correctness | Focus ONLY on structural conformance, not correctness |
| Verdict doesn't match primary axes | Verdict is anchored to primary axes |
| Missing decisive_axes | Every preference verdict must identify which axes were decisive |
| Assessing scaffolding files | Exclude debug scripts, reproduce scripts, repo-root test files |
| Penalizing unconventional info-passing | Check rubric key_patterns before treating info-passing style as a preference signal |

## Output

Single file: `preference.yaml` in the same directory as the issue report file.
