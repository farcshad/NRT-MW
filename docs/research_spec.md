# NRT-MW vertical-prototype research specification

This document records the scientific requirements supplied for the initial
implementation. It is the repository's source of truth for the vertical slice.

## Construct

NRT-MW evaluates whether access to a structurally analogous solved source
problem causally improves an LLM's ability to solve a novel, independently
solvable target. The intended construct is relational solution transfer, not
ordinary deduction, extra-context benefit, surface matching, literal copying,
memorized scientific knowledge, or renderer and answer-position shortcuts.

The source and target instantiate the same abstract causal solution schema with
different entity codebooks, terminology, numerical parameters, and irrelevant
facts. Gold answers and distractor validity come only from an executable
symbolic verifier. Language models must never generate or judge gold labels.

## Prototype scope

The only implemented schema is **convergence**:

- a destination requires a total effect at or above a threshold;
- no single safe action can deliver that total;
- individually safe actions travel along distinct routes;
- arrivals must be within a stated synchronization tolerance;
- their combined effect reaches the destination threshold;
- route availability, capacity, intermediate safety, timing, and schedule
  constraints must all hold.

Worlds explicitly represent entities and roles, routes, state variables,
actions, arrival rules, constraints, goal conditions, and plans. Integer
parameters are bounded so finite exact search is tractable.

## Episode requirements

Each canonical episode contains:

- `convergence-v1` schema identity;
- a source world and independently verified source solution;
- a target world;
- a gold role mapping;
- a target question and symbolic answer options;
- verifier-approved answer indices;
- an internally valid, surface-matched wrong source;
- difficulty and generation metadata;
- versioned provenance and random seed.

Source and target are independently instantiated. Stored gold plans are selected
by the exact symbolic solver; constructive plans are discarded after serving as
solvability witnesses. Literal reuse of source path
roles, magnitudes, and start times after role mapping must fail in the target.
An item is rejected if either world is unsound, option validity is ambiguous,
codebooks overlap, prose cannot round-trip to the symbolic plan, a distractor
verifies, or literal copying succeeds.

## Paired experimental conditions

All conditions reuse one immutable target payload:

1. `target_only`: target and options only.
2. `valid_source`: solved structurally corresponding source, then target.
3. `surface_similar_wrong_source`: internally valid source demonstrating one
   large direct action, then the same target.

The wrong source shares the valid source's invented surface terminology and is
matched on route and irrelevant-fact counts. Its large direct action is safe in
its own world but structurally inappropriate in a target where intermediate
safety limits require divided, synchronized actions.

## Safeguards

- Every rule needed to solve a target is stated in its rendering.
- Surface domain terminology is crossed independently with the schema.
- Source and target proper-name codebooks are disjoint.
- Correct positions follow a seed-independent balancing schedule.
- Options are transformations of symbolic plans, never arbitrary prose.
- All stored option labels are re-derived by the verifier during audit.
- Exact model versions, prompts, and decoding settings belong to later
  evaluation protocols, not generator development.
