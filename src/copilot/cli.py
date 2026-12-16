"""Inspect synthetic evidence and review durable local rerun proposals."""

import argparse
import fcntl
import getpass
import json
import os
import pwd
import signal
import sqlite3
from pathlib import Path
from uuid import uuid4

from .db import open_db
from .model import MODELS
from .operations.fixtures import load_scenario, scenario_ids
from .operations.investigation import investigate
from .operations.retries import DEFAULT_READ_ATTEMPTS, FaultPolicy
from .workflow import decide, report, start, work


def main() -> None:
    parser = argparse.ArgumentParser(prog="copilot")
    parser.add_argument(
        "--db",
        type=Path,
        default=os.environ.get("APP_DB_PATH")
        or Path.home() / ".local/share/resilient-ops-copilot/app.db",
        help="local incident database (default: APP_DB_PATH or per-user storage)",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("web", help="serve the local approval desk")
    serve.add_argument("--port", type=int, default=8000)
    commands.add_parser("migrate", help="apply pending SQLite migrations")
    commands.add_parser("seed", help="validate the versioned fixture catalog")
    evaluate = commands.add_parser(
        "evaluate", help="run or review the measured five-batch matrix"
    )
    evaluate.add_argument("--output", type=Path, required=True)
    evaluate.add_argument("--review", action="store_true")
    user = commands.add_parser("create-user", help="create a web login")
    user.add_argument("username")
    user.add_argument("--role", choices=["operator", "auditor"], default="operator")
    commands.add_parser("catalog", help="list available synthetic incidents")
    inspect = commands.add_parser("inspect", help="inspect a fresh synthetic incident")
    inspect.add_argument("scenario_id", choices=scenario_ids())
    run = commands.add_parser(
        "run", help="investigate and save a rerun proposal for review"
    )
    run.add_argument("scenario_id", choices=scenario_ids())
    run.add_argument(
        "--model",
        choices=MODELS,
        default=os.environ.get("PRIMARY_MODEL"),
        help="use live local Ollama diagnosis (default: deterministic unless PRIMARY_MODEL is set)",
    )
    run.add_argument("--prompt-version", choices=["v1", "v2"], default="v1")
    run.add_argument(
        "--read-attempts",
        type=int,
        choices=range(1, DEFAULT_READ_ATTEMPTS + 1),
        default=DEFAULT_READ_ATTEMPTS,
    )
    run.add_argument(
        "--fault-rate",
        type=float,
        default=0.0,
        help="transient fault probability per investigation read attempt (0 to 1)",
    )
    run.add_argument(
        "--seed", type=int, default=0, help="seed for replaying the tool fault schedule"
    )
    run.add_argument(
        "--no-healing",
        action="store_true",
        help="disable model recovery and default to a single attempt per read",
    )
    run.add_argument(
        "--retry-reads",
        action=argparse.BooleanOptionalAction,
        help="override retries for transient investigation reads independently of model recovery",
    )
    decision = commands.add_parser(
        "decide", help="approve or reject a reviewed proposal"
    )
    worker = commands.add_parser(
        "worker", help="resume unfinished graph threads until idle"
    )
    worker.add_argument(
        "--serve", action="store_true", help="continuously drain the queue"
    )
    worker.add_argument("run_id", nargs="?", help="resume only this run")
    decision.add_argument(
        "--defer", action="store_true", help="save the decision for a separate worker"
    )
    decision.add_argument("run_id")
    decision.add_argument("choice", choices=["approve", "reject"])
    decision.add_argument(
        "--proposal", required=True, help="full proposal_id from the run report"
    )
    show = commands.add_parser("show", help="read the stored incident report")
    show.add_argument("run_id")
    show.add_argument(
        "--snapshot", action="store_true", help="export only the grader input"
    )
    commands.add_parser(
        "monitor",
        help="inspect the queue, worker, approvals and Phoenix trace coverage",
    )
    args = parser.parse_args()
    # The trace spool and child workers must follow an explicit --db override.
    os.environ["APP_DB_PATH"] = str(args.db)
    from .tracing import configure_logs

    configure_logs()

    if args.command == "catalog":
        for scenario_id in scenario_ids():
            entry = load_scenario(scenario_id)
            print(f"{scenario_id}  {entry.runbook_id}  {entry.job.job_id}")
        return

    if args.command == "inspect":
        scenario = load_scenario(args.scenario_id)
        run_id = str(uuid4())
        for event, data in investigate(scenario).events(scenario):
            print(json.dumps({"run_id": run_id, "event": event, "data": data}))
        return

    try:
        if args.command == "evaluate":
            from evaluation.matrix import run as run_matrix

            run_matrix(args.output.resolve(), args.review)
            return
        if args.command == "web":
            import uvicorn

            from .web.app import create_app

            uvicorn.run(
                create_app(args.db),
                host=os.getenv("WEB_HOST", "127.0.0.1"),
                port=args.port,
                access_log=False,
                proxy_headers=False,
            )
            return
        with open_db(args.db) as db:
            if args.command == "monitor":
                from .monitor import snapshot

                print(json.dumps(snapshot(db, args.db), indent=2))
                return
            if args.command == "migrate":
                print(
                    "Application schema",
                    db.execute("PRAGMA user_version").fetchone()[0],
                )
                return
            if args.command == "seed":
                # Runtime inputs are versioned package resources. Validate all
                # references and materialize them only when a run is enqueued.
                for case in scenario_ids():
                    investigate(load_scenario(case))
                print(f"{len(scenario_ids())} scenarios ready")
                return
            if args.command == "worker" and args.serve:
                with args.db.with_suffix(".worker.lock").open("a") as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    from .web.worker import Worker

                    worker_service = Worker(args.db)
                    signal.signal(
                        signal.SIGTERM, lambda *_: worker_service.stopping.set()
                    )
                    signal.signal(
                        signal.SIGINT, lambda *_: worker_service.stopping.set()
                    )
                    worker_service.initialize()
                    while not worker_service.stopping.is_set():
                        worker_service.drain()
                        worker_service.stopping.wait(1)
                    return
            if args.command == "create-user":
                from .web.auth import create_user

                password = getpass.getpass("Password: ")
                if password != getpass.getpass("Confirm password: "):
                    raise ValueError("Passwords differ.")
                create_user(db, args.username, password, args.role)
                print(f"Created {args.role} {args.username}.")
                return
            if args.command == "worker":
                ids = work(db, args.run_id)
                print(
                    json.dumps(
                        report(db, args.run_id)
                        if args.run_id
                        else {"checked_runs": ids},
                        indent=2,
                    )
                )
                return
            if args.command == "run":
                run_id = start(
                    db,
                    load_scenario(args.scenario_id),
                    ollama_model=args.model,
                    prompt_version=args.prompt_version,
                    policy=FaultPolicy(
                        seed=args.seed,
                        fault_rate=args.fault_rate,
                        healing=not args.no_healing,
                        retry_reads=args.retry_reads,
                        read_attempts=args.read_attempts,
                    ),
                )
            else:
                run_id = args.run_id
            if args.command == "decide":
                operator = pwd.getpwuid(os.getuid()).pw_name
                decide(
                    db, run_id, args.proposal, args.choice, operator, defer=args.defer
                )
            result = report(db, run_id)
            if args.command == "show" and args.snapshot:
                print(json.dumps(result["snapshot"], indent=2))
            else:
                print(json.dumps(result, indent=2))
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.exit(1, f"copilot: {exc}\n")


if __name__ == "__main__":
    main()
