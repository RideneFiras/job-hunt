# Setup on a new machine

## 1. Get the repo

```
git clone https://github.com/RideneFiras/job-hunt-private.git job-hunt
```

That is the complete version (code + `private/`). The public `job-hunt` repo is generated from it with `scripts/export-public.sh`, which drops `private/` and aborts if anything sensitive is found. Only edit the private repo; then run the script to update the public one.

## 2. Claude Code

Open Claude Code in `job-hunt/`. `CLAUDE.md` loads the rules and pulls in `private/CLAUDE.md`, which points to my answers, voice notes and memory. Nothing depends on an old session.

Optional, to also load the notes as Claude's auto-memory for this folder:

```
pwsh private/restore-memory.ps1
```

## 3. Access the server

The server is on my Tailscale network. On the new machine: install Tailscale, log in, then `tailscale status` shows the server name and address. SSH keys are not in any repo; create a new key and add it to the server's `authorized_keys` from a machine that already has access.

## 4. Services (already running on the server)

| Service | Where |
|---|---|
| n8n | public URL behind Cloudflare Tunnel, and on the tailnet |
| NocoDB | tailnet only |
| Dashboard | tailnet only, `/webhook/job-dashboard` on the n8n port |
| Telegram assistant | n8n Agent, private to my Telegram account |
| Opportunities checker | n8n, 08:00, 13:00 and 19:00 |
| Mail sorter | `~/mailsort.py` on the server, started by n8n on new mail (`mailsort.path`), hourly cron backup |

To change the dashboard: edit `job-search/dashboard/index.html`, then copy it to `/opt/n8n/files/dashboard/index.html` on the server.

To refresh the README screenshots: open the dashboard with `?blur=1` at 1440 px wide and check that no name is readable before committing.
