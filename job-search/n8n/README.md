# n8n workflows

Exported from a self-hosted n8n (v2). Credentials are referenced by id only; no secrets are in these files. My email address, Telegram ids and profile are replaced with placeholders.

| File | Workflow | Trigger |
|---|---|---|
| `pipeline.json` | Job Search · Pipeline: lead finder, drafter, sender, reply watcher, stats endpoint, one lane each | schedules + webhook |
| `mail-sorter-classify.json` | Classifies a batch of emails for the mail sorter (GPT-4.1 mini through OpenRouter), returns category + confidence | webhook, key-checked |
| `dashboard.json` | Serves the dashboard page and its JSON data, refuses anything not coming over Tailscale | webhook |
| `opportunities-checker.json` | Reads 6 program sites, Devpost AI hackathons and the EA opportunities board, checks each post against a profile with Claude Haiku (age limits and deadlines are checked again in code), saves every verdict to NocoDB, sends the best 8 per run to Telegram. Put your own profile and birth date in the `Prepare the check` node, and the sites in `Sites to follow` | schedule, 3 times a day |
| `telegram-assistant.agent.json` | Configuration of the n8n Agent I talk to on Telegram: instructions and its read-only tools (applications, connections, companies, outreach, opportunities, job emails) | Telegram |
| `agent-tool-job-emails.json` | Sub-workflow the assistant calls to read the mail sorter log | called by the agent |
| `alerts-workflow-errors.json` | Error workflow for the others: appends to a log file and emails me | error trigger |

The agent file is a reference, not a workflow: create an Agent in n8n and copy its settings in.

Import: n8n → Workflows → Import from file, then reattach your own credentials (OpenRouter, NocoDB header auth, Gmail SMTP, Gmail IMAP).
