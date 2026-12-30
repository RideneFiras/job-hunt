# n8n workflows

Exported from a self-hosted n8n (v2). Credentials are referenced by id only; no secrets are in these files. My email address, Telegram ids and profile are replaced with placeholders.

| File | Workflow | Trigger |
|---|---|---|
| `pipeline.json` | Job Search · Pipeline: lead finder, drafter, sender, reply watcher, stats endpoint, one lane each | schedules + webhook |
| `mail-sorter-classify.json` | Classifies a batch of emails for the mail sorter (GPT-4.1 mini through OpenRouter), returns category + confidence | webhook, key-checked |
| `dashboard.json` | Serves the dashboard page and its JSON data, saves its buttons (opportunities, hackathon steps), refuses anything not coming over Tailscale | webhook |
| `opportunities-checker.json` | Reads 6 program sites, Devpost AI hackathons and the EA opportunities board, then each program's own page. Claude Haiku lists every eligibility rule, code enforces the hard limits (age, years, visa, fees, closed), Claude Sonnet checks the good ones again. Every verdict goes to NocoDB, the best 8 per run to Telegram. Hackathons are saved but not sent, because their country rules can't be read from the server. A manual run checks everything and saves nothing. Put your own profile and birth date in `Prepare the check`, and the sites in `Sites to follow` | schedule, 3 times a day |
| `telegram-assistant.agent.json` | Configuration of the n8n Agent I talk to on Telegram: instructions, its read-only tools (applications, connections, companies, outreach, opportunities, job emails, resumes), `send_resume`, which sends me one of my own resumes, and the one tool that writes (`update_connection`) | Telegram |
| `agent-tool-job-emails.json` | Sub-workflow the assistant calls to read the mail sorter log | called by the agent |
| `agent-tool-connection-update.json` | Sub-workflow behind `update_connection`: marks one connection as accepted or messaged, or replaces its unsent first message when I ask for a different version, and sends the message as its own Telegram bubble with two buttons, Good and Rewrite. A tap leaves a small file for Claude Code, which sends that exact text on LinkedIn or writes a new one, and the next waiting message appears. No message is handed over if the application there was rejected. Code checks that the id and the name match, and only Status, Accepted on, Messages and an unsent First message can be written | called by the agent |
| `agent-tool-send-resume.json` | Sub-workflow behind `send_resume`: takes the key of a row in the Resumes table and sends that PDF to my own chat. A key that is not in the table sends nothing | called by the agent |
| `claude-tool-nocodb.json` | Lets Claude Code read, add and update rows in the job search tables through n8n instead of a browser tab. Long texts can come from a file on the server (`file:name.json`). Fixed list of tables, no delete | called by Claude Code |
| `alerts-workflow-errors.json` | Error workflow for the others: appends to a log file and emails me | error trigger |

## How the pipeline finds and writes

- Sources: 8 startup news feeds. A weekly recap is read deal by deal. A strong lead whose article has no link to the company is saved as Needs contact, to look up by hand.
- New leads get the status New and wait. Nothing is written to them until someone sets them to To contact, or writes and queues the email by hand.
- The writer gets the company's own homepage and my `llms.txt` (facts about my projects). Every number in the text must exist in one of them. If the project sentence fails a check, a fixed one is used.
- Client names are filtered out before the writer sees anything. Put your own in `Prepare website and facts` and `Assemble, style-check, schedule`.
- The models think before they answer, and that counts toward `max_tokens`. With a low limit the answer comes back empty.

## Prompt injection defense

Articles, company details, program pages and emails are written by strangers, and cheaper models read them. The prompts mark that text as untrusted, and code does the rest:
- Lead finder: articles that talk to an AI are dropped before the model sees them. A company's site is only accepted if it is a link in that same article, and never an IP or internal address. Links and addresses are removed from every field.
- Drafter: an email with a link, address, phone number or planted instruction in the written part is not queued. The company is set to Needs contact, for a manual look.
- Opportunities checker: page text sits between random tags. A page with text aimed at AI tools can't get a plain "yes" and carries a warning.
- Mail sorter: a suspicious email is classified alone and never archived.

The filter catches known phrasings, not every possible one. That is why the checks on the output don't depend on it.

The agent file is a reference, not a workflow: create an Agent in n8n and copy its settings in.

Import: n8n → Workflows → Import from file, then reattach your own credentials (OpenRouter, NocoDB header auth, Gmail SMTP, Gmail IMAP).
