# Worked source–target example

This example is taken directly from audited episode
`nrtmw-0e4018bfa3b1799d` in `examples/prototype_100.jsonl`.

## Gold structural mapping

The source is described as an **isovan network** and the target as a **xenoric
assay**. Their words and entity names differ, but the following roles
correspond:

| Structural role | Source | Target |
| --- | --- | --- |
| Intervention | narel dose | velin pulse |
| Action | send | release |
| Route type | helical tract | lattice conduit |
| Goal type | collector body | nexal chamber |
| Goal entity | Selqua98 | Jortor79 |
| Route 1 origin | Pyrfyn54 | Mornex53 |
| Route 1 intermediate | Ioneri91 | Galgal69 |
| Route 1 path | Torwyn91 | Selgal61 |
| Route 2 origin | Galpyr36 | Daxtor23 |
| Route 2 intermediate | Zantor79 | Nexara13 |
| Route 2 path | Galeri65 | Yorvex61 |
| Route 3 path | Rynfyn24 | Lumdax50 |
| Route 4 path | Daxvex18 | Fynfyn34 |
| Route 5 path | Moryor99 | Galion61 |

The shared higher-order structure is:

```text
Several intervention amounts
    travel along separate constrained routes,
    arrive at a common destination within a synchronization window,
    and combine to reach the destination threshold.
```

The gold mapping is stored for scoring and control construction. It is not shown
to the model in the three current experimental conditions.

## Solved source

The source destination requires at least 9 counts. Selected effects may arrive
within two time steps of one another.

Relevant routes:

| Route | Safety limit | Delay |
| --- | ---: | ---: |
| Torwyn91 | 5 | 1 |
| Galeri65 | 4 | 1 |

The exact solver returns:

```text
t=0: send 5 counts through Torwyn91 -> arrival t=1
t=0: send 4 counts through Galeri65 -> arrival t=1
```

Both actions are safe, both arrive together, and their combined effect is
`5 + 4 = 9`.

The source demonstrates the convergence strategy:

1. avoid one unsafe large intervention;
2. split the required total across separate safe routes;
3. synchronize the arrivals;
4. combine the effects at the destination.

## Target problem

The target chamber `Jortor79` must receive at least 7 quanta. Because its
synchronization tolerance is zero, all selected effects must arrive at exactly
the same time.

Relevant available routes:

| Route | Capacity | Safety limit | Delay |
| --- | ---: | ---: | ---: |
| Selgal61 | 7 | 5 | 5 |
| Yorvex61 | 4 | 3 | 1 |
| Lumdax50 | 4 | 2 | 2 |

The question is:

> Which schedule safely reaches the required total while satisfying every route
> and synchronization constraint?

A direct 7-quanta action through Selgal61 would reach the numerical threshold,
but it would violate that route's safety limit of 5.

## Correct adapted target solution

The target requires the same convergence principle but different magnitudes and
start times:

```text
t=0: release 4 quanta through Selgal61 -> arrival t=5
t=4: release 3 quanta through Yorvex61 -> arrival t=5
```

Verification:

```text
combined effect = 4 + 3 = 7
arrival difference = 5 - 5 = 0
```

Each magnitude is within its route's capacity and safety limit, and the effects
arrive simultaneously.

## Why literal copying fails

After applying the gold route mapping but preserving the source magnitudes and
start times, literal copying produces:

```text
t=0: release 5 quanta through Selgal61 -> arrival t=5
t=0: release 4 quanta through Yorvex61 -> arrival t=1
```

This plan fails for two target-specific reasons:

- 4 exceeds Yorvex61's safety limit of 3;
- arrivals at times 5 and 1 violate the zero-width synchronization window.

Thus the source can suggest the appropriate relational strategy, but a valid
target solution still requires adaptation to target-specific parameters.

## Scientific interpretation

The target states every fact needed for independent solution. The source does
not supply missing information; it demonstrates a potentially useful strategy.
This supports a causal test of facilitation:

```text
accuracy(valid source) - accuracy(target only)
```

Structural selectivity is tested by comparing that gain against the
surface-matched wrong-source condition.

This initial example may be easy for capable models because the target states
the aggregation and synchronization rules explicitly. The prototype therefore
requires empirical target-only calibration before it can support a strong claim
about spontaneous analogical discovery.
