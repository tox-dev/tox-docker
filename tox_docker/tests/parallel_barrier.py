"""
Wait until another tox env reaches this point too

Used by the parallel-a and parallel-b envs in tox.ini, to make sure that
their containers really do run at the same time under `tox -p`. Each env
writes a marker file, then waits for the other env's marker. tox-docker
starts containers before an env's commands and removes them after, so if
the commands overlap, the containers do too.

Usage: parallel_barrier.py <this env> <other env> <work dir>
"""

from pathlib import Path
import os
import sys
import time

TIMEOUT = 20

this_env, other_env, workdir = sys.argv[1:4]

# tox -p runs envs as threads of one tox process, so both commands share a
# parent pid; including it in the file names means a marker left over from
# an earlier run can't satisfy the barrier
run_id = os.getppid()
Path(workdir, f"barrier-{run_id}-{this_env}").touch()

other_marker = Path(workdir, f"barrier-{run_id}-{other_env}")
deadline = time.monotonic() + TIMEOUT
while not other_marker.exists():
    if time.monotonic() > deadline:
        sys.exit(
            f"{other_env} didn't start within {TIMEOUT}s of {this_env}; "
            "the envs must run in parallel (tox -p 2)"
        )
    time.sleep(0.2)
