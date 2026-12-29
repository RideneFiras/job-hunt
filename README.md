![Job search, automated: find, write, send, sort, see](docs/img/banner.png)

# job-hunt

My own job search, run as a small automation system on a home server.

![n8n](https://img.shields.io/badge/n8n-EA4B71?style=flat-square&logo=n8n&logoColor=white)
![NocoDB](https://img.shields.io/badge/NocoDB-4351E8?style=flat-square)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-D97757?style=flat-square&logo=claude&logoColor=white)
![OpenRouter](https://img.shields.io/badge/OpenRouter-6566F1?style=flat-square&logo=openrouter&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Debian](https://img.shields.io/badge/Debian-A81D33?style=flat-square&logo=debian&logoColor=white)
![Gmail](https://img.shields.io/badge/Gmail-EA4335?style=flat-square&logo=gmail&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-26A5E4?style=flat-square&logo=telegram&logoColor=white)
![Tailscale](https://img.shields.io/badge/Tailscale-242424?style=flat-square&logo=tailscale&logoColor=white)
![Cloudflare](https://img.shields.io/badge/Cloudflare-F38020?style=flat-square&logo=cloudflare&logoColor=white)

I'm Firas Ridene, an AI engineer from Tunis looking for a role in Europe. Applying by hand took me a full day for about 16 applications, so I did what I do with every repetitive process: mapped it, then automated the parts that don't need me. This repo is that system. It is personalized to me (my rules, my pipeline, my server), not a template, but every piece is readable and reusable.

Portfolio: [firasridene.tech](https://firasridene.tech) · GitHub: [RideneFiras](https://github.com/RideneFiras)

> **This repo is a showcase.** It holds the code, workflows and screenshots of the system. My personal information and context (application answers, writing notes, the current state of the search) live in a separate private repository.

> **About the dashboard:** it is intentionally light, a single HTML file with no build step, because it runs on my home server: an old 2013 laptop (i3, 4 GB RAM) turned into a Debian box. How that server was built is in its own repo: [RideneFiras/homelab](https://github.com/RideneFiras/homelab).

![Dashboard overview](docs/img/dashboard-overview.png)

## What it does

| Part | What it does | Runs on |
|---|---|---|
| **Lead finder** | Every morning, finds recently funded small companies, scores the fit (1 to 10), finds a verified contact address | n8n + LLM via OpenRouter |
| **Drafter** | Writes a personal cold email per company, runs a style check (no buzzwords, no em dashes, no names it should not use), picks one of 5 resume variants | n8n + Claude |
| **Sender** | Sends at most one email every 10 minutes on weekdays, with a daily cap that grows each week, one contact per domain, and logs every send | n8n + Gmail SMTP |
| **Reply watcher** | Matches replies and bounces to the right company and updates its status | n8n + Gmail IMAP |
| **Mail sorter** | Labels every job email in Gmail (interview, action needed, rejected, confirmation) and archives only what is safe to archive | Python on the server, started by n8n |
| **Applications** | Claude applies to posted jobs in my browser one listing at a time, on LinkedIn or on the company's own site, reads the description first, skips hard blockers, logs everything | Claude Code + Chrome |
| **Dashboard** | One page for the whole search: what went out, what came back, what needs me, day by day | n8n webhook + Tabler + ApexCharts |
| **Telegram assistant** | I ask it anything about the search from my phone ("who is this person who just accepted?", "did we apply to X?"). It looks the answer up in the database. When someone accepts, it marks them as accepted and sends me the message prepared for them in its own bubble, ready to copy. That is the only thing it can change | n8n Agent + Claude Haiku |
| **Opportunities checker** | Three times a day, reads new fellowships, programs, grants and AI hackathons from 8 sources, reads the program's own page, checks every rule against my profile (hard limits are enforced in code), has a stronger model check the good ones again, sends the best fits to Telegram. The dashboard lists them by deadline, with buttons to mark what I applied to | n8n + Claude Haiku and Sonnet |
| **Alerts** | Any failed workflow run is logged and emailed to me | n8n error workflow |

Everything is tracked in NocoDB (self-hosted Airtable alternative) on the same server.

## Architecture

Two halves. The server half runs by itself, every day, with nobody logged in. The browser half (applying to posted jobs on LinkedIn) runs only when I open a Claude Code session and ask for it.

```mermaid
flowchart LR
  subgraph AUTO["Runs by itself on the home server, 24/7"]
    direction TB
    LF["Lead finder<br/>daily 06:30"] --> DR["Drafter<br/>weekdays 07:40"] --> SE["Sender<br/>every 10 min, weekdays"]
    RW["Reply and bounce watcher<br/>on new mail"]
    MS["Mail sorter<br/>on new mail, hourly backup"]
    OC["Opportunities checker<br/>3 times a day"]
    DB[(NocoDB)]
    LF & DR & SE & RW & OC --> DB
  end
  subgraph ASK["Runs when I ask"]
    CL["Claude Code + Chrome<br/>applies on LinkedIn,<br/>sends connection requests"]
  end
  CL --> DB
  DB --> DASH["Dashboard"]
  DB <-->|reads, marks accepted| AG["Assistant<br/>on Telegram"]
  SE -->|Gmail| OUT((companies))
  MS -->|labels, archive| GM[(Gmail)]
```

The lead finder checks both the outreach table and the applications table before adding a company, so nobody gets an application and a cold email.

Access: the dashboard and database are reachable only over Tailscale. Requests that come through the public Cloudflare tunnel are refused by the workflow itself.

## Screenshots

Company names, people and email subjects are blurred (the dashboard has a `?blur=1` mode for this).

**Day view.** Click any day to see exactly what happened: applications, answers, connection requests, emails, failed runs, and what is waiting for me.
![Day view](docs/img/dashboard-day.png)

**LinkedIn tab.** Every listing read, why it was skipped, where applications went.
![LinkedIn](docs/img/dashboard-linkedin.png)

Opportunities, soonest deadline first, with buttons to mark what I applied to:

![Opportunities](docs/img/dashboard-opportunities.png)

**Inbox tab.** What the mail sorter did with each job email.
![Inbox](docs/img/dashboard-inbox.png)

**The n8n pipeline** (one canvas, one lane per flow). Here, the drafter and sender lanes:
![n8n drafter and sender](docs/img/n8n-drafter-sender.png)

**Server homepage.** A single card with the four numbers that matter.
![Server homepage](docs/img/server-homepage.png)

## Design decisions

- **Being wrong is expensive in one direction.** A misfiled interview invitation costs far more than a cluttered inbox. The mail sorter archives an email only when all four hold: the category is safe (confirmation, rejection), the model is at least 90% confident, no interview wording survives after removing conditional sentences ("we will contact you if your profile matches"), and the sender is an automated system. Everything else stays in the inbox.
- **Deliverability over volume.** Free Gmail, a daily cap that ramps 5, 8, 12, 15, a 6 minute gap, one email per domain, verified addresses only.
- **Never invent.** Application answers come from a fixed answer sheet. Anything not on it is held and reported, never guessed.
- **Human in the loop where it matters.** Applications go out on their own; messages to people and anything ambiguous wait for my OK.
- **The assistant can only read.** It answers from the database and the mail log and has no tool that sends, edits or deletes, so a bad answer costs nothing.
- **Boring, proven UI, sized for the hardware.** The dashboard is a single HTML file on Tabler, ApexCharts and Tabler Icons from a CDN, with no build step and no extra service, so it costs the home server almost nothing. Server setup: [homelab](https://github.com/RideneFiras/homelab).

## Repo layout

```
job-search/
  dashboard/index.html      the dashboard (served by n8n from /files)
  mail-sorter/              Gmail sorter (Python, stdlib only) and its config template
  n8n/                      exported workflows: pipeline, mail sorter classifier, dashboard, alerts, opportunities checker, Telegram assistant
  nocodb-schema.md          tables and fields
docs/
  rules.md                  how the automation is allowed to behave
  setup.md                  how to bring it up on a new machine
  img/                      screenshots
CLAUDE.md                   instructions for Claude Code sessions in this repo
private/                    personal layer, only in the private repo
```

This public repo is a showcase of the work. The full version, with my personal context (application answers, writing voice, Claude's memory of how I work, current state of the search, browser helper scripts), lives in a private repository. This copy is generated from it with everything personal removed.

## Built with

| Technology | What it does here |
|---|---|
| **n8n** (self-hosted) | Runs every flow: lead finder, drafter, sender, reply watcher, opportunities checker, alerts. Also serves the dashboard and hosts the Telegram assistant |
| **NocoDB** (self-hosted) | The database behind everything: companies, emails, applications, connections, opportunities |
| **Claude Sonnet and Haiku**, through OpenRouter | Sonnet writes the emails. Haiku scores leads, checks opportunities and answers on Telegram |
| **GPT-4.1 mini**, through OpenRouter | Classifies incoming job emails |
| **Python**, standard library only | The mail sorter |
| **Gmail**, SMTP and IMAP | Sending, receiving and labelling |
| **Claude Code** with Chrome | Applies to posted jobs, one listing at a time |
| **Tabler, ApexCharts, Tabler Icons** | The dashboard, a single HTML file |
| **Debian, Docker** | The [home server](https://github.com/RideneFiras/homelab) it all runs on |
| **Tailscale, Cloudflare Tunnel** | Private access for me, a public address only for n8n |

## License

MIT for the code. The screenshots show my own data and are not licensed for reuse.
