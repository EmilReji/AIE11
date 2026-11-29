# Running a batch of questions

This helper sends questions sequentially to your running API and saves one report
per run. It uses Python's standard library, does not modify the app, and does not
grade answers. Write your own ten questions for Step 3.

## Prepare and run

Create `questions.txt` in Week 2 with one complete question per line. Blank lines
are ignored. Any number of questions is accepted. Other lines are sent as written
(apart from surrounding whitespace), so leave out numbering, comments, and headings.
Keep expected answers and evidence in separate notes, prepared before testing.

Start the server in one terminal, from Week 2:

```bash
uv run python -m agent_app
```

In a second terminal, also from Week 2:

```bash
uv run python run_questions.py questions.txt --label baseline
```

The runner first checks `/health` and requires `agent_ready: true`. If that fails,
it records the health response/error and stops without sending questions. It does
not launch or stop the server, load `.env`, or require its own API keys. The running
server uses its existing model, corpus, and web-search configuration. Requests to
the real app can incur model and tool API costs.

Options:

```bash
uv run python run_questions.py questions.txt --base-url http://127.0.0.1:9000
uv run python run_questions.py questions.txt -k 3 --timeout 600 --label after-change
uv run python run_questions.py questions.txt --output-dir ./my-reports
uv run python run_questions.py --help
```

Question-file and explicit output-directory paths are relative to your current
directory. The default output directory is always `Week 2/logs/evaluations/`.
The base URL may include a path prefix, but not credentials, query, or fragment.
The runner makes no redirects or automatic retries.

## Review the report

Each report has a UTC timestamp and unique suffix; earlier reports are not
overwritten. It includes exact request values, start/finish timestamps, elapsed
time, HTTP status, and full response JSON (including sources and trace). Non-JSON
responses, such as plain-text server errors, are preserved too. JSON is formatted
for readability rather than retained byte-for-byte. Results are flushed after
each question. Ctrl+C preserves a partial report; the interrupted response may
not be collected.

Fill in the report's manual configuration field with the server's commit, corpus,
and whether web search is enabled. Do not put keys or other credentials there.
Then fill in each question's expected behavior, manual PASS/FAIL, and failure stage.
An HTTP 2xx JSON response counts as execution success only: the helper does not
validate `AskResponse` or judge grounding, correctness, or tool selection.

Execution exit codes:

- `0`: every question returned a successful HTTP status and JSON.
- `1`: health check failed, or at least one request failed, timed out, returned an
  unsuccessful status, or returned non-JSON. After question failures the runner
  continues with the remaining questions.
- `2`: invalid command-line arguments or question file.
- `130`: interrupted during the health check or question batch.

## Current limitations and comparison notes

- `k` is recorded and sent, but the current app uses the retriever's startup `k`;
  changing request `k` does not yet change retrieval count.
- The timeout is a socket-operation timeout, not a strict total wall-clock limit.
  Timing out or pressing Ctrl+C does not guarantee the server cancels model/tool
  work. A later question may overlap server work from a timed-out request. There
  are no automatic retries; review failures before deliberately rerunning them.
- Server stdout/stderr are not available through `/ask`. Keep the server terminal
  or a separately captured server log for stack traces, correlating by timestamps
  and question order. Do not start a second server against the same Qdrant folder.
- Keep the corpus, server code, settings, and question file unchanged during a run.
  Restart the server after code/configuration changes before the comparison run.
  Use the same questions for baseline and augmentation, noting web availability.
- Reports contain user questions and complete responses. Review them before
  sharing. Copy selected reports outside the ignored logs directory deliberately
  if you want to retain them in Git.
