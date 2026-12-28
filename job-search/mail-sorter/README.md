# Mail sorter

Reads new mail over IMAP every 10 minutes, sends subject + sender + snippet to an n8n webhook that classifies it, then applies Gmail labels under `Jobs/` (Interview, Action needed, Rejected, Applied, Other).

Interview and action emails stay in the inbox, starred. An email is archived only if every check passes:

1. category is a confirmation, rejection or other job mail
2. model confidence ≥ 0.9
3. no interview wording left after dropping conditional sentences ("we will contact you if your profile matches")
4. sender is an automated system (ATS, no-reply), except for rejections

Every decision is logged as one JSON line, including why an email was kept.

```
cp mailsort.env.example ~/.mailsort.env && chmod 600 ~/.mailsort.env   # fill it in
*/10 * * * * /usr/bin/python3 ~/mailsort.py >> ~/.mailsort/cron.log 2>&1
```

Python 3 standard library only.
