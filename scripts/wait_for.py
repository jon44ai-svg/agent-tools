#!/usr/bin/env python3
"""Wait for a condition inside one process, so the agent makes one call.

Agent sleep-check / poll loops burn a model iteration (and a context
re-read) per check. This script does the checking in-process instead:
run it once with a generous exec yield and read the one-line result.

Usage:
    python3 scripts/wait_for.py file PATH [--timeout 300] [--interval 5]
    python3 scripts/wait_for.py cmd [--timeout 300] [--interval 10] -- CMD...
    python3 scripts/wait_for.py shell "CMD" [--timeout 300] [--interval 10]
    python3 scripts/wait_for.py http URL [--expect 200] [--timeout 300]

`cmd` re-runs an argv command until it exits 0. `shell` does the same
with a shell string — trusted local commands only, never interpolate
untrusted input. `http` polls a URL until it returns an expected status
(default 200); mind unauthenticated rate limits (e.g. GitHub public API
is 60 req/h/IP, so use --interval 120 or more there).

Exit codes: 0 condition met, 124 timeout, 2 usage error.
Output is one line: "met after Xs (N checks)" or the timeout equivalent.
Stdlib only.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

EXIT_MET = 0
EXIT_TIMEOUT = 124


def wait_loop(check: Callable[[], bool], timeout: float, interval: float,
              clock: Callable[[], float] = time.monotonic,
              sleep: Callable[[float], None] = time.sleep) -> tuple[bool, float, int]:
    """Poll `check` until true or `timeout` seconds pass.

    Returns (met, elapsed_seconds, checks). Checks immediately, then
    every `interval` seconds, with a final check at the deadline.
    """
    start = clock()
    checks = 0
    while True:
        checks += 1
        if check():
            return True, clock() - start, checks
        elapsed = clock() - start
        if elapsed >= timeout:
            return False, elapsed, checks
        sleep(min(interval, timeout - elapsed))


def file_check(path: str) -> Callable[[], bool]:
    target = Path(path)
    return target.exists


def cmd_check(argv: list[str]) -> Callable[[], bool]:
    def check() -> bool:
        try:
            proc = subprocess.run(argv, capture_output=True, text=True)
        except OSError:
            return False
        return proc.returncode == 0
    return check


def shell_check(command: str) -> Callable[[], bool]:
    def check() -> bool:
        proc = subprocess.run(command, shell=True, capture_output=True,
                              text=True)
        return proc.returncode == 0
    return check


def http_check(url: str, expect: set[int],
               request_timeout: float = 10.0) -> Callable[[], bool]:
    def check() -> bool:
        request = urllib.request.Request(url, method="GET")
        try:
            with urllib.request.urlopen(request,
                                        timeout=request_timeout) as resp:
                return resp.status in expect
        except urllib.error.HTTPError as err:
            return err.code in expect
        except (urllib.error.URLError, OSError, ValueError):
            return False
    return check


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Wait for a condition in one process (one agent call, "
                    "no sleep/poll loop). Exit 0 met, 124 timeout.")
    sub = parser.add_subparsers(dest="kind", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--timeout", type=float, default=300.0,
                       help="max seconds to wait (default 300)")
        p.add_argument("--interval", type=float, default=5.0,
                       help="seconds between checks (default 5)")

    p_file = sub.add_parser("file", help="wait until PATH exists")
    p_file.add_argument("path")
    common(p_file)

    p_cmd = sub.add_parser("cmd", help="re-run argv command until exit 0")
    common(p_cmd)
    p_cmd.add_argument("argv", nargs=argparse.REMAINDER,
                       help="command after --")

    p_shell = sub.add_parser("shell",
                             help="re-run shell command until exit 0 "
                                  "(trusted local commands only)")
    p_shell.add_argument("command")
    common(p_shell)

    p_http = sub.add_parser("http", help="poll URL until expected status")
    p_http.add_argument("url")
    p_http.add_argument("--expect", type=int, action="append",
                        help="expected HTTP status (repeatable, default 200)")
    common(p_http)
    return parser


def check_for(args: argparse.Namespace) -> Callable[[], bool]:
    if args.kind == "file":
        return file_check(args.path)
    if args.kind == "cmd":
        argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
        if not argv:
            raise SystemExit("wait_for.py cmd: no command after --")
        return cmd_check(argv)
    if args.kind == "shell":
        return shell_check(args.command)
    return http_check(args.url, set(args.expect or [200]))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.timeout < 0 or args.interval <= 0:
        print("wait_for: --timeout must be >= 0 and --interval > 0",
              file=sys.stderr)
        return 2
    met, elapsed, checks = wait_loop(check_for(args), args.timeout,
                                     args.interval)
    label = "met" if met else "timeout"
    print(f"{label} after {elapsed:.1f}s ({checks} checks)")
    return EXIT_MET if met else EXIT_TIMEOUT


if __name__ == "__main__":
    raise SystemExit(main())
