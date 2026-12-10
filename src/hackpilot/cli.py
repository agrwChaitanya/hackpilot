import argparse
import sys
import json
from pathlib import Path
from hackpilot.models import Brief, Spec, Task
from hackpilot import state, planner, prompts, providers, apply, verify


def cmd_init(args: argparse.Namespace) -> None:
    brief = Brief(
        theme=args.theme,
        rules=args.rules.split(",") if args.rules else [],
        criteria=[c.strip() for c in args.criteria.split(",") if c.strip()],
        hours=args.hours,
    )
    state.save("brief", brief)
    print(f"Initialized brief: {brief.theme} ({brief.hours} hours)")


def cmd_spec(args: argparse.Namespace) -> None:
    brief = state.load("brief", Brief)
    if not brief:
        print("Error: No brief found. Run 'hackpilot init' first.")
        sys.exit(1)
    print("Generating specification contract using LLM...")
    spec = planner.make_spec(brief)
    state.save("spec", spec)
    print(f"Generated project contract with {len(spec.features)} features.")
    print(f"Summary: {spec.summary}")


def cmd_tasks(args: argparse.Namespace) -> None:
    spec = state.load("spec", Spec)
    if not spec:
        print("Error: No spec found. Run 'hackpilot spec' first.")
        sys.exit(1)
    print("Generating dependency-aware tasks using LLM...")
    tasks = planner.make_tasks(spec)
    state.save_tasks(tasks)
    print(f"Generated {len(tasks)} implementation tasks.")
    for t in tasks:
        print(f"  [{t.role}] {t.id} (deps: {t.dependencies}): {t.goal} (files: {t.files})")


def cmd_run(args: argparse.Namespace) -> None:
    spec = state.load("spec", Spec)
    if not spec:
        print("Error: No spec found. Run 'hackpilot spec' first.")
        sys.exit(1)
    tasks = state.load_tasks()
    if not tasks:
        print("Error: No tasks found. Run 'hackpilot tasks' first.")
        sys.exit(1)

    try:
        tasks = planner.sort_tasks(tasks)
    except Exception as e:
        print(f"Error sorting tasks by dependencies: {e}")
        sys.exit(1)

    for task in tasks:
        if task.status == "done":
            print(f"Task {task.id} already done. Skipping.")
            continue

        task_map = {t.id: t for t in tasks}
        unmet_deps = [dep for dep in task.dependencies if dep in task_map and task_map[dep].status != "done"]
        if unmet_deps:
            print(f"Task {task.id} has unmet dependencies ({unmet_deps}). Skipping for now.")
            continue

        print(f"\n--- Running Task {task.id} ({task.role}): {task.goal} ---")
        context_str = prompts.context.build(task, spec) if hasattr(prompts, "context") else __import__("hackpilot.context", fromlist=["build"]).build(task, spec)
        prompt = prompts.render_task(task, spec, context_str)
        
        reply = providers.ask(prompt)
        try:
            apply.apply(reply, task)
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            state.save_tasks(tasks)
            print(f"Task {task.id} failed during apply: {e}")
            continue

        ok, err = verify.verify(task)
        if ok:
            task.status = "done"
            task.error = None
            print(f"Task {task.id} verified successfully!")
        else:
            print(f"Verification failed for task {task.id}: {err}. Attempting targeted repair...")
            fix_prompt = prompts.render_fix(task, err or "Unknown verification error")
            fix_reply = providers.ask(fix_prompt)
            try:
                apply.apply(fix_reply, task)
            except Exception as e:
                task.status = "failed"
                task.error = f"Apply fix failed: {e}"
                state.save_tasks(tasks)
                print(f"Task {task.id} failed during fix apply: {e}")
                continue

            ok_fix, err_fix = verify.verify(task)
            if ok_fix:
                task.status = "done"
                task.error = None
                print(f"Task {task.id} fixed and verified successfully!")
            else:
                apply.rollback_git()
                task.status = "failed"
                task.error = err_fix
                print(f"Task {task.id} failed verification after fix: {err_fix}")

        state.save_tasks(tasks)
    print("\nExecution complete.")


def cmd_status(args: argparse.Namespace) -> None:
    brief = state.load("brief", Brief)
    spec = state.load("spec", Spec)
    tasks = state.load_tasks()

    print("=== Hackpilot Status ===")
    print(f"Brief: {'Loaded' if brief else 'Not found'}")
    if brief:
        print(f"  Theme: {brief.theme}")
    print(f"Spec Contract: {'Loaded' if spec else 'Not found'}")
    if spec:
        print(f"  Features: {len(spec.features)}")
        print(f"  Conventions: {len(spec.conventions)}")
    print(f"Tasks: {len(tasks)} total")
    for t in tasks:
        print(f"  [{t.status}] {t.id} ({t.role}, deps: {t.dependencies}): {t.goal}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Hackpilot: AI Hackathon Agent CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = subparsers.add_parser("init", help="Initialize a hackathon brief")
    p_init.add_argument("--theme", required=True, help="Hackathon theme/challenge")
    p_init.add_argument("--hours", type=int, default=24, help="Time limit in hours")
    p_init.add_argument("--rules", default="", help="Comma-separated rules")
    p_init.add_argument("--criteria", required=True, help="Comma-separated evaluation criteria")

    # spec
    subparsers.add_parser("spec", help="Generate specification project contract from brief")

    # tasks
    subparsers.add_parser("tasks", help="Generate dependency-aware implementation tasks from spec")

    # run
    subparsers.add_parser("run", help="Run implementation tasks (prompt, apply, verify, repair)")

    # status
    subparsers.add_parser("status", help="Show project status")

    args = parser.parse_args()

    if args.command == "init":
        cmd_init(args)
    elif args.command == "spec":
        cmd_spec(args)
    elif args.command == "tasks":
        cmd_tasks(args)
    elif args.command == "run":
        cmd_run(args)
    elif args.command == "status":
        cmd_status(args)


if __name__ == "__main__":
    main()
