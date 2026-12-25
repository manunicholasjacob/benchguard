# benchguard

Decide whether a performance measurement was valid, and say why when it was not.

A benchmark number is a claim about code. It is only that if the machine held still while the
number was taken. When it did not, the result is a claim about the machine, and nothing in the
usual toolchain tells you which one you have: the run completes, the variance looks ordinary,
and the number gets believed.

benchguard samples the machine **around** a measurement, not before it, and fails when something
moved that invalidates the result.

```python
from benchguard import guard

with guard(threads=4) as g:
    result = run_benchmark()

if not g.verdict.ok():
    raise SystemExit(g.verdict.summary())
```

```bash
benchguard run --threads 4 -- ./my-benchmark      # exit 90 if the number is untrustworthy
benchguard sample                                 # what can this machine even report?
```

```yaml
- uses: manunicholasjacob/benchguard@v0
  with:
    run: pytest tests/benchmarks -q
    threads: 4
    strict: true
```

No runtime dependencies. Python 3.9 and up.

```bash
pip install benchguard
```

The Action's inputs, outputs and runner support are in
[docs/github-action.md](https://github.com/manunicholasjacob/benchguard/blob/main/docs/github-action.md), with a copyable workflow in
[examples/workflows/benchmark.yml](https://github.com/manunicholasjacob/benchguard/blob/main/examples/workflows/benchmark.yml). Changes are listed in
[CHANGELOG.md](https://github.com/manunicholasjacob/benchguard/blob/main/CHANGELOG.md).

## What it checks, and why each one is here

Each check looks at a machine condition that can change a timing without showing up in the scatter
of repeated runs.

| Check | Fails when | Why that number |
|---|---|---|
| **CPU quota throttling** | `cpu.stat` `throttled_usec` rose during the measurement | The kernel stopped the benchmark because it had used up its CPU quota. This check is strict: any throttling fails. A run with only brief throttling can lose no measurable speed and will still fail (see Known gaps). |
| **Quota against threads** | the thread count exceeds the quota in cores | This is the configuration that produces the throttling above, so it turns "it was throttled" into "it was throttled because you asked for more threads than cores". |
| **Thermal throttling** | core or package throttle counters rose, or the Pi firmware reports a new throttling or under-voltage condition | Self-evident once seen, and invisible otherwise. One question with two sources, because no machine has both: x86 exposes the sysfs counters and has no `vcgencmd`, and a Pi 5 has `vcgencmd` and no `thermal_throttle` directory at all. |
| **Major page faults** | the process tree took any during the measurement | Part of the run waited on storage. This check is strict: any major fault fails. A run that only loads its data once and then computes from memory will also fail unless the load happens before the measured region (see Known gaps). |
| **Competing load** | more than 10% of machine busy time belonged to processes outside this one and its children | A phone left idle and charging ran background application compilation during a measurement, cost 32% of a memory-bandwidth ceiling, and **every scatter-based health check on that run passed**. That case is why this check exists, but benchguard was not running at the time, so whether the 10% threshold would have caught it is unknown. |
| **Scaling governor** | cores disagree, or it is not pinned | A 37.5% clock cut cost 29 to 39%, so an unpinned clock makes the result a property of the scheduler. |

## Three outcomes, and the third is the point

```
pass      nothing moved that should not have
fail      something moved that invalidates the number
unknown   the check could not be made here
```

**`unknown` is not `pass`.** A CI runner without cgroup v2 has not proved its measurement was
unthrottled; it has failed to look. Most tooling reports that as success, which is how a
contaminated result acquires a clean bill of health. Whether it should stop your build is
policy, so it is yours to set with `--strict`.

Every finding carries the counter it was computed from. A failing job tells you which thing
moved and by how much, not that the environment was unstable.

## Sampling around, not before

The state that matters is the state *during* the measurement. A machine checked beforehand and
found quiet can start compiling something the moment the benchmark begins, which is exactly the
case the competing-load check exists for. That is why the API is a context manager and why the
CLI wraps your command rather than running before it.

## Provenance

`--json` writes the conditions the number was taken under: every reading, every verdict, the
platform, and the checks that could not be made. Keep it next to the number. A benchmark result
without the machine state it was taken on is not reproducible, it is just a number that was true
once.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | the command succeeded and the measurement is valid |
| 90 | the command succeeded but its measurement is invalid |
| 91 | `--strict`, and a check could not be made |
| anything else | the command's own exit code, which always wins |

A broken benchmark and an untrustworthy one are different problems. Conflating them is how a
flaky runner gets mistaken for a regression.

## Status

Early. The library, the CLI, the pytest plugin and the Action all work and are covered by 72
tests that run on any platform, because every probe reads from a relocatable filesystem root and
the fixtures are real captures. The checks themselves are Linux, which is where CI runs.

CI does not only run those tests. It also uses the Action on this repository twice: once on a
quiet runner, where the verdict must come back valid, and once under
`systemd-run --scope -p CPUQuota=5%`, where it must exit 90. A gate that has never been shown to
fire is not a gate. That second job reports 95% of wall clock throttled under a 0.05 core quota
set in a descendant cgroup, which is the part no fixture can establish.

It earned its place immediately. The first run found that the competing-load probe read
`utime` and `stime`, which are the current process only, while `benchguard run` does all of its
work in a child: every real command-line run was being rejected as contaminated by "other
processes" that were its own benchmark. The unit suite could not have caught it, because the
fake machines wrote the numbers the probe expected to read.

Known gaps: the quota and major-fault checks use a zero threshold, so they can reject a good run. In
one test, brief throttling cost no measurable speed. In another, the major faults were consistent
with loading the model once. Read a failure from either check as a reason to look at the run. It
does not prove that the number is wrong. macOS has no equivalent of most of these and is not
attempted; the competing-load threshold is a default, not a law. Raspberry Pi throttling used to
be listed here as unavailable and now is not, because `vcgencmd get_throttled` is read, its
sticky bits are compared across the measurement so only a condition that arose during the run
counts against it, and a board still being capped as the run ends fails whether or not a bit
changed. That probe is the only one that runs a subprocess, so it refuses to consult the local
firmware when the filesystem root has been relocated: otherwise every fake machine in the test
suite would be answered by the real board in the room.

## Licence

MIT-0. Use it without attribution.
