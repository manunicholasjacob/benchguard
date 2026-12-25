# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Until 1.0, a minor version may
change behaviour; every such change is listed here.

## [0.2.1] - 2026-12-25

### Changed
- CPU quota throttling fails a run only when more than 25% of its scheduling periods were
  throttled, and major page faults only above 10% of peak resident memory in pages. Before,
  any non-zero count failed, which rejected good runs. A smaller non-zero count is now
  reported as `unknown`: it passes by default and `--strict` still rejects it. `evaluate()`
  takes both limits as arguments. If the denominator cannot be read, any non-zero count
  still fails.
- The throttling message gives the share of scheduling periods. The old "% of its wall clock"
  could pass 100% for a threaded run, because the kernel sums throttled time over CPUs.

### Fixed
- The README and docstrings described what three checks show incorrectly: the major-fault
  example was a good run, throttling does not always cost speed, and the competing-load check
  was not running in the phone case it cites.

## [0.2.0] - 2026-12-24

The first release on PyPI. The `v0.1.0` tag predates the fixes below and was never
published as a package, so the package starts at 0.2.0.

### Added
- Raspberry Pi thermal throttling. `vcgencmd get_throttled` is read before and after the
  measurement; only a throttling or under-voltage condition that arose during the run, or
  one still active as it ends, counts against it, and the finding names the condition
  instead of printing the bit mask. The probe refuses to consult the local firmware when the
  filesystem root has been relocated, so test fixtures are never answered by the real board.
- `docs/github-action.md`: inputs, outputs, exit codes, pinning, and how the Action shows up
  in a repository's dependency graph.
- `examples/workflows/benchmark.yml`: a copyable workflow that guards a benchmark job.
- A test that fails if any `run:` body in `action.yml` interpolates an input directly.
- Package metadata: project URLs, Python 3.10 to 3.12 classifiers, and the licence as the
  SPDX expression `MIT-0` with `license-files` (PEP 639).

### Changed
- The Action installs benchguard into its own virtual environment under `RUNNER_TEMP` and
  calls it by absolute path. A plain `pip install` into the system Python is refused on
  Ubuntu 24.04 and later (PEP 668), and putting a venv on `PATH` would change which
  `python` the guarded benchmark runs with.
- The Action's `summary` output now carries the actual verdict, the same `INVALID: ...`,
  `NOT PROVEN: ...` or `valid: ...` line the CLI prints, whenever a provenance record is
  written, instead of a fixed sentence.
- The release workflow runs `twine check --strict` on the built distributions before
  publishing.

### Fixed
- The cgroup probes read the process's own cgroup from `/proc/self/cgroup` instead of the
  root cgroup, whose counters stay at zero while a job in a descendant scope is throttled.
  `cpu.max` is read up the whole chain and the tightest limit wins.
- The competing-load probe credits reaped children (`cutime`, `cstime`, `cmajflt`), so a
  command run under `benchguard run` is no longer counted as another process competing
  with itself.
- The Action passes every input through the environment rather than interpolating it into
  the script body, which broke on the first command containing a double quote and is the
  documented script-injection vector on `pull_request` triggers.

## [0.1.0] - 2026-11-03

Initial version, tagged on GitHub only: library, CLI, pytest plugin and composite Action.
