---
name: architectural-rubric-generation-v11
description: Generate structured YAML rubrics with prose-based quality anchors, priority-ordered axes, property-based conformance anchors, scaffolding-file guidance, and codebase-driven evaluation — no numeric scoring
allowed-tools: Bash, Read, Edit, Glob, Grep, Write, Task
argument-hint: path/to/issue-report.md [optional: path/to/codebase]
context: fork
agent: general-purpose
---

# Architectural Rubric Generation v11

## Overview

Generate context-specific YAML rubrics for evaluating whether patches **conform to system architecture and design patterns** using prose-based quality anchors and priority-ordered axes. No numeric scores, no discrete levels, no weights.

**Core Principle**: "Raw metrics measure 'what is', context determines 'what matters'". Each axis describes what ideal and poor conformance look like, grounded in the specific codebase's architectural patterns.

**Critical Scope Boundary**: This rubric evaluates **architectural conformance and design integrity**, NOT implementation correctness. Syntax errors, bugs, and runtime behavior are explicitly out of scope.

**Key Design Choice**: This rubric does not prescribe numeric levels or weights. Instead, each axis provides prose anchors describing ideal and poor conformance, and axes are ordered by priority (primary / secondary / minor). The evaluator uses these to write qualitative assessments and reach a categorical verdict.

## Scope Clarification

**IN SCOPE (Architecture &amp; Design):**
- Does the change follow established architectural styles?
- Does it respect architectural boundaries?
- Does it maintain design patterns used in the system?
- Does it preserve the structural relationships established in the codebase?
- Does it align with the system's structural organization?

**OUT OF SCOPE (Implementation Correctness):**
- Are there syntax errors?
- Are there bugs in the logic?
- Does it work correctly at runtime?
- Are edge cases handled?
- Is error handling complete?

**The Distinction**: A patch can be architecturally excellent (follows patterns, respects boundaries, maintains structure) while having bugs. Conversely, a patch can work perfectly but violate architectural principles. This rubric measures ONLY the former.

## Arguments

**Usage**: `/architectural-rubric-generation-v11 path/to/issue-report.md [optional: path/to/codebase]`

- **First argument (required)**: Path to the issue report file
- **Second argument (optional)**: Path to the codebase directory (defaults to current working directory)

## When to Use

Use when:
- Given an issue report requiring a code fix
- Need to evaluate whether a patch maintains architectural integrity
- Want qualitative, prose-based assessment rather than numeric scoring
- Want to assess design conformance independent of implementation correctness

Do NOT use for:
- Evaluating functional/behavioral correctness
- Checking for bugs or syntax errors
- Performance benchmarking
- Security vulnerability assessment
- Code review (use code review rubrics instead)

## Workflow

### Step 1: Read Issue Report and Scan Codebase

In a single parallel tool call, do both:

1. **Read the issue report** at the provided path
2. **Glob for project structure** — top-level directories, config files (e.g., `**/setup.py`, `**/pyproject.toml`, `**/package.json`, `**/Cargo.toml`), and entry points

From the issue report, extract:

- Problem description
- Affected components (if mentioned)
- Expected behavior
- Context clues about system design

**Classify issue type:**

- Bug fix: restoring or correcting behavior that is demonstrably wrong per documented spec. Expect minimal structural change.
- Feature addition: adding capability not previously present. Structural change expected.
- Refactoring: restructuring internals without changing external behavior.
- Architectural change: altering component boundaries, interfaces, or layering.

**When the classification is ambiguous** (e.g., a fix that requires new structure): classify by the primary driver of the change, document the ambiguity in metadata, and explain the choice.

Store the issue file path and its parent directory for metadata and output location.

From the glob results, identify components mentioned in the issue, entry points, and files likely to be modified. This provides the scope for Step 2.

### Step 2: Explore Architecture

Use Task tool with `subagent_type="Explore"` and thoroughness `"very thorough"` to analyze the codebase architecture.

**Exploration prompt structure:**

```
Perform an evidence-based architecture review of the codebase at: [codebase path]

## Role
You are a senior software architect analyzing architectural styles, design patterns, and quantitative structural metrics strictly from source code evidence.

**CRITICAL**: Focus on DESIGN and ARCHITECTURE, not implementation correctness. Ignore bugs, syntax errors, or runtime behavior. Analyze structure, patterns, and boundaries only.

## Exploration Strategy
1. Scan top-level directories and configuration files to build a mental map
2. Identify entry points (main, app, server files)
3. Follow dependency chains from entry points to core logic
4. Examine interfaces/abstractions before implementations
5. Determine which structural properties are significant for this codebase and issue

## Issue Context
Issue Type: [bug fix / feature / refactoring / architectural change]
Affected Components: [list from issue or "not specified"]
Problem: [brief summary]

## Focus Areas

### Core Components & Dependencies
- Identify major components and their responsibilities
- Map dependency relationships and directionality
- Note any layering or ordering patterns in how components depend on each other

### Architectural Styles
Identify styles: Layered, Hexagonal, MVC, Event-driven, Microservices, etc.

For each identified style:
- **Evidence**: Cite specific files, directories, imports
- **Adherence**: strong / partial / weak
- **Confidence**: 0.0-1.0 score

### Design Patterns
Identify patterns: Factory, Strategy, Repository, Observer, Singleton, etc.

For each pattern:
- **Location**: Files/directories where it appears
- **Evidence**: Code structure demonstrating pattern
- **Scope**: system-wide / subsystem-specific / component-specific
- **Confidence**: 0.0-1.0

Use standard pattern terminology consistently.

### Cross-Cutting Patterns
Identify system-wide structural patterns and conventions that cut across multiple components. Look for whatever is structurally present — examples include context management, dependency injection, configuration management, error handling conventions (structural approach only, not correctness), and state management, but the relevant patterns are whatever this codebase actually uses.

### Architectural Boundaries
Identify critical boundaries that must not be violated (e.g., "higher-level modules must not import from lower-level implementation details").

For each boundary:
- **Boundary description**
- **Evidence**: How it's enforced (imports, module structure)
- **How to detect violations** (structural checks, not runtime checks)

### Code Organization
- File structure and module boundaries
- Naming conventions
- Layering conventions

## Evidence Requirement
- Every claim must cite concrete evidence (files, imports, code structure)
- If insufficient evidence, state "insufficient evidence"
- Do not guess or assume

## Output Format
Provide structured analysis with:
1. System Overview
2. Core Components (with responsibilities)
3. Architectural Styles (with confidence scores)
4. Design Patterns (with confidence scores and scope)
5. Cross-Cutting Patterns
6. Architectural Boundaries (with detection methods)
7. Code Organization
8. Uncertainties (what could not be determined)
```

### Step 3: Determine Axes & Priority

Based on the exploration results, identify which structural properties are most significant for the issue type and codebase.

**Axis derivation**: Derive axis names and descriptions from what patterns, boundaries, and structural properties the exploration actually surfaced. Include only axes for which the exploration produced concrete evidence (confidence >= 0.6). Do not include axes for structural properties that are absent or irrelevant in this codebase.

**Priority classification**: Assign each axis a priority level based on what the exploration revealed:

- **Primary**: Load-bearing for this issue type. A violation here would represent a fundamental architectural problem with the patch. Expect 1-2 primary axes.
- **Secondary**: Relevant and important, but a minor deviation here is not decisive on its own. Expect 1-3 secondary axes.
- **Minor**: Worth evaluating but unlikely to be the deciding factor in an overall assessment. Expect 0-2 minor axes.

Consider:
- Which patterns and boundaries are most load-bearing for this issue type?
- Which structural properties are most at risk from the likely patch?
- What did the exploration reveal about where architectural debt or fragility exists?
- Issue type provides context for interpreting what matters: a bug fix calls for minimal structural change, a feature addition calls for extensibility, a refactoring calls for measurable structural improvement.

### Step 4: Generate YAML Rubric

Dispatch a `general-purpose` subagent to write the rubric file. The subagent has no access to prior conversation history, so pass all necessary context explicitly in the prompt.

**What to pass to the subagent:**
- Full absolute output file path (`rubric.yaml` in the same directory as the issue report)
- Issue context: filename, summary, type, type rationale, risk level, affected components, generated date
- Axes with priority levels, descriptions, and rationale (from Step 3)
- Full architecture exploration output (from Step 2)

**Subagent prompt template** (populate all `[bracketed]` fields before dispatching):

```
You are generating an architectural rubric YAML file. Write the file at the path specified below. Do not create any other files.

## Output File
Path: [full absolute path to rubric.yaml]

## Issue Context
Issue file: [filename only, e.g. issue-report.md]
Issue summary: [one-sentence summary grounded in issue description]
Issue type: [bug_fix | feature_addition | refactoring | architectural_change]
Issue type rationale: [one sentence explaining the classification]
Risk level: [low | medium | high]
Affected components: [list]
Generated date: [YYYY-MM-DD]

## Axes with Priority
[For each axis determined in Step 3, one entry each:]
[axis_name]: priority=[primary | secondary | minor], rationale=[why this priority given what exploration found]

## Architecture Exploration Results
[Paste the full output from the Step 2 exploration subagent here]

## Instructions

Derive axis names and descriptions from what patterns, boundaries, and structural properties the exploration results surfaced. Include only axes for which the exploration produced concrete evidence (confidence >= 0.6). Do not include axes for structural properties that are absent or irrelevant in this codebase.

Use the axis priorities provided above. Do not reassign priorities.

For each axis, write two prose anchors:
- **ideal_conformance**: A paragraph describing what a patch looks like that fully respects this architectural dimension. Be specific to this codebase — reference actual patterns, files, and conventions found during exploration.
- **poor_conformance**: A paragraph describing what violations of this dimension look like. Be specific — describe the kinds of structural problems that would indicate the patch disregards this aspect of the architecture.

These anchors are qualitative guides, not scoring criteria. They describe the ends of a spectrum; a real patch will fall somewhere between them.

**CRITICAL — Property-Based Anchors**: Ideal conformance anchors must describe the structural property or invariant the fix must achieve, not the specific function, method, or code pattern that achieves it. Multiple mechanisms may satisfy the same property. The evaluator should assess whether the property holds, not whether a specific mechanism was used.

Do NOT include:
- Numeric scores or levels (no 0-5 scale)
- Numeric weights (no decimal weights summing to 1.0)
- Scoring guides or formulas
- Grade scales or thresholds

Write a YAML file with this structure:
```

**YAML structure** (embed verbatim in the subagent prompt after the instructions above):

```yaml
metadata:
  issue_file: "issue-report.md"  # filename of sibling issue report
  issue_summary: "<one-sentence summary grounded in issue description>"
  issue_type: "bug_fix | feature_addition | refactoring | architectural_change"
  issue_type_rationale: "<one sentence explaining why this classification was chosen, especially if ambiguous>"
  risk_level: "low | medium | high"
  affected_components: ["component1", "component2"]
  generated_date: "YYYY-MM-DD"
  evaluation_scope: "architectural_conformance"  # NOT implementation_correctness
  evaluation_format: "prose"  # no numeric scoring
  rubric_version: "v11"

architectural_context:
  primary_style: "<architectural style name>"
  style_evidence: "<specific files/structure showing style>"
  style_confidence: 0.X

  key_patterns:
    - name: "<standard pattern name>"
      evidence: "<file paths and structure>"
      scope: "system-wide | subsystem-specific | component-specific"
      confidence: 0.X

  critical_boundaries:
    - boundary: "<boundary description>"
      evidence: "<specific constraint observed>"
      violation_check: "<how to detect structural violations in patch>"

axes:
  [axis_name_derived_from_exploration]:
    priority: "primary | secondary | minor"
    priority_rationale: "<why this priority given what exploration found>"
    description: "<what this axis evaluates, grounded in what was found>"
    baseline_context: "<current state of this structural property in the codebase>"

    ideal_conformance: |
      <Paragraph describing what a patch looks like that fully respects this
      architectural dimension. Reference specific patterns, files, conventions,
      and metrics from this codebase. Be concrete — an evaluator reading this
      should be able to picture the structural characteristics of an ideal patch.

      IMPORTANT: Describe the structural PROPERTY or INVARIANT the patch must
      achieve, not the specific mechanism used to achieve it. Multiple
      implementations may satisfy the same property.>

    poor_conformance: |
      <Paragraph describing what violations of this dimension look like.
      Describe specific structural problems — pattern bypasses, boundary
      crossings, coupling increases, etc. An evaluator reading this should
      be able to recognize these problems in a real patch.>

evaluation_guidance: |
  ## How to Use This Rubric

  This rubric provides architectural context and qualitative anchors for evaluating
  patches. It does NOT prescribe numeric scores or grades.

  **For each axis:**
  1. Read the axis description and baseline context
  2. Read both prose anchors (ideal and poor conformance)
  3. Analyze the patch's structural characteristics on this dimension
  4. Write a prose assessment describing where the patch falls relative to the anchors
  5. Cite specific evidence (file:line references) for all claims

  **Priority ordering:**
  - Primary axes are load-bearing — problems here are fundamental
  - Secondary axes are important but a minor deviation is not decisive alone
  - Minor axes are worth noting but rarely decisive

  **Overall assessment:**
  After evaluating all axes, write an overall prose summary and assign a
  categorical verdict: High / High with concerns / Acceptable / Low
  architectural quality. "High" means no gaps from ideal conformance; "High
  with concerns" means no primary-axis violations but some minor gaps noted.

  ## Non-Architectural Artifacts

  Non-functional artifacts in the patch (debug scripts, reproduction scripts, test
  files outside the project's test infrastructure) are outside the scope of
  architectural assessment. Note their presence in the patch_summary but do not
  factor them into axis assessments or the overall verdict.

  ## Scope Reminder

  **CRITICAL**: Ignore bugs, syntax errors, or runtime correctness.
  Only evaluate structural conformance to architectural patterns and boundaries.

  A patch with perfect architectural conformance may still have bugs.
  A patch that works perfectly may still violate architecture.
  This rubric measures ONLY the architectural dimension.
```

**Style constraints** (embed verbatim in the subagent prompt):
- Use specific tokens and names from the issue description and codebase
- Bind each anchor to exact paths/symbols seen in exploration
- Ideal and poor anchors must be clearly distinct — not just negations of each other
- Anchors should be specific enough that an evaluator can match real patch characteristics to them
- Focus on DESIGN properties, not correctness properties
- Anchors must describe structural PROPERTIES, not specific MECHANISMS. The evaluator assesses whether a property holds, not whether a particular function or method was used. Examples:
  - **Mechanism-specific (AVOID):** "The fix calls `rhs.bump_prefix()` before change_map construction to shift all rhs aliases into a non-colliding namespace"
  - **Property-based (PREFER):** "Newly generated aliases are guaranteed to not appear as keys in the change_map, preserving the disjointness assertion without removing it"
  - **Mechanism-specific (AVOID):** "The fix adds `SQLiteNumericMixin` to Window's inheritance chain"
  - **Property-based (PREFER):** "CAST wrapping is applied at the correct compositional level — around the complete window expression output, not around the inner function expression alone"

**Critical requirements** (embed verbatim in the subagent prompt):
- Every pattern/boundary must have evidence from exploration
- Only include patterns with confidence >= 0.6
- Anchors must be context-appropriate for issue type
- NO anchors about bugs, syntax, or runtime correctness
- Each axis must have both ideal_conformance and poor_conformance anchors
- Anchors must be substantive paragraphs, not single sentences

**Common mistakes to avoid** (embed verbatim in the subagent prompt — use the table from the "Common Mistakes to Avoid" section at the bottom of this skill).

**Scope red flags** (embed verbatim in the subagent prompt — use the list from the "Red Flags" section at the bottom of this skill).

**Final line of the subagent prompt** (append after all embedded content above):

```
## Before Confirming

Verify the file you wrote satisfies all of the following. If any check fails, fix the file and re-check.

- All required top-level keys present: metadata, architectural_context, axes, evaluation_guidance
- metadata.evaluation_scope is "architectural_conformance", evaluation_format is "prose", rubric_version is present
- Each axis has: priority, priority_rationale, description, baseline_context, ideal_conformance, poor_conformance
- At least one axis has priority "primary"
- Anchors are substantive paragraphs (not single sentences) and clearly distinct (not just negations)
- Anchors describe structural properties, not specific mechanisms
- No numeric scoring anywhere (no weights, levels, score thresholds, "0-5 scale")
- No implementation correctness language in anchors ("bug-free", "works correctly", "passes tests")
- evaluation_guidance includes position on non-architectural artifacts

After verifying, confirm the output file path.
```

### Step 5: Complete

Confirm the rubric file has been created.

## Common Mistakes to Avoid

| Mistake | Fix |
|---------|-----|
| Generic anchors | Bind to specific files/patterns from exploration |
| Anchors that are just negations of each other | Describe distinct structural characteristics for ideal and poor |
| Sneaking in numeric scoring | No weights, no levels, no score thresholds |
| Low-confidence patterns | Only use patterns with confidence >= 0.6 |
| Single-sentence anchors | Each anchor should be a substantive paragraph |
| Creating extra files | Only create the rubric YAML file |
| Not verifying output file | Use Read tool to confirm before completing |
| Including bug/syntax criteria | Focus ONLY on structural conformance, not correctness |
| Confusing "complex" with "buggy" | High complexity is a structural property, not a quality judgment |
| Missing priority rationale | Every axis needs a reason for its priority level |
| All axes at same priority | There should be meaningful differentiation |
| Mechanism-specific anchors | Describe the structural property or invariant the fix must achieve, not the specific function, method, or code pattern that achieves it. AVOID: "The fix calls `rhs.bump_prefix()` before change_map construction". PREFER: "Newly generated aliases are guaranteed to not appear as keys in the change_map, preserving the disjointness assertion". Multiple mechanisms may satisfy the same property — the evaluator assesses whether the property holds, not whether a particular mechanism was used. |

## Red Flags - When You're Violating Scope

If you include anchors about any of these, STOP and revise:
- "Code is bug-free"
- "Handles edge cases correctly"
- "No syntax errors"
- "Error handling is complete"
- "Works as expected"
- "Passes tests"
- "Correctly implements feature"

**These are implementation correctness criteria, not architectural conformance criteria.**

## Output

Single file: `rubric.yaml` in the same directory as the issue report file (as a sibling).
