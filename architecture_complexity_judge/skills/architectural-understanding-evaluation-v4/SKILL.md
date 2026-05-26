---
name: architectural-understanding-evaluation-v4
description: Evaluate how much codebase-specific architectural understanding is required to solve a problem — patch-guided exploration with structured YAML output
allowed-tools: Bash, Read, Edit, Glob, Grep, Write, Agent
argument-hint: path/to/problem_statement.md path/to/patch.diff path/to/repo/
context: fork
agent: general-purpose
---

# Architectural Understanding Evaluation v4

## Overview

Evaluate how much **codebase-specific architectural and system design understanding** is required to correctly solve a given problem. Uses patch-guided exploration to assess structural depth, then produces a structured YAML evaluation.

**Core Principle**: Measure the depth and breadth of architectural knowledge needed to arrive at a correct solution — not the difficulty of the solution, not the quality of the patch, not implementation correctness.

**Evaluatee Baseline**: The imagined solver is a **skilled engineer who is completely new to this codebase (cold-start)**. They have full knowledge of general programming, language semantics, external libraries, and domain concepts. What they lack is any familiarity with *this codebase's* structure, conventions, and invariants. All assessments measure only what such an engineer would need to acquire about *this specific codebase* before they could produce the correct patch.

**Critical Distinctions**:

- A problem can be **hard but localized** (complex algorithm, one function, no architectural knowledge needed)
- A problem can be **easy but architectural** (simple change, but requires understanding how five subsystems connect)
- This rubric measures ONLY the architectural understanding dimension

**What "architectural understanding" means here**: Codebase-specific knowledge of how the system is structured — component relationships, data flow, invariants, contracts, conventions, design patterns as implemented in this specific codebase. NOT general domain knowledge (e.g., "how OAuth works"), NOT algorithmic knowledge, NOT language expertise, NOT external library APIs.

**What does NOT count as architectural knowledge**:
- General Python/language semantics
- External library or framework APIs (e.g., how fsspec works, what SQLAlchemy does)
- Domain knowledge (e.g., HTTP spec, OAuth protocol)
- Algorithmic knowledge

Only knowledge that is specific to how *this* codebase is structured counts.

## Arguments

**Usage**: `/architectural-understanding-evaluation-v4 path/to/problem_statement.md path/to/patch.diff path/to/repo/`

- **First argument (required)**: Path to `problem_statement.md` — description of the problem to solve
- **Second argument (required)**: Path to `patch.diff` — the patch that resolves the problem
- **Third argument (required)**: Path to `repo/` — the full codebase directory

## When to Use

Use when:

- Evaluating how much architectural understanding a problem requires
- Filtering a dataset to find problems requiring deep system understanding
- Categorizing problems by architectural reasoning complexity
- Benchmarking AI agents on architectural reasoning capability

Do NOT use for:

- Evaluating patch quality or correctness
- Evaluating architectural conformance of a solution
- Assessing code quality
- Measuring implementation difficulty or algorithmic complexity

## Workflow

### Step 1: Read the Instance

Read the problem statement and patch from the provided paths.

```
problem_statement_path = <first argument>
patch_path             = <second argument>
repo_path              = <third argument>
```

Read `{problem_statement_path}` and `{patch_path}` in a single parallel tool call.

**Extract from the problem statement:**

- What is the reported symptom or desired behavior?
- What components are mentioned (if any)?
- How specific or vague is the problem description?

**Extract from the patch:**

- Which files were changed?
- What is the nature of each change (new code, modification, deletion)?
- How many distinct areas of the codebase are touched?
- Does the patch contain **multiple independent changes** — fixes to separate, unrelated problems bundled in one commit? If so, note each independent change separately. (See multi-change guidance in Step 4.)

### Step 2: Trivial Check

Before investing in exploration, check if the patch is **obviously trivial**.

**Fast-path to Localized ONLY if ALL of these are true:**

- The patch changes only comments, documentation, string literals, or formatting
- No logic, control flow, or data flow is modified
- The change is entirely cosmetic or textual

**If ANY logic is touched, even a single line, proceed to full exploration.** Small patches frequently require deep architectural understanding — do not assume otherwise.

The fast-path is a shortcut for skipping exploration, not a ceiling on the final verdict. After full exploration, if no codebase-specific architectural understanding was needed, the final verdict should be trivial regardless of whether the patch modifies logic.

If fast-pathing: skip to Step 4 and produce output with `fast_path: true`, structural depth `localized`, all axes assessed as minimal, exploration surface area `low`, and final verdict `trivial`.

### Step 3: Patch-Guided Exploration

Starting from the files changed in the patch, explore outward into the repository to assess how much architectural context is needed to arrive at this solution.

**Use an Agent with `subagent_type="Explore"`** for the exploration. Pass all necessary context since the subagent has no access to conversation history.

**Exploration prompt structure:**

```
You are evaluating how much architectural understanding of a codebase is required to solve a specific problem. You are NOT evaluating the quality of the solution — you are assessing how much of the system's architecture someone would need to understand before they could arrive at the correct solution.

IMPORTANT SCOPE CONSTRAINT: Only count knowledge that is specific to how this codebase is structured. Do NOT count:
- General language semantics (e.g., Python GIL behavior, reference counting)
- External library or framework APIs (e.g., how fsspec works, what SQLAlchemy does)
- Domain knowledge (e.g., HTTP spec, OAuth protocol)
- Algorithmic complexity

## Instance
Problem statement:
[paste full problem statement]

Patch (files changed):
[paste list of changed files and a summary of what changed in each]

Codebase location: [repo_path]

## Exploration Instructions

Starting from each file changed in the patch, explore outward to understand the architectural context. For each changed file:

1. **Immediate context**: Read the changed file. What module/component does it belong to? What is its role?

2. **Callers and callees**: What calls the changed code? What does the changed code call? Trace outward until you cross an architectural boundary or the relevant context is clear — don't trace further than needed.

3. **Cross-boundary context** (pursue only when step 2 reveals cross-boundary dependencies): Investigate whichever of the following are relevant to this specific change — skip any that aren't:
   - Interfaces, contracts, or protocols the changed code participates in
   - Data flow paths into and out of this code
   - Shared state or invariants spanning beyond the changed code (codebase-specific only)
   - Architectural patterns governing this area (layering, plugin systems, event-driven, etc.)
   - Sibling implementations that establish conventions a solver would need to follow

4. **Comprehension density**: For each file you read, assess: if a cold-start engineer already knew to open this file, how hard would it be to extract the relevant architectural insight from it? Is the key invariant documented, visible in the code, or only apparent from tracing runtime behavior?

5. **Rejected fix paths**: Identify 1–3 plausible-but-wrong fix approaches that a cold-start engineer might attempt and explain why each would fail due to codebase-specific architecture. If no such paths exist — i.e., the correct fix is self-evident from the changed file alone without codebase-specific knowledge — state that explicitly (this is evidence for a lower verdict).

## Output

Provide a single combined summary (do not repeat findings per-file and then again in a summary):

- **Files explored**: Enumerated list of all distinct file paths read (one per line, each listed once)
- **Areas/modules**: Total count of distinct areas explored
- **Architectural findings**: Key codebase-specific relationships, invariants, and conventions discovered. For each, note whether it is visible in the file itself, discoverable from sibling code, or only emergent from cross-file interaction.
- **Coordination assessment**: Whether the *changes themselves* vs the *reasoning to arrive at them* require cross-boundary coordination (note when these diverge)
- **Comprehension density**: How hard is it to extract the relevant architectural understanding once you know where to look?
- **Rejected fix paths**: Each rejected path and why it fails due to codebase-specific architecture
```

### Step 4: Assess and Write Output YAML

Based on the exploration results, assess each axis, determine the verdicts, and write the evaluation output directly to `arch_understanding_complexity.yaml` in the same directory as `{problem_statement_path}`. **Do not produce intermediate prose — go straight from exploration findings to YAML output.**

**Before writing, verify:**

- `file_count` equals `len(files_explored)` and all paths are distinct, substantive reads
- No out-of-scope evidence (external library, domain, or general language knowledge) in implicit_knowledge or insight_density
- Axis level values are not all identical — if they are, reassess each independently
- If cross_component + moderate surface area: final_verdict.rationale explains the moderate vs high judgment
- rejected_fix_paths has 1–3 entries, each with `path` and `why_wrong` referencing codebase-specific architecture

**Do not re-read the file after writing.** Verify correctness before the write, not after.

Use the reference material below to inform the YAML you write.

#### Axis Assessment Rules

- **Axis independence**: Assess each axis by its own diagnostic question against exploration findings. Do NOT derive axis values from the structural depth. Assess axes first, then determine structural depth from the axes.
- **Cross-component anti-template guard**: After assessing axes for a cross_component structural depth, verify at least one non-density axis diverges from the others. Uniform values suggest template-matching.
- **Scope guard**: Every piece of evidence must be codebase-specific. Strike general language, external library, or domain knowledge.
- **Problem statement discount**: If the problem statement provides exact file, line, root cause, or fix approach, discount insight_density and implicit_knowledge accordingly.

#### Axis Scales

**Scope of Context** — How many files/modules/subsystems must you understand?

- **minimal**: Reading just the changed file is sufficient.
- **single_component**: Need the component's internal design, types, conventions.
- **multiple_components**: Need several components and how they relate.
- **system_spanning**: Need the overall system architecture.

**Dependency Chain Depth** — How many architectural boundary crossings from the change site? (Intra-file hops = 0-1, shallow.)

- **shallow**: 0-1 hops. Self-contained or immediate dependencies.
- **moderate**: 2-3 hops through a few layers.
- **deep**: 4+ hops through many layers of abstraction.

**Implicit Knowledge** — How much codebase-specific knowledge isn't obvious from the changed code?

- **minimal**: Locally understandable.
- **some_conventions**: Naming, file organization, or coding style conventions.
- **architectural_conventions**: Design patterns, layering rules, structural conventions.
- **deep_invariants**: System-wide invariants or implicit contracts emergent from structure.

**Coordination Complexity** — Assess at TWO levels (changes coordination vs reasoning coordination). Final label = higher of the two. Note in prose when they diverge.

- **independent**: Each change derivable independently, no cross-boundary reasoning.
- **locally_coordinated**: Consistency within one component only.
- **cross_boundary**: Cross-component coordination or cross-boundary reasoning needed.
- **system_wide**: Cross-cutting concern requiring system-level understanding.

**Insight Density** — How hard to extract architectural understanding, assuming you know which files to read?

- **low**: Documented or directly visible. Reading carefully suffices.
- **moderate**: Discoverable from sibling code or cross-referencing two components.
- **high**: Undocumented, only emergent from runtime behavior or cross-component interaction.
- **expert**: Emergent from synthesizing multiple design decisions at runtime.

#### Structural Depth

- **localized**: Contained within a single function or file.
- **component_scoped**: One module/component's internal design.
- **cross_component**: Multiple components interacting — data flow, shared contracts.
- **system_wide**: System's overarching architecture — design philosophy, system-spanning invariants.

Determination: minimal axes → localized; one component's internals → component_scoped; multi-component relationships → cross_component; system-level architecture → system_wide. Tiebreaker: highest axis.

`cross_component` spans a wide range — use the final verdict to express the gradient, not a different structural depth.

#### Exploration Surface Area

Count only files requiring substantive reading. Derive `file_count` from `files_explored`.

- **low**: 1–3 files, one area
- **moderate**: 4–8 files, 2–3 areas
- **high**: 9–15 files, 3+ areas
- **extensive**: 16+ files or majority of codebase

#### Multi-Change Patches

If the patch contains independent changes: evaluate each separately, take max per axis, state which change drove the verdict.

#### Final Verdict

Derive the final verdict from the axis assessments, structural depth, surface area, and insight density together. The verdict should reflect the overall architectural understanding burden — not a mechanical lookup.

When structural depth is `cross_component` and surface area is `moderate`, the verdict is genuinely ambiguous between moderate and high. Explain in the rationale which factors (tight coupling, emergent invariants, multi-boundary reasoning, insight density) drove the judgment.

**Output schema:**

```yaml
metadata:
  instance_id: "<name of the instance folder>"
  evaluation_date: "YYYY-MM-DD"
  evaluator: "architectural-understanding-evaluation-v4"
  fast_path: false  # true only if trivial check fast-pathed
  multi_change_patch: false  # true if patch contains multiple independent changes

structural_depth:
  label: "localized | component_scoped | cross_component | system_wide"
  label_scale:
    localized: "Problem and solution are contained within a single function or file. Solvable by reading just that code."
    component_scoped: "Need to understand one module or component's internal design — its pieces, how they fit together — but not much beyond its boundaries."
    cross_component: "Need to understand how multiple components interact — data flow between them, shared contracts, integration points."
    system_wide: "Need to understand the system's overarching architecture — design philosophy, invariants spanning the whole system, emergent properties of how everything connects."
  rationale: |
    Why this structural depth was assigned, grounded in what the
    exploration revealed about structural depth.
  nearest_alternatives:
    # Explain why the level immediately above and/or below was ruled out.
    # e.g., if selected is component_scoped:
    localized: "Why localized was ruled out."
    cross_component: "Why cross_component was ruled out."

exploration_surface_area:
  label: "low | moderate | high | extensive"
  file_count: <integer — exact count of paths in files_explored list>
  area_count: <integer — number of distinct modules/areas explored>
  label_scale:
    low: "1–3 files total, concentrated in one area."
    moderate: "4–8 files total, across 2–3 areas."
    high: "9–15 files total, across 3+ areas."
    extensive: "16+ files, or a majority of the codebase needs to be navigated."
  rationale: |
    How much of the codebase needed to be navigated and why.
    Reference specific areas explored. State the exact file
    count from files_explored and area count explicitly.
  nearest_alternatives:
    # Explain why the level immediately above and/or below was ruled out.
    # e.g., if selected is moderate:
    low: "Why low was ruled out."
    high: "Why high was ruled out."

final_verdict:
  label: "trivial | low | moderate | high | expert"
  label_scale:
    trivial: "No real architectural understanding needed. Fix is derivable from the changed file alone using general programming knowledge."
    low: "Minimal architectural context. Understand one small area, shallow dependencies."
    moderate: "Meaningful architectural understanding needed. Multiple areas or non-obvious connections involved."
    high: "Substantial architectural reasoning required. Deep understanding of how several parts of the system fit together."
    expert: "Requires comprehensive understanding of the system's architecture — both deep structural knowledge and wide exploration across the codebase."
  rationale: |
    How the structural depth, exploration surface area, and insight density
    combine to produce this assessment. If multi_change_patch, state which
    change drove the verdict. This is the primary filtering label.
  nearest_alternatives:
    # Explain why the level immediately above and/or below was ruled out.
    # e.g., if selected is moderate:
    low: "Why low was ruled out."
    high: "Why high was ruled out."

rejected_fix_paths:
  - path: "Description of a plausible-but-wrong fix approach"
    why_wrong: "Why this fails due to codebase-specific architecture"
  - path: "Description of another plausible-but-wrong fix approach"
    why_wrong: "Why this fails due to codebase-specific architecture"
  # 1–3 entries. If no rejected paths exist (fix is self-evident), use:
  # - path: "None — fix is self-evident from the changed file alone"
  #   why_wrong: "N/A — no codebase-specific knowledge needed to identify the correct approach"

axes:
  scope_of_context:
    level: "minimal | single_component | multiple_components | system_spanning"
    assessment: |
      Prose assessment of how much context was required.
      Reference specific modules, components, subsystems.
      Only codebase-specific context counts.
    assessment_scale:
      minimal: "The changed code is self-explanatory. Reading just the changed file is sufficient."
      single_component: "Need to understand the component the change lives in — its internal design, its types, its conventions."
      multiple_components: "Need to understand several components and how they relate."
      system_spanning: "Need to understand the overall system architecture and how many parts fit together."
    key_evidence:
      - "path/to/file.py — reason this was relevant (codebase-specific)"
      - "path/to/other.py — reason this was relevant (codebase-specific)"

  dependency_chain_depth:
    level: "shallow | moderate | deep"
    assessment: |
      Prose assessment of dependency chain depth.
      Describe the chains traced.
    assessment_scale:
      shallow: "0-1 hops. The change is self-contained or has only immediate, obvious dependencies."
      moderate: "2-3 hops. Need to follow a chain through a few layers to understand the implications."
      deep: "4+ hops. The change sits in the middle of a long dependency chain requiring many layers of abstraction to understand."
    key_evidence:
      - "path/to/a.py → path/to/b.py → path/to/c.py — chain description"

  implicit_knowledge:
    level: "minimal | some_conventions | architectural_conventions | deep_invariants"
    assessment: |
      Prose assessment of what non-obvious codebase-specific knowledge
      is required. Describe invariants, conventions, design decisions
      discovered. Exclude general language behavior, external library
      APIs, and domain knowledge — only codebase-specific knowledge counts.
    assessment_scale:
      minimal: "The code is locally understandable. What you see is what you need to know."
      some_conventions: "Need to know naming conventions, file organization patterns, or coding style that isn't documented but is consistently applied."
      architectural_conventions: "Need to understand design patterns, layering rules, or structural conventions that govern how this part of the system works."
      deep_invariants: "Need to know system-wide invariants, implicit contracts between components, or design decisions that aren't visible in any single file but emerge from the system's structure."
    key_evidence:
      - "description of non-obvious codebase-specific invariant or convention"

  coordination_complexity:
    level: "independent | locally_coordinated | cross_boundary | system_wide"
    changes_coordination: "independent | locally_coordinated | cross_boundary | system_wide"
    reasoning_coordination: "independent | locally_coordinated | cross_boundary | system_wide"
    assessment: |
      Prose assessment of coordination requirements. Address both levels:
      (1) Do the edits themselves require cross-boundary coordination?
      (2) Does the reasoning to arrive at the changes require cross-boundary understanding?
      Note explicitly when these diverge.
    assessment_scale:
      independent: "Each changed line/file can be understood and derived independently. No cross-boundary reasoning required."
      locally_coordinated: "Changes within one component need to be consistent with each other, but reasoning stays within that component."
      cross_boundary: "Changes span multiple components and must be coordinated to maintain system invariants, OR the reasoning to arrive at the changes requires cross-boundary understanding even if the edits themselves are local."
      system_wide: "Changes touch a cross-cutting concern and must be consistent with how the entire system handles it. Reasoning requires system-level understanding."
    key_evidence:
      - "description of coordination requirement"

  insight_density:
    level: "low | moderate | high | expert"
    assessment: |
      Prose assessment of how hard it is to extract the needed architectural
      understanding from the relevant files, assuming you already know which
      files to read. Focus on whether invariants are documented, discoverable
      from reading sibling code, or only emergent from runtime interactions.
    assessment_scale:
      low: "The relevant information is documented, commented, or directly visible in the changed files. Reading carefully is sufficient."
      moderate: "The relevant conventions emerge from reading sibling code or cross-referencing two components, but are consistently applied and discoverable with normal exploration."
      high: "Key invariants are undocumented and only emerge from tracing runtime behavior or the interaction between design decisions in separate components. A cold-start engineer would likely miss them even knowing which files to read."
      expert: "The invariant is emergent — it cannot be found in any single file and requires synthesizing how multiple design decisions interact at runtime."
    key_evidence:
      - "description of why the insight is or isn't discoverable from the files"

files_explored:
  - "path/to/file1.py"
  - "path/to/file2.py"
  - "path/to/file3.py"
  # One entry per distinct file path. Multiple reads of different sections
  # of the same file count as one entry. file_count must equal len(this list).
  # Only include files that required substantive reading — not quick confirmations.
```

### Step 5: Complete

Confirm the evaluation file has been created.

## Key Principles

- **The patch is a guide, not the answer.** Use the patch to know where to look, but evaluate the architectural understanding needed to *arrive at* that patch, not the patch itself.
- **Small patch ≠ low understanding.** A one-line fix can require system-wide architectural knowledge. Never assume.
- **Codebase-specific only.** General programming knowledge, language expertise, external library APIs, and domain knowledge are out of scope. Only assess understanding of THIS codebase's architecture.
- **Cold-start baseline.** Always evaluate from the perspective of a skilled engineer who is completely new to this codebase.
- **Scale-independent structural depth.** The structural depth verdict reflects structural depth regardless of repo size. A 500-line repo can genuinely require system-wide understanding.
- **Exploration surface area is scale-dependent.** This is the explicit place where repo size matters. Always report exact file and area counts derived from `files_explored`.
- **Navigation cost ≠ comprehension cost.** Exploration surface area measures where to look; insight density measures how hard it is to understand what you find. Both feed into the final verdict.
- **Hard does not mean architectural.** A reference cycle bug requiring GC/weakref knowledge may touch 3 components in one subsystem. The GC/weakref knowledge is language expertise (not scored). Only codebase-specific component relationships count. Result: component_scoped, not system_wide.
- **No numeric scores.** All assessments are prose with categorical labels.
- **Axis labels are required.** Every axis must emit a categorical `level` label in addition to prose, to enable systematic cross-instance comparison.
- **Assess axes independently.** Each axis must be assessed on its own evidence before looking at what the structural depth implies. Uniform axis values warrant re-verification.
- **Coordination at two levels.** Always assess whether the *changes* and the *reasoning* have different coordination requirements; note when they diverge.
- **file_count is derived, not estimated.** Always compute `file_count` from the length of `files_explored`. Never set it independently.

## Common Mistakes to Avoid

| Mistake | Fix |
|---------|-----|
| Conflating difficulty with architectural understanding | A hard algorithm in one file is localized. An easy change spanning 5 subsystems is cross-component. |
| Scoring based on patch size | Patch size is irrelevant. A one-line fix can be system-wide. |
| Including domain or external library knowledge in assessment | Only codebase-specific architectural knowledge counts. "You need to understand OAuth" and "you need to know fsspec's API" are both out of scope. |
| Assuming small repo = low understanding | A small repo can have deep architectural relationships. Assess structural depth independently. |
| Skipping exploration for small patches | Unless the patch is purely cosmetic (typos, comments), always do full exploration. |
| Assessing patch quality | This rubric doesn't care if the patch is good or bad. It measures what you'd need to know to produce it. |
| Generic axis assessments | Reference specific files, components, and relationships found during exploration. |
| Fast-pathing non-trivial changes | Only fast-path if the patch touches ZERO logic. Any logic change gets full exploration. |
| Omitting axis level labels | Every axis must have a `level` field. Prose alone is not sufficient. |
| Treating cross_component + moderate as always high or always moderate | Assess the character of the cross-component understanding — tight vs loose coupling, emergent vs discoverable invariants — and explain the judgment. |
| Collapsing coordination complexity to one dimension | Always assess changes and reasoning separately; they can differ. |
| Deriving axes from the structural depth verdict | Assess each axis on its own evidence first. All axes landing at the same value is a red flag. |
| Counting code regions as files | file_count counts distinct file paths only. Reading three functions in one file = 1 file. |
| Estimating file_count independently | Always derive file_count from len(files_explored). Never estimate it separately. |
| Treating all cross_component problems as equivalent depth | Use insight_density to capture comprehension cost; don't let surface area alone determine the verdict. |
| Ignoring multi-change patches | If the patch contains independent fixes, note each one and take the max complexity per axis. |
| Equating trivial with cosmetic only | Trivial means no codebase-specific architectural understanding was needed. A logic change that requires only general programming knowledge is still trivial. |
| Counting intra-file method hops as dependency chain depth | Hops within a single class or file count as 0-1 (shallow). This axis measures architectural boundary crossings. |
| Inflating file counts with quick-confirmation reads | Only count files that required substantive reading to extract architectural understanding. Quick confirmation reads do not belong in files_explored. |

## Red Flags — When You're Evaluating the Wrong Thing

If your assessment mentions any of these, STOP and revise:

- "The patch is well-written" — you're evaluating quality, not understanding required
- "This is a difficult problem" — you're evaluating difficulty, not architectural understanding
- "The algorithm is complex" — algorithmic complexity is not architectural understanding
- "You need to understand [general concept or external library]" — only codebase-specific knowledge counts
- "The patch has bugs" — correctness is out of scope
- "This is a simple change" — simplicity of the change is irrelevant; what matters is what you need to know to arrive at it
- "Python's GIL/reference counting/GC behavior" as implicit knowledge — this is language semantics, not codebase-specific
- "file_count is approximately N" — file_count must be exact, derived from files_explored
- All five axis levels are identical — axes should be assessed independently and can diverge
