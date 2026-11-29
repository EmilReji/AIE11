"""Send a question file to a running Week 2 API and save a report for manual review."""

import argparse
from datetime import datetime, timezone
import http.client
import json
import math
from pathlib import Path
import socket
import tempfile
import time
from urllib.parse import urlsplit


PROJECT_DIR = Path(__file__).resolve().parent


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def request(base_url: str, path: str, timeout: float, payload: dict | None = None):
    """Make one request, without redirects or retries; preserve error response bodies."""
    url = urlsplit(base_url)
    connection_type = (
        http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    )
    connection = connection_type(url.hostname, url.port, timeout=timeout)
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    try:
        connection.request(
            "GET" if payload is None else "POST",
            url.path.rstrip("/") + path,
            body=body,
            headers=headers,
        )
        response = connection.getresponse()
        status = response.status
        content_type = response.getheader("Content-Type", "")
        raw = response.read().decode("utf-8", errors="replace")
        return status, content_type, raw
    finally:
        connection.close()


def render_body(raw: str) -> tuple[str, bool]:
    """Pretty-print JSON without shortening it, or retain a non-JSON response verbatim."""
    try:
        return json.dumps(json.loads(raw), indent=2, ensure_ascii=False), True
    except ValueError:
        return raw, False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", type=Path, help="UTF-8 file: one question per line")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("-k", type=int, default=3, help="requested k (1–10; default: 3)")
    parser.add_argument("--timeout", type=float, default=300,
                        help="socket timeout in seconds for each HTTP operation (default: 300)")
    parser.add_argument("--output-dir", type=Path,
                        default=PROJECT_DIR / "logs" / "evaluations")
    parser.add_argument("--label", default="", help="run label, e.g. baseline or augmentation")
    args = parser.parse_args(argv)
    if not 1 <= args.k <= 10:
        parser.error("-k must be between 1 and 10")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    try:
        url = urlsplit(args.base_url)
        port = url.port
        if (url.scheme not in {"http", "https"} or not url.hostname
                or url.username is not None or url.password is not None
                or url.query or url.fragment or (port is not None and port == 0)):
            raise ValueError("use an http(s) URL without credentials, query, or fragment")
    except ValueError as error:
        parser.error(f"Invalid --base-url: {error}")

    question_path = args.questions.resolve()
    try:
        questions = [line.strip() for line in
                     question_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    except (OSError, UnicodeError) as error:
        parser.error(f"Cannot read questions: {error}")
    if not questions:
        parser.error("The question file must contain at least one nonblank line")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", prefix=f"evaluation_{timestamp}_",
        suffix=".txt", dir=args.output_dir.resolve(), delete=False,
    ) as report:
        print(f"Report: {report.name}", flush=True)
        report.write(
            f"Run (UTC): {utc_now()}\nLabel: {args.label}\n"
            f"Questions file: {question_path}\nBase URL: {args.base_url}\n"
            f"Questions: {len(questions)}\nRequested k: {args.k}\n"
            f"Socket timeout: {args.timeout}s\n"
            "Server commit/corpus/web-search configuration (record manually):\n"
            "The current app uses startup k; request k does not change retrieval yet.\n"
            "HTTP/JSON success does not imply answer correctness or schema validity.\n"
            "Server stdout/stderr are separate; this report captures HTTP responses.\n"
            "A timeout or interruption does not guarantee server work has stopped.\n"
        )
        report.flush()
        completed = failures = 0
        try:
            report.write(f"\nHealth check (UTC): {utc_now()}\n")
            report.flush()
            try:
                status, content_type, raw = request(args.base_url, "/health", args.timeout)
                rendered, is_json = render_body(raw)
                report.write(f"HTTP status: {status}\nContent-Type: {content_type}\n{rendered}\n")
                health = json.loads(raw) if is_json else None
                ready = (200 <= status < 300 and isinstance(health, dict)
                         and health.get("agent_ready") is True)
                if not ready:
                    report.write("ABORTED: health check did not report agent_ready=true. No questions sent.\n")
                    print("Server is not ready; no questions sent. See report.", flush=True)
                    return 1
            except (OSError, http.client.HTTPException) as error:
                report.write(f"ABORTED: health check failed: {type(error).__name__}: {error}\n")
                print("Health check failed; no questions sent. See report.", flush=True)
                return 1

            for number, question in enumerate(questions, start=1):
                payload = {"question": question, "k": args.k}
                report.write(
                    f"\n{'=' * 72}\nQuestion {number}/{len(questions)}\n"
                    f"Started (UTC): {utc_now()}\nPOST {args.base_url.rstrip('/')}/ask\n"
                    f"Request JSON:\n{json.dumps(payload, indent=2, ensure_ascii=False)}\n"
                )
                report.flush()
                print(f"Running question {number}/{len(questions)}...", flush=True)
                started = time.perf_counter()
                try:
                    status, content_type, raw = request(args.base_url, "/ask", args.timeout, payload)
                    rendered, is_json = render_body(raw)
                    successful = 200 <= status < 300 and is_json
                    outcome = f"HTTP {status}" + (" (non-JSON response)" if not is_json else "")
                    report.write(f"HTTP status: {status}\nContent-Type: {content_type}\nResponse:\n{rendered}\n")
                except (TimeoutError, socket.timeout):
                    successful = False
                    outcome = "TIMEOUT — server may still be processing this question"
                except (OSError, http.client.HTTPException) as error:
                    successful = False
                    outcome = f"REQUEST ERROR: {type(error).__name__}: {error}"
                failures += not successful
                completed += 1
                report.write(
                    f"Execution result: {outcome}\nFinished (UTC): {utc_now()}\n"
                    f"Duration: {time.perf_counter() - started:.2f}s\n"
                    "Expected behavior/evidence:\nManual result (PASS/FAIL):\n"
                    "Failure stage and notes:\n"
                )
                report.flush()
                print(f"  {outcome}", flush=True)
        except KeyboardInterrupt:
            report.write(
                f"\nINTERRUPTED (UTC): {utc_now()}; current response may not have been collected.\n"
                f"Completed: {completed}/{len(questions)}; execution failures: {failures}\n"
            )
            report.flush()
            print(f"\nStopped. Partial report: {report.name}")
            return 130

        report.write(f"\nCompleted: {completed}/{len(questions)}; execution failures: {failures}\n")
        print(f"Completed: {completed}; execution failures: {failures}\nReport: {report.name}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
