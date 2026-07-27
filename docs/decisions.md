# Scientific and implementation decisions

## D1. Independently solvable targets

**Decision.** Render every transition rule and constraint needed for target
solution. The source facilitates discovery of convergence but supplies no
missing target fact.

**Alternatives considered.** Omitting a target rule and requiring candidate
inference from the source.

**Reason.** The primary construct is Gick–Holyoak-style problem-solving
facilitation. A source-required inference task cannot distinguish analogy from
generic use of necessary extra information.

**Validity threat.** Highly capable models may solve targets at ceiling. The
next pilot must calibrate relational depth and distraction without removing
self-containment.

## D2. One action per path

**Decision.** A plan may use each path at most once in this vertical slice.

**Alternatives considered.** Repeated actions and continuous flow.

**Reason.** This yields a finite, auditable action space and isolates spatial
division plus synchronization. Repetition would introduce a second temporal
accumulation schema before convergence itself is validated.

**Validity threat.** The action language is narrower than natural intervention
planning. Later schemas may require repeated actions.

## D3. Integer bounded search and canonical subset

**Decision.** Use bounded integer magnitudes and start times. The solver
enumerates the finite space deterministically and returns up to 256 valid plans.

**Alternatives considered.** Floating-point optimization, constraint-programming
dependencies, or storing all valid schedules.

**Reason.** Integer arithmetic makes verification exact and dependency-free.
Returning a canonical subset avoids huge equivalence classes created by
oversupply and global time shifts.

**Validity threat.** The selected solver ordering is an engineering convention,
not a cognitive model. Evaluation scores only answer options, not agreement
with the solver's first plan.

## D4. Constructive generation followed by independent verification

**Decision.** Construct at least one synchronized solvability witness, then run
the public exact solver and select its first canonical valid plan as gold. The
public verifier independently rechecks the witness, solver output, and options.

**Alternatives considered.** Pure rejection sampling from arbitrary worlds or
trusting construction without verification.

**Reason.** Pure rejection is inefficient; trusting construction risks silent
generator bugs. The staged approach guarantees tractability while ensuring that
stored gold answers come from the executable solver rather than the constructor.

**Validity threat.** Constructive patterns could leak into numerical
distributions. Parameter distributions are exposed by audit and must be tested
for learnable shortcuts before benchmark release.

## D5. Wrong source uses a valid large direct action

**Decision.** The wrong source has the same invented surface terminology and
matched route/filler counts as the valid source, but its safe solution is one
large direct action. That strategy violates target intermediate safety.

**Alternatives considered.** Random irrelevant prose, unsynchronized divided
actions, or a route-capacity mismatch.

**Reason.** Random text is a weak context control. A valid direct-action example
creates an identifiable negative-transfer temptation and tests whether the model
respects target constraints.

**Validity threat.** Strategy and rendered source statistics may still be
distinguishable. Exact token-length matching is intentionally not claimed.
Future validation should quantify length, syntax, and perplexity differences and
add other wrong-source mechanisms.

## D6. Literal copy after gold role mapping

**Decision.** Literal copying maps source path identities through the gold role
mapping while preserving source magnitudes and start times.

**Alternatives considered.** Reusing raw source identifiers, which would always
fail trivially, or permitting numerical rescaling.

**Reason.** Role mapping removes a vocabulary-only obstacle. Failure therefore
requires adaptation to target route availability, magnitude, capacity, or
timing parameters.

**Validity threat.** A failed copied plan does not by itself prove that every
successful plan performs sophisticated adaptation; it only rules out this
specific literal strategy.

## D7. Six fixed transformation types and balanced position

**Decision.** Each episode has one correct option and five verifier-backed
distractors. Correct index is `episode_index mod 6`.

**Alternatives considered.** Random option counts, random position sampling, or
arbitrary textual distractors.

**Reason.** A deterministic rotation guarantees balance for any reasonably
sized generated set and remains independent of item semantics.

**Validity threat.** Fixed option count and transformation mix may support
format learning. Final evaluations should randomize presentation labels while
preserving the frozen canonical order and include open-plan generation as a
secondary measure.

## D8. Deterministic parseable rendering

**Decision.** Use three deterministic introduction/fact-order variants.
Rendered option plans round-trip to canonical actions.

**Alternatives considered.** LLM paraphrasing or a single rigid template.

**Reason.** Determinism and parsing protect semantic fidelity. Limited variants
allow an initial renderer-sensitivity check without external dependencies.

**Validity threat.** Three templates are insufficient for linguistic
generalization claims. A separately audited renderer expansion is required
before such claims.

## D9. Internally visible roles, externally invented terminology

**Decision.** Stable internal roles support gold mappings; renderers expose only
invented names and mechanistic descriptions.

**Alternatives considered.** Nonsense predicates with no causal semantics or
real biology/chemistry vocabulary.

**Reason.** Invented but coherent mechanisms reduce memorized-knowledge
dependence while retaining readable problem structure.

**Validity threat.** Generic words such as “capacity” and “safety” carry useful
semantics. This is intended for independent target solvability, but an abstract
symbolic renderer should later measure dependence on those cues.
