# Curl Tests

Run:

```bash
./scripts/test_curl.sh
```

The script uses curl and `.venv/bin/python` for JSON parsing. It does not require `jq`.

It writes:

- a readable Markdown report in `logs/curl-report-<run-id>.md`
- a machine-readable request log in `logs/curl-report-<run-id>.jsonl`
