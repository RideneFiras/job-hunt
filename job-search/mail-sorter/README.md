# Mail sorter

Runs as soon as new mail arrives (the n8n pipeline's inbox trigger writes a file that `mailsort.path` watches), with an hourly cron as backup. It reads new mail over IMAP, sends subject + sender + snippet to an n8n webhook that classifies it, then applies Gmail labels under `Jobs/` (Interview, Action needed, Rejected, Applied, Other).

Interview and action emails stay in the inbox, starred. An email is archived only if every check passes:

1. category is a confirmation, rejection or other job mail
2. model confidence ≥ 0.9
3. no interview wording left after dropping conditional sentences ("we will contact you if your profile matches")
4. sender is an automated system (ATS, no-reply), except for rejections

Every decision is logged as one JSON line, including why an email was kept.

```
cp mailsort.env.example ~/.mailsort.env && chmod 600 ~/.mailsort.env   # fill it in
sudo cp mailsort.service mailsort.path /etc/systemd/system/ && sudo systemctl enable --now mailsort.path   # set User and paths first
5 * * * * /usr/bin/flock ~/.mailsort/lock /usr/bin/python3 ~/mailsort.py >> ~/.mailsort/cron.log 2>&1   # backup
```

Python 3 standard library only.
