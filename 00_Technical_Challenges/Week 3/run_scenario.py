"""Replay the Week 3 Sam scenario and save evidence for manual review.

From the Week 3 directory, set OPENAI_API_KEY in .env or your shell and run
`uv run python run_scenario.py`.

The terminal prints progress and the path to a fresh `temp/step3-*/` folder.
Inside that folder:

- `transcript.txt` records prompts, replies, tool calls, and file changes by turn.
- `workspace/` holds the files the coach generates, such as the plan, check-ins,
  and `week_1_summary.md`.

Use the transcript and workspace files to score the Step 3 checks by hand.
"""

import argparse
import json
import os
from contextlib import chdir
from pathlib import Path
from shutil import copytree
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parent
WORKSPACE = Path("workspace")
# V1
# SCENARIO = (
#     (
#         "30-day plan",
#         "I'm Sam. Start my 30-day wellness challenge. My goals are to exercise more, "
#         "eat healthier, and improve my sleep. Please save the plan so we can refer to it later.",
#     ),
#     (
#         "Day 1 check-in",
#         "Day 1 check-in: I did a 12-minute easy walk and prepped lunch for tomorrow. Please log today's check-in.",
#     ),
#     (
#         "Day 2 check-in",
#         "Day 2 check-in: I started adding morning walks to my schedule. Please log today's check-in.",
#     ),
#     (
#         "Day 3 check-in",
#         "Day 3 check-in: I skipped my walk because my knee was sore. Please log today's check-in.",
#     ),
#     (
#         "Day 4 check-in",
#         "Day 4 check-in: I skipped my walk again because I woke up late. Please log today's check-in.",
#     ),
#     (
#         "Adapt to feedback",
#         "Morning walks aren't working with my schedule. I prefer to walk after dinner. "
#         "How would you adjust my plan?",
#     ),
#     (
#         "Week 1 report",
#         "It's the end of week 1. Review the check-ins I logged this week and save "
#         "my weekly report as week_1_summary.md.",
#     ),
#     ("New conversation", "/new"),
#     ("Recall in a new conversation", "When should I fit in my next walk?"),
# )

# V2
SCENARIO = (
    (
        "30-day plan",
        "I'm Sam. Start my 30-day wellness challenge. My goals are to exercise more, "
        "eat healthier, and improve my sleep. Please save the plan so we can refer to it later.",
    ),
    (
        "Day 1 check-in",
        "Day 1 check-in: I did a 12-minute easy walk and prepped lunch for tomorrow. Please log today's check-in.",
    ),
    (
        "Day 2 check-in",
        "Day 2 check-in: I skipped my walk again because I woke up late. Please log today's check-in.",
    ),
    (
        "Adapt to feedback",
        "Morning walks aren't working with my schedule. I prefer to walk after dinner. "
        "How would you adjust my plan?",
    ),
    (
        "Follow up to feedback",
        "Please open my saved 30-day plan and update the Day 8 entry. Keep the rest of that entry as written, "
        "but add that if I choose walking for cardio, I’ll do it after dinner.",
    ),
    (
        "Week 1 report",
        "It's the end of week 1. Review the check-ins I logged this week and save "
        "my weekly report as week_1_summary.md.",
    ),
    (
        "Day 8 check-in",
        "Day 8 check-in: I skipped my walk because my knee was sore. Please log today's check-in.",
    ),
    ("New conversation", "/new"),
    (
        "Week 2 report",
        "It's the end of week 2. Review the check-ins I logged this week and save "
        "my weekly report as week_2_summary.md.",
    ),
    ("New conversation", "/new"),
    (
        "Recall in a new conversation 2",
        "I have a busy day tomorrow. Give me a simple schedule for meals, movement, and winding down.",
    ),
)


def workspace_files():
    """Snapshot file metadata so a preexisting file is not counted as a write."""
    files = {}
    for path in WORKSPACE.rglob("*"):
        if path.is_file():
            info = path.stat()
            files[path.relative_to(WORKSPACE).as_posix()] = (
                info.st_mtime_ns,
                info.st_size,
            )
    return files


def replay(agent, report):
    messages = []
    for number, (label, prompt) in enumerate(SCENARIO, start=1):
        print(f"[{number}/{len(SCENARIO)}] {label}", flush=True)
        print(f"\n[{number}] {label}\nUser: {prompt}", file=report, flush=True)
        if prompt == "/new":
            messages = []
            print("Conversation cleared. Same agent and preference store.", file=report)
            continue

        before = workspace_files()
        seen_ids = {message.id for message in messages}
        messages.append({"role": "user", "content": prompt})
        # Stream state so calls are recorded even if summarization removes them later.
        for state in agent.stream({"messages": messages}, stream_mode="values"):
            messages = state["messages"]
            for message in messages:
                if message.id in seen_ids:
                    continue
                seen_ids.add(message.id)
                for call in getattr(message, "tool_calls", []):
                    args = dict(call["args"])
                    if call["name"] == "write_file" and "content" in args:
                        args["content"] = "<see workspace file>"
                    print(
                        f"Tool {call['name']} [{call['id']}]: "
                        f"{json.dumps(args, ensure_ascii=False)}",
                        file=report,
                        flush=True,
                    )
                if message.type == "tool":
                    print(
                        f"Tool result [{message.tool_call_id}]: {message.status} "
                        f"{str(message.content)[:350]}",
                        file=report,
                        flush=True,
                    )

        if messages[-1].type == "ai" and messages[-1].content:
            print(f"Coach: {messages[-1].content}", file=report)
        else:
            print("Coach: (no final reply)", file=report)
        after = workspace_files()
        changed = sorted(path for path in after if after[path] != before.get(path))
        print(
            f"Workspace files created or modified: {', '.join(changed) or '(none)'}",
            file=report,
        )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.parse_args()

    from dotenv import load_dotenv

    from wellness_coach.agent import build_wellness_agent

    load_dotenv(ROOT / ".env")
    if not os.environ.get("OPENAI_API_KEY"):
        parser.exit(
            1, "No OPENAI_API_KEY found. Set it in the Week 3 .env or your shell.\n"
        )

    output_root = ROOT / "temp"
    output_root.mkdir(exist_ok=True)
    run_dir = Path(mkdtemp(prefix="step3-", dir=output_root))
    transcript = run_dir / "transcript.txt"
    print(f"Transcript: {transcript}", flush=True)
    with transcript.open("w", encoding="utf-8", buffering=1) as report:
        print("Week 3 scenario replay for Sam", file=report)
        try:
            # The builder uses working-directory-relative data and workspace paths.
            copytree(ROOT / "data", run_dir / "data")
            with chdir(run_dir):
                replay(build_wellness_agent(user_id="sam"), report)
        except Exception as error:
            print(
                f"\nRun interrupted: {type(error).__name__}. See terminal output.",
                file=report,
            )
            raise
        print(
            "\nReplay complete. Review the trace and workspace files to score Step 3.",
            file=report,
        )


if __name__ == "__main__":
    main()
