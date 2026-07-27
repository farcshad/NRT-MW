# Novel Relational Transfer Microworlds

NRT-MW is a research benchmark for testing whether access to a structurally
analogous solved source problem causally improves a language model's ability to
solve a novel, independently solvable target problem.

The current repository contains a rigorous vertical prototype for one solution
schema: **convergence**. Several individually safe interventions must travel
through separate routes, arrive within a synchronization window, and combine at
a goal to reach a required threshold.

## What the prototype distinguishes

The paired experimental design is intended to separate relational transfer from:

- ordinary target-domain deduction;
- generic benefits from additional context;
- vocabulary and surface matching;
- literal copying of source numbers and schedules;
- memorized scientific knowledge;
- answer-position and renderer shortcuts.

Every retained episode uses the same immutable target in three conditions:

1. `target_only`
2. `valid_source`
3. `surface_similar_wrong_source`

The valid source instantiates the same convergence structure as the target. The
wrong source is internally valid and surface-matched, but demonstrates a
structurally inappropriate one-large-intervention strategy.

## Symbolic guarantees

Worlds, actions, arrival rules, constraints, goals, mappings, and plans are
stored in a versioned symbolic format. Correct source and target plans come from
an exact bounded solver. Every answer option is independently checked by the
symbolic verifier.

The generator rejects episodes when:

- either source or target is unsolvable;
- gold plans fail verification;
- a distractor accidentally succeeds;
- answer correctness is ambiguous;
- source and target codebooks overlap;
- a rendered plan cannot be parsed back to its symbolic representation;
- a role-mapped literal copy of the source schedule succeeds in the target.

No language model or external API generates or judges gold answers.

## Initial dataset

The repository includes 100 reproducible prototype episodes generated with seed
42:

- [`examples/prototype_100.jsonl`](examples/prototype_100.jsonl)
- [`examples/prototype_100.jsonl.meta.json`](examples/prototype_100.jsonl.meta.json)
- [`examples/prototype_100.audit.json`](examples/prototype_100.audit.json)

The current audit reports:

- 100 retained episodes;
- zero verifier failures;
- zero ambiguous answer sets;
- zero duplicate structural targets;
- zero source-target codebook overlaps;
- zero paired-condition target differences;
- zero successful literal source-plan copies;
- balanced correct-answer positions.

This is an initial synthetic dataset for construct validation, not yet a final
human- or model-calibrated benchmark.

## Worked example

[`docs/worked_example.md`](docs/worked_example.md) presents one actual episode,
including its gold role mapping, solved source, target problem, correct adapted
solution, and failed literal-copy control.

## Installation

NRT-MW uses only the Python standard library at runtime and requires Python
3.10 or newer.

```bash
python3 -m pip install -e .
```

## Command-line interface

Generate canonical episodes:

```bash
nrt-mw generate \
  --schema convergence \
  --count 100 \
  --seed 42 \
  --output data/prototype.jsonl
```

Audit a canonical dataset:

```bash
nrt-mw audit data/prototype.jsonl
```

Render a paired condition:

```bash
nrt-mw render \
  data/prototype.jsonl \
  --condition valid_source \
  --output rendered/
```

## Validation

Run the complete test suite:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The tests cover solver-verifier agreement, verified distractors, target
solvability, seed reproducibility, independent codebooks, immutable paired
targets, position balance, literal-copy failure, serialization, rendering
round trips, CLI behavior, and deliberate corruption detection.

## Documentation

- [`docs/research_spec.md`](docs/research_spec.md): scientific source of truth
- [`docs/format.md`](docs/format.md): canonical representation and solver contract
- [`docs/decisions.md`](docs/decisions.md): consequential decisions and validity threats

The next scientific step is a blinded human-and-model construct-validation
pilot measuring target-only accuracy, valid-source transfer gain, and structural
selectivity relative to the wrong-source control.
