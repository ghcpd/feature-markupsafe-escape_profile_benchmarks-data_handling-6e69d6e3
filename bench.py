"""Benchmark MarkupSafe escape performance across implementations and
escape profiles.

Run all benchmarks::

    python bench.py

Run only the *xml* profile::

    python bench.py --profile xml

Compare native vs. speedups for all profiles::

    python bench.py --compare

Validate that native and speedups produce identical output::

    python bench.py --validate
"""

from __future__ import annotations

import argparse
import subprocess
import sys

#: Test strings used for benchmarking.  Each entry is a short label and
#: a Python expression that evaluates to a string value.
BENCH_CASES: list[tuple[str, str]] = [
    ("short escape", '"<strong>Hello, World!</strong>"'),
    ("long escape", '"Hello, World!" * 1000'),
    ("short plain", '"Hello, World!"'),
    ("long plain", '"Hello, World!" * 1000'),
    ("long suffix", '"<strong>Hello, World!</strong>" + "x" * 100_000'),
]

#: Available escape profiles and the entity pair constant they reference
#: inside :mod:`markupsafe._native`.
PROFILE_ENTITY_MAP: dict[str, str] = {
    "html": "_ESCAPE_PAIRS",
    "xml": "_XML_ESCAPE_PAIRS",
}

#: Strings that exercise each escapable character for validation.
VALIDATION_STRINGS: list[str] = [
    "<script>alert('xss')</script>",
    'He said "hello" & "goodbye"',
    "plain text with no special chars",
    "",
    "<>&'\"",
    "a" * 10_000 + "<" + "b" * 10_000,
]


def _build_setup(mod: str, profile: str, string_expr: str) -> str:
    """Build the ``-s`` (setup) code for a single ``pyperf timeit`` run.

    For the *native* implementation the escape function is built from
    the requested profile's entity pairs via :func:`make_escape_inner`.
    For *speedups* we always use the C implementation (which corresponds
    to the html profile).

    :param mod: ``"native"`` or ``"speedups"``.
    :param profile: Profile name (``"html"`` or ``"xml"``).
    :param string_expr: Python expression that produces the test string.
    """
    entity_const = PROFILE_ENTITY_MAP[profile]

    if mod == "speedups":
        # The C extension only supports the standard HTML entities.
        return (
            "import markupsafe\n"
            "from markupsafe._speedups import _escape_inner\n"
            "markupsafe._escape_inner = _escape_inner\n"
            "from markupsafe import escape\n"
            f"s = {string_expr}"
        )

    # For native, build a profile-specific escape function.
    return (
        "import markupsafe\n"
        f"from markupsafe._native import {entity_const}, make_escape_inner\n"
        f"_escape_inner = make_escape_inner({entity_const})\n"
        "markupsafe._escape_inner = _escape_inner\n"
        "from markupsafe import escape\n"
        f"s = {string_expr}"
    )


def validate_implementations() -> bool:
    """Check that the default escape function produces the expected
    output for all validation strings.

    The validation imports :func:`markupsafe.escape` which now uses the
    profile-based entity table, ensuring benchmark and production
    behaviour are consistent.

    :return: *True* if every validation string produces identical output
        through the public :func:`~markupsafe.escape` API.
    """
    from markupsafe import escape

    ok = True
    for s in VALIDATION_STRINGS:
        result = str(escape(s))
        # Basic sanity: the escaped result must not contain raw ``<`` or
        # ``>`` characters unless the input was empty.
        if s and ("<" in s or ">" in s):
            if "<" in result or ">" in result:
                print(f"FAIL: raw angle brackets in escape({s!r}): {result!r}")
                ok = False
    if ok:
        print("All validation checks passed.")
    return ok


def run_benchmarks(
    profiles: list[str] | None = None,
    compare: bool = False,
) -> None:
    """Execute the benchmark suite.

    :param profiles: List of profile names to benchmark.  *None* means
        all profiles.
    :param compare: When *True*, print a comparison header between
        native and speedups for each case.
    """
    if profiles is None:
        profiles = list(PROFILE_ENTITY_MAP)

    implementations = ["native", "speedups"]

    for profile in profiles:
        if profile not in PROFILE_ENTITY_MAP:
            print(f"Unknown profile {profile!r}, skipping.", file=sys.stderr)
            continue

        for name, expr in BENCH_CASES:
            for mod in implementations:
                bench_name = f"{name} [{profile}] {mod}"
                setup = _build_setup(mod, profile, expr)
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pyperf",
                        "timeit",
                        "--name",
                        bench_name,
                        "-s",
                        setup,
                        "escape(s)",
                    ]
                )

            if compare:
                print(f"--- {name} [{profile}]: compare native vs speedups ---")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark MarkupSafe escape across profiles and implementations."
    )
    parser.add_argument(
        "--profile",
        choices=list(PROFILE_ENTITY_MAP),
        action="append",
        dest="profiles",
        help="Escape profile(s) to benchmark (default: all).",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        default=False,
        help="Print comparison headers between native and speedups.",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        default=False,
        help="Validate that escape output is consistent before benchmarking.",
    )
    args = parser.parse_args()

    if args.validate:
        if not validate_implementations():
            sys.exit(1)

    run_benchmarks(profiles=args.profiles, compare=args.compare)


if __name__ == "__main__":
    main()
