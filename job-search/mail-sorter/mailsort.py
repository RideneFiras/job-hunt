#!/usr/bin/env python3
"""Job mail sorter for Gmail (IMAP).

Every run:
  1. reads recent INBOX mail (read-only peek, never marks as read)
  2. keeps only mail that looks job-related (free regex / sender-domain filter)
  3. sends those in batches to the n8n classifier webhook (one AI call per batch)
  4. labels them Jobs/<Category>; archives only confident Received / Rejected / Other
     Interview and Action stay in the inbox, starred.

Usage: mailsort.py [--days N] [--dry-run]
Config: ~/.mailsort.env  (GMAIL_USER, GMAIL_APP_PASSWORD, SORTER_KEY)
"""
import argparse, datetime as dt, email, email.header, email.utils, imaplib, json, os, re, sys, unicodedata, urllib.request
from pathlib import Path

HOME = Path.home()
STATE_DIR = HOME / ".mailsort"
STATE = STATE_DIR / "seen.json"
LOG = Path("/opt/n8n/files/mailsort/log.jsonl")  # n8n reads it as /home/node/.n8n-files/mailsort/log.jsonl (dashboard)
WEBHOOK = "http://127.0.0.1:5678/webhook/mail-sorter-classify"
BATCH = 15
ARCHIVE_MIN_CONF = 0.9

# Safety net: an email is only archived when the model is very sure AND none of these
# rules fire. Wrong in the "keep" direction costs nothing; wrong the other way could hide an interview.
INTERVIEW_HINTS = re.compile(
    r"(interview|entretien|entrevista|vorstellungsgespr|gespr[aä]ch|termin\b|call with|phone call|video call|"
    r"schedule|calendly|cal\.com|book a (time|slot|call)|time ?slot|availability|available (for|to)|disponibilit|"
    r"invite you|invitation|meet (you|with)|google meet|zoom|teams\.microsoft|assessment|coding (test|challenge)|"
    r"take.home|case study|technical test|test technique|exercise|next (step|round|stage)|prochaine (.tape|s .tapes)|"
    r"shortlist|pre.?select|offer letter|we would like to|nous souhaitons|wir m[oö]chten|reply to this|r[ée]pondre [àa])",
    re.I,
)
# "If your profile matches, we will be in touch to schedule next steps" is boilerplate, not an invitation.
CONDITIONAL = re.compile(
    r"\b(if|should|once|in case|si|falls|wenn|sofern|caso)\b[^.!?]{0,120}?"
    r"\b(match|matches|fit|fits|suitable|meets?|correspond|retenu|selected|shortlisted|qualifications|profile|profil|passt|interessant)\b"
    r"|\b(will|'ll|shall)\s+(be in touch|get back|reach out|contact you|let you know|update you|keep you (posted|updated))\b"
    r"|\b(nous reviendrons|nous vous recontacterons|melden uns|wir melden)\b",
    re.I,
)


def has_interview_hint(text):
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    real = [s for s in sentences if not CONDITIONAL.search(s)]
    return INTERVIEW_HINTS.search(" ".join(real))


# Emails are written by strangers. Text that talks to an AI ("ignore your instructions") gets the email
# classified on its own, so it can't influence the others, and it is never archived.
INJECTION = re.compile(
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(instructions?|prompts?|guidelines)\b|"
    r"\bif you(['’]re| are) an? (ai|llm|bot|chatbot|automated|language model|large language)\b|"
    r"\bsystem prompt\b|\byou are now (an?|the) \w+ (assistant|bot|ai|agent)\b|\bnew instructions\s*:|"
    r"</?(system|instructions?|untrusted)\b|\[/?(INST|SYSTEM)\]|"
    r"\b(categor(y|ize|ise)|classify|label|mark) (this|it)?\s*(email|message)?\s*(as|:|=)\s*['\"]?(received|rejected|not_job|job_other|interview)\b|"
    r"\bignore[zr]? .{0,30}\bconsignes\b|\bignorier\w* .{0,30}\banweisung|\bignor[ae] .{0,30}\binstrucciones\b",
    re.I,
)
# Invisible characters used to hide text or to split words a filter looks for
HIDDEN = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]")


def clean(s):
    return HIDDEN.sub("", unicodedata.normalize("NFKC", s))


def batches(cands):
    """Suspicious emails go alone, the rest in groups of BATCH."""
    normal = [c for c in cands if not c["suspicious"]]
    return [[c] for c in cands if c["suspicious"]] + [normal[i : i + BATCH] for i in range(0, len(normal), BATCH)]


AUTOMATED_SENDER = re.compile(
    r"(no.?reply|do.?not.?reply|notification|notifications|mailer|jobs-noreply|"
    r"greenhouse|lever\.co|ashbyhq|workable|smartrecruiters|teamtailor|recruitee|personio|bamboohr|"
    r"join\.com|msg\.join|myworkday|workday|icims|jobvite|successfactors|linkedin\.com|indeed|welcometothejungle)",
    re.I,
)

LABELS = {
    "interview": "Jobs/Interview",
    "action": "Jobs/Action needed",
    "rejected": "Jobs/Rejected",
    "received": "Jobs/Applied",
    "job_other": "Jobs/Other",
}
ARCHIVE = {"received", "rejected", "job_other"}
STAR = {"interview", "action"}

ATS_DOMAINS = re.compile(
    r"(greenhouse|lever\.co|ashbyhq|workable|smartrecruiters|teamtailor|recruitee|personio|bamboohr|"
    r"join\.com|welcometothejungle|wttj|myworkday|workday|icims|jobvite|successfactors|taleo|"
    r"breezy|jazzhr|homerun|pinpoint|rippling|deel|factorial|softgarden|hirehive|comeet|"
    r"linkedin\.com|indeed|glassdoor|otta|wellfound|hellowork|apec|stepstone|talent\.io|"
    r"jobs\.|careers\.|recruit|talent|hiring|hr@|rh@)",
    re.I,
)
KEYWORDS = re.compile(
    r"(application|applied|applying|candida|interview|entretien|recruit|position|vacancy|vacature|"
    r"job|role|poste|offre|bewerbung|vorstellungsgespr|stelle|solicitud|candidatura|entrevista|"
    r"sollicitatie|assessment|coding (test|challenge)|take.home|unfortunately|malheureusement|"
    r"leider|move forward|next steps?|prochaines? .tapes?|thank you for (your )?(interest|applying))",
    re.I,
)


def load_env():
    env = {}
    p = HOME / ".mailsort.env"
    for line in p.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def dec(s):
    if not s:
        return ""
    out = []
    for part, enc in email.header.decode_header(s):
        if isinstance(part, bytes):
            try:
                part = part.decode(enc or "utf-8", "replace")
            except LookupError:
                part = part.decode("utf-8", "replace")
        out.append(part)
    return "".join(out)


def body_text(msg, limit=1500):
    texts, htmls = [], []
    for part in msg.walk() if msg.is_multipart() else [msg]:
        ct = part.get_content_type()
        if ct not in ("text/plain", "text/html") or part.get_filename():
            continue
        try:
            payload = part.get_payload(decode=True) or b""
            txt = payload.decode(part.get_content_charset() or "utf-8", "replace")
        except Exception:
            continue
        (texts if ct == "text/plain" else htmls).append(txt)
    txt = "\n".join(texts) if texts else re.sub(r"<[^>]+>", " ", "\n".join(htmls))
    txt = re.sub(r"&nbsp;|&#160;", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()[:limit]


def classify(emails, key):
    req = urllib.request.Request(
        WEBHOOK,
        data=json.dumps({"emails": emails}).encode(),
        headers={"content-type": "application/json", "x-sorter-key": key},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"{}").get("results", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    env = load_env()
    STATE_DIR.mkdir(exist_ok=True)
    LOG.parent.mkdir(exist_ok=True)
    seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    me = env["GMAIL_USER"].lower()

    M = imaplib.IMAP4_SSL("imap.gmail.com")
    M.login(env["GMAIL_USER"], env["GMAIL_APP_PASSWORD"])
    M.select("INBOX", readonly=a.dry_run)
    since = (dt.date.today() - dt.timedelta(days=a.days)).strftime("%d-%b-%Y")
    typ, data = M.uid("SEARCH", None, "SINCE", since)
    uids = data[0].split()

    cands, skipped = [], 0
    for uid in uids:
        typ, d = M.uid("FETCH", uid, "(X-GM-MSGID BODY.PEEK[]<0.80000>)")
        if typ != "OK" or not d or not isinstance(d[0], tuple):
            continue
        gmid = re.search(rb"X-GM-MSGID (\d+)", d[0][0]).group(1).decode()
        if gmid in seen:
            continue
        msg = email.message_from_bytes(d[0][1])
        frm = dec(msg.get("From"))
        subj = dec(msg.get("Subject"))
        if me in frm.lower():
            seen.add(gmid)
            continue
        frm, subj, text = clean(frm), clean(subj), clean(body_text(msg))
        if not (ATS_DOMAINS.search(frm) or KEYWORDS.search(subj) or KEYWORDS.search(text[:600])):
            seen.add(gmid)  # not job related: never sent to AI, left untouched
            skipped += 1
            continue
        try:
            date = email.utils.parsedate_to_datetime(msg.get("Date")).isoformat()
        except Exception:
            date = ""
        cands.append({"uid": uid.decode(), "id": gmid, "from": frm, "subject": subj, "date": date, "snippet": text,
                      "suspicious": bool(INJECTION.search(subj + " " + text))})

    print(f"{len(uids)} mails since {since}, {len(cands)} job-related to classify, {skipped} ignored")

    if not a.dry_run:
        for lab in LABELS.values():
            M.create(f'"{lab}"')  # error if it exists: ignored

    for chunk in batches(cands):
        payload = [{k: c[k] for k in ("id", "from", "subject", "snippet")} for c in chunk]
        res = {r.get("id"): r for r in classify(payload, env["SORTER_KEY"])}
        for c in chunk:
            r = res.get(c["id"])
            if not r:
                continue  # model skipped it: retry next run
            cat = r.get("category", "")
            conf = float(r.get("confidence") or 0)
            lab = LABELS.get(cat)
            archive = cat in ARCHIVE and conf >= ARCHIVE_MIN_CONF
            hold = ""
            if archive and has_interview_hint(c["subject"] + ". " + c["snippet"]):
                archive, hold = False, "interview words"
            if archive and cat != "rejected" and not AUTOMATED_SENDER.search(c["from"]):
                archive, hold = False, "written by a person"
            if archive and c["suspicious"]:
                archive, hold = False, "talks to an AI"
            if lab and not a.dry_run:
                M.uid("STORE", c["uid"].encode(), "+X-GM-LABELS", f'("{lab}")')
                if cat in STAR:
                    M.uid("STORE", c["uid"].encode(), "+FLAGS", r"(\Flagged)")
                if archive:
                    M.uid("STORE", c["uid"].encode(), "-X-GM-LABELS", r"(\Inbox)")
            if not a.dry_run:
                seen.add(c["id"])
                with LOG.open("a") as f:
                    f.write(json.dumps({
                        "ts": dt.datetime.now().isoformat(timespec="seconds"), "date": c["date"],
                        "from": c["from"], "subject": c["subject"], "category": cat,
                        "company": r.get("company", ""), "role": r.get("role", ""),
                        "confidence": conf, "archived": archive, "kept_because": hold,
                    }, ensure_ascii=False) + "\n")
            print(f"[{cat:9} {conf:.2f}{' archived' if archive else ''}{' KEPT: '+hold if hold else ''}] {c['subject'][:70]} | {c['from'][:40]}")

    if not a.dry_run:
        STATE.write_text(json.dumps(sorted(seen)))
    M.logout()


if __name__ == "__main__":
    sys.exit(main())
