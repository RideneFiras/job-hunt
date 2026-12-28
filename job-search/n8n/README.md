# n8n workflows

Exported from a self-hosted n8n (v2). Credentials are referenced by id only; no secrets are in these files. My email address is replaced with `you@example.com`.

| File | Workflow | Trigger |
|---|---|---|
| `pipeline.json` | Job Search · Pipeline: lead finder, drafter, sender, reply watcher, stats endpoint, one lane each | schedules + webhook |
| `mail-sorter-classify.json` | Classifies a batch of emails for the mail sorter (GPT-4.1 mini through OpenRouter), returns category + confidence | webhook, key-checked |
| `dashboard.json` | Serves the dashboard page and its JSON data, refuses anything not coming over Tailscale | webhook |
| `alerts-workflow-errors.json` | Error workflow for the others: appends to a log file and emails me | error trigger |

Import: n8n → Workflows → Import from file, then reattach your own credentials (OpenRouter, NocoDB header auth, Gmail SMTP, Gmail IMAP).
