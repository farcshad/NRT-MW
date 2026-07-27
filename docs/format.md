# Canonical format

## Version

Canonical episodes use JSONL format `nrt-mw-episode-v1`. One line is one
self-contained episode. Generation additionally writes
`<dataset>.meta.json`, which stores generator version and rejection counts.

## Core types

`World` contains typed entities, paths, state variables, an arrival rule,
constraints, a goal, invented terminology, irrelevant facts, and a deterministic
renderer variant.

`Plan` contains zero or more actions. An action has:

```json
{"path_id": "...", "magnitude": 4, "start_time": 2}
```

Arrival time is exactly:

```text
start_time + path.transit_delay
```

The verifier checks:

1. action and scheduling syntax;
2. route existence and availability;
3. route capacity;
4. intermediate safety;
5. arrival synchronization;
6. combined destination threshold.

The primary failure category follows that order. A role-mapped source plan with
`provenance = "literal_source_copy"` receives the top-level category
`literal_copy_failure`; its concrete underlying violations remain listed.

## Solver contract

`solve(world, max_plans=256)` performs deterministic finite enumeration over:

- every nonempty subset of available paths up to `max_actions`;
- positive integer magnitudes through each selected path, bounded by both
  capacity and intermediate safety;
- integer start times from zero through `max_start_time`.

It returns the first canonical lexicographically traversed valid plans, stopping
at `max_plans`. Thus it is an exhaustive search procedure within the documented
world bounds but returns a canonical bounded subset when more valid schedules
exist. This prevents harmless oversupply or global-time-shift variants from
dominating stored output.

## Options

Each option stores its canonical plan, intended transformation category, and
verifier-derived actual category. The prototype uses six options:

- one valid schedule;
- one unsafe single-route action;
- one insufficient combined action;
- one mistimed split;
- one unavailable-route action;
- one role-mapped literal copy of the source schedule.

Indices are zero-based in canonical JSON.

Duplicate-item auditing hashes target mechanics, role-normalized option plans,
and constraints while excluding arbitrary entity names and terminology. Thus
lexical rerenderings of an identical symbolic target count as duplicates.

## Rendered conditions

Rendered condition JSONL separates `source_context` from the `target` object.
The entire `target` object must compare equal across all paired conditions. Plan
text is deterministic and parseable back into the original path, magnitude, and
start-time triples.
