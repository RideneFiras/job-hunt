# NocoDB schema

Two bases on purpose: the n8n pipeline writes only to **Job Search**; applications made in the browser go to **LinkedIn Applications (Claude)**. Workflows reach NocoDB through its REST API (`http://nocodb:8080`, header `xc-token`), never through the database directly.

## Base: Job Search (n8n cold outreach)

**Companies**: Name, Website, Domain, Location, Language, Funding, What they do, Tier (A/B), Fit score (1-10), Fit reason, Status, Channel (Email / LinkedIn / Careers form / None), Contact, Email, Email source, Careers page, Open roles, Found via, Source URL, Added by, Resume variant, Resume sent, Last contacted, Next step, Follow-up due, Notes.

Status values: New, To contact, Needs contact, Queued, Scheduled, Sent, Replied, Interview, Offer, Rejected, No reply, Bounced, Skipped, Old pipeline.

**Outreach** (one row per email, linked to Companies): Subject, Company name, To, From, Type (first email / follow-up), Status (Queued / Scheduled / Sent / Failed / Bounced / Replied), Scheduled for, Sent at, Resume variant, Resume file, Body, Reply, Message ID, Error.

**Opportunities** (fellowships, programs, grants, one row per post checked): Title, Verdict (yes / maybe / no), Category, Status (New / Interested / Applying / Applied / Skipped / Expired), Why, Deadline (YYYY-MM-DD), Where, Funding, Link, Source, Published, Notes. The dashboard buttons change Status. Rows found by hand in the LinkedIn feed have Source = "LinkedIn feed", and the dashboard has a filter for them.

**Resumes** (one row per resume PDF): Label, Key (file name without .pdf, also the Resume variant in Outreach), Good for, Not for, Projects shown, File, Updated on. Read it to choose a resume for a role or program.

**Hackathon plan** (one row per step): Step, Phase, Start, Due, Who (Firas / Claude / Both), Status (To do / Done), Done on, Done when (the check to run before ticking it), Notes, Sort. The Hackathon page of the dashboard shows it as a timeline and a checklist, and ticking a step there changes Status and Done on.

## Base: LinkedIn Applications (Claude)

**Applications**: Company, Role, Location, Status (Sent / Needs Firas / Skipped / Interview / Rejected / Offer), Channel, Resume (a Key from Resumes, or LinkedIn stored), Salary asked, Contact, Notes, Answers (cover letter and the answers typed on the form, word for word), Applied on, Job link, Website (company site, so the lead finder never cold-emails a company already applied to).

**Connections**: Name, Title, Company, Status (Pending / Accepted / Ignored), Why, Sent on, Accepted on, Profile, About (who they are), First message (the draft to send once they accept, written when the request goes out), Messages (what was really sent and any reply).
