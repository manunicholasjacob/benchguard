# The benchguard GitHub Action

The Action runs a benchmark command under `benchguard run` and turns the verdict into the
job's result. Use it when a workflow publishes, compares or gates on a performance number and
you want the job to fail when the runner's state made that number meaningless.

```yaml
- uses: manunicholasjacob/benchguard@v0
  with:
    run: pytest tests/benchmarks -q
    threads: 4
```

A complete workflow that also keeps the provenance record as an artifact is in
[`examples/workflows/benchmark.yml`](../examples/workflows/benchmark.yml).

## Inputs

| Input | Default | Meaning |
|---|---|---|
| `run` | required | The command to run and judge. It runs under `bash -c`, so pipes and `&&` work. |
| `threads` | empty | Threads the benchmark uses. Given, the CPU quota is checked against it. |
| `strict` | `false` | Also fail when a check could not be made (exit 91), not only when one fails. |
| `warn-only` | `false` | Annotate the job but never fail it on the verdict. Useful on a new runner. |
| `competing-fraction` | `0.10` | Share of machine busy time allowed to belong to other processes. |
| `record` | `benchguard.json` | Where to write the provenance record. Empty to skip. |

## Outputs

| Output | Meaning |
|---|---|
| `valid` | `true` when the measurement is usable, `false` when benchguard rejected it. |
| `summary` | The one-line verdict, for example `valid: 4 checks passed (2 checks could not run)`. |
| `record` | The path of the provenance record, when one was written. |

## Exit codes

The step's exit code follows the CLI. 0 means the command succeeded and the measurement is
valid. 90 means the command succeeded but the measurement is invalid. 91 means `strict` was
set and a check could not be made. Anything else is the benchmark's own exit code, which
always wins: a broken benchmark and an untrustworthy one are different problems.

Failing checks also appear as error annotations on the job, and every run appends a table of
checks to the job summary page.

## Which runners

The checks read Linux interfaces (cgroup v2, `/proc`, sysfs, and `vcgencmd` on a Raspberry
Pi). On GitHub-hosted Ubuntu runners the CPU quota and competing-load checks run; thermal
counters are usually not exposed inside the runner VM, so those findings are `unknown`. That
is why `strict` is off by default. On a self-hosted runner, run `benchguard sample` once to
see which checks it supports before turning `strict` on. The Action is tested on Ubuntu
runners only; on macOS and Windows most checks would report `unknown`.

A benchmark that finishes in well under a second can be rejected for competing load, because
a measurement that short cannot establish whose CPU time it was. Benchmark for a few seconds
or longer.

## Security

Every input reaches the shell through an environment variable and is never interpolated into
the script body, because an interpolated input is the documented script-injection vector on
`pull_request` triggers. benchguard itself is installed into a private virtual environment
under `RUNNER_TEMP` and called by absolute path, so it does not change which `python` your
benchmark runs with. It has no dependencies and makes no network calls.

## Pinning

`@v0` follows the latest 0.x release. To pin exactly, use a release tag such as `@v0.2.0`, or
a full commit SHA, which is what GitHub's hardening guide recommends for third-party Actions.

## Appearing in "Used by"

GitHub's dependency graph records Actions referenced from workflow files in public
repositories. A repository that uses `manunicholasjacob/benchguard@v0` in a workflow is
counted as a dependent of this repository. Once the package is on PyPI, a public repository
that lists `benchguard` in a supported manifest, such as a requirements file, is counted the
same way.
