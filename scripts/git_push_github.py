# -*- coding: utf-8 -*-
"""Initialize repo, commit, and push to GitHub via gh."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_NAME = "yalong-informer-lstm"
COMMIT_MSG = """Add Yalong River hydropower short-term forecast comparison (Informer vs LSTM).

Includes training code, Nature-style figures, Chinese manuscript with Pandoc export,
presentation builder, and reproducible metrics on synthetic basin data.
"""


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(ROOT), text=True, capture_output=True, check=check)


def main():
    if not (ROOT / ".git").exists():
        run(["git", "init"])
    run(["git", "add", "-A"])
    st = run(["git", "status", "--short"], check=False)
    print(st.stdout or st.stderr)
    if not st.stdout.strip():
        print("Nothing to commit.")
    else:
        run(["git", "commit", "-m", COMMIT_MSG])

    # Create remote repo and push (skip if origin exists)
    remote = run(["git", "remote", "get-url", "origin"], check=False)
    if remote.returncode != 0:
        proc = run(
            [
                "gh",
                "repo",
                "create",
                REPO_NAME,
                "--public",
                "--source=.",
                "--remote=origin",
                "--push",
                "--description",
                "Informer vs LSTM short-term hydropower forecasting (Yalong River synthetic data preplay)",
            ],
            check=False,
        )
        print(proc.stdout or "")
        if proc.returncode != 0:
            print(proc.stderr or "", file=sys.stderr)
            sys.exit(proc.returncode)
    else:
        proc = run(["git", "push", "-u", "origin", "HEAD"], check=False)
        if proc.returncode != 0:
            print(proc.stderr or "", file=sys.stderr)
            sys.exit(proc.returncode)

    url = run(["gh", "repo", "view", "--json", "url", "-q", ".url"], check=False)
    print("Repository:", (url.stdout or "").strip())


if __name__ == "__main__":
    main()
