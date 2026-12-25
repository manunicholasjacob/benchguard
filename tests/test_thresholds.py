"""Limits for the two counters that can be non-zero in a good run.

Zero passes, a small share is UNKNOWN (accepted by default, rejected by strict), a large share
fails, and a count that cannot be put in proportion fails as well.
"""
import sys

import pytest

from benchguard.probes import MajorFaults, Reading, sample_all
from benchguard.verdict import FAIL, PASS, UNKNOWN, evaluate, guard

from test_benchguard import make_machine, outcome


def judge(tmp_path, throttle=None, faults=None, **kw):
    """Two clean samples, with one counter replaced by the delta under test."""
    roots = [str(tmp_path / n) for n in ("b", "a")]
    make_machine(roots[0], thermal=0, cpu_busy=1000.0, own_busy=1000.0)
    make_machine(roots[1], thermal=0, cpu_busy=2000.0, own_busy=2000.0)
    before, after = sample_all(roots[0]), sample_all(roots[1])
    if throttle:
        n, periods = throttle
        name = "cgroup_cpu_throttle"
        before[name] = Reading(name, 0.0, "us", extra={"nr_throttled": 7, "nr_periods": 50})
        after[name] = Reading(name, 1000.0 * n, "us",
                              extra={"nr_throttled": 7 + n, "nr_periods": 50 + periods})
    if faults:
        n, pages = faults
        before["major_faults"] = Reading("major_faults", 3.0, "faults")
        after["major_faults"] = Reading("major_faults", 3.0 + n, "faults",
                                        extra={"peak_rss_pages": pages} if pages else {})
    return evaluate(before, after, duration_s=1.0, threads=1, **kw)


@pytest.mark.parametrize("n,periods,want", [
    (0, 100, PASS), (1, 100, UNKNOWN), (25, 100, UNKNOWN), (26, 100, FAIL), (99, 100, FAIL),
    (5, 0, FAIL),
])
def test_throttling_is_judged_on_the_share_of_periods(tmp_path, n, periods, want):
    v = judge(tmp_path, throttle=(n, periods))
    assert outcome(v, "cgroup_cpu_throttle") == want
    assert v.ok() == (want != FAIL)
    assert v.ok(strict=True) == (want == PASS)


@pytest.mark.parametrize("n,pages,want", [
    (0, 1000, PASS), (1, 1000, UNKNOWN), (100, 1000, UNKNOWN), (101, 1000, FAIL),
    (1, None, FAIL),
])
def test_major_faults_are_judged_against_peak_memory(tmp_path, n, pages, want):
    v = judge(tmp_path, faults=(n, pages))
    assert outcome(v, "major_faults") == want
    assert v.ok() == (want != FAIL)
    assert v.ok(strict=True) == (want == PASS)


def test_both_limits_can_be_set_to_zero(tmp_path):
    v = judge(tmp_path, throttle=(1, 100), faults=(1, 1000), throttled_fraction=0.0,
              fault_fraction=0.0)
    assert outcome(v, "cgroup_cpu_throttle") == outcome(v, "major_faults") == FAIL


def test_a_relocated_root_never_reads_the_real_peak_memory(tmp_path):
    root = str(tmp_path / "m")
    make_machine(root, thermal=0, majflt=5)
    assert "peak_rss_pages" not in MajorFaults(root).sample().extra


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="reads the live kernel")
def test_peak_memory_on_the_live_kernel_is_in_pages():
    block = bytearray(64 * 1024 * 1024)
    with guard() as g:
        block[::4096] = b"x" * len(block[::4096])
    pages = g.after["major_faults"].extra["peak_rss_pages"]
    assert 64 * 1024 * 1024 / 65536 <= pages <= 64 * 1024 * 1024 * 1024 / 4096
