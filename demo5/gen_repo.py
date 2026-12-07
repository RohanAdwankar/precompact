"""Writes the code base the agents migrate: demo5/repo_src (original files) and demo5/files.json (their order). Pure arithmetic, no randomness.
usage: python3 demo5/gen_repo.py"""
import json, os, shutil
here = os.path.dirname(os.path.abspath(__file__)); out = f"{here}/repo_src"
shutil.rmtree(out, ignore_errors=True)
PKGS = {"billing": ["invoice", "refund", "ledger", "payout", "tax", "subscription", "coupon", "dispute", "receipt", "pricing", "proration", "credit"],
        "accounts": ["signup", "login", "profile", "settings", "avatar", "session", "recovery", "consent", "export", "delete", "merge", "badge"],
        "search": ["index", "ranking", "query", "suggest", "filters", "facets", "synonyms", "history", "snippets", "analytics", "cache", "reindex"],
        "notify": ["email", "sms", "push", "digest", "templates", "preferences", "unsubscribe", "quiet_hours", "batching", "retry", "audit", "channels"],
        "reports": ["daily", "weekly", "revenue", "churn", "cohorts", "funnel", "export_csv", "scheduler", "dashboards", "alerts", "exports", "quotas"],
        "support": ["tickets", "macros", "routing", "sla", "escalation", "tags", "feedback", "chat", "canned", "reopen", "merge_tickets", "csat"],
        "admin": ["roles", "audit_log", "impersonate", "flags", "limits", "bans", "bulk_edit", "invites", "teams", "webhooks", "api_keys", "tokens"],
        "orders": ["cart", "checkout", "shipping", "returns", "fulfilment", "inventory", "backorder", "gift", "tracking", "address", "rates", "holds"],
        "integrations": ["slack", "stripe", "zendesk", "segment", "hubspot", "github", "jira", "okta", "twilio", "mailgun", "s3_sync", "calendar"],
        "core_jobs": ["cleanup", "backfill", "rollup", "sweeper", "digest_job", "reaper", "migrate_ids", "warm_cache", "snapshot", "rotate", "compact_logs", "healthcheck"]}
files = ["core/users.py"]
os.makedirs(f"{out}/core", exist_ok=True)
open(f"{out}/core/users.py", "w").write('''"""User lookup shared by every service."""
from core.db import connection


def get_user_record(user_id, include_deleted=False):
    """Return the stored record for a user, or None.

    Deleted users are only returned when include_deleted is true.
    """
    row = connection().fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))
    if row is None:
        return None
    if row["deleted_at"] is not None and not include_deleted:
        return None
    return dict(row)


def get_user_records(user_ids):
    return [get_user_record(user_id) for user_id in user_ids]
''')
CALLS = ["user = get_user_record(user_id)", "owner = get_user_record(record.owner_id, include_deleted=False)", "profiles = [get_user_record(uid) for uid in user_ids]",
         "log.info('loaded %s', get_user_record(user_id)['email'])", "actor = get_user_record(request.actor_id)", "target = get_user_record(payload['target_id'], include_deleted=True)"]
n = 0
for p, mods in PKGS.items():
    os.makedirs(f"{out}/{p}", exist_ok=True)
    for m in mods:
        n += 1; cls = "".join(w.capitalize() for w in m.split("_")); label = m.replace("_", " ")
        c = [CALLS[(n + k) % len(CALLS)] for k in range(3)]
        lines = [f'"""{p.replace("_", " ").capitalize()}: {label}."""', "import logging", "from dataclasses import dataclass", "", "from core.users import get_user_record", "", "log = logging.getLogger(__name__)", "",
                f"RETRY_LIMIT = {2 + n % 4}", f"PAGE_SIZE = {20 + (n % 5) * 10}", "", "", "@dataclass", f"class {cls}Request:", "    user_id: int", "    reason: str = ''", f"    attempts: int = {n % 3}", "", "",
                f"class {cls}Service:", f'    """Handles {label} for one account."""', "", "    def __init__(self, store, clock):", "        self.store = store", "        self.clock = clock", "",
                "    def prepare(self, request, record=None, user_ids=(), payload=None):", f'        """Collect what is needed to {label.split()[0]}."""']
        for k in range(3):
            if " = " in c[k]: lines += [f"        {c[k]}", f"        if not {c[k].split(' = ')[0]}:", f"            log.warning('{m}: missing account for request %s', request)", "            return None"]
            else: lines += [f"        {c[k]}"]
        lines += ["        return {'user': user, 'attempts': request.attempts}" if "user = " in c[0] else "        return {'attempts': request.attempts}", "", "    def run(self, request):", "        prepared = self.prepare(request)", "        if prepared is None:", "            return False",
                  "        for attempt in range(RETRY_LIMIT):", f"            ok = self.store.apply('{p}.{m}', prepared, attempt)", "            if ok:", f"                log.info('{m} done after %d attempts', attempt + 1)", "                return True", "            self.clock.sleep(2 ** attempt)", "        return False", "",
                  f"    def summary(self, request):", f'        """One line for the {label} audit trail."""', "        who = get_user_record(request.user_id)", "        name = who['name'] if who else 'unknown'", f"        return f'{{name}} {label} reason={{request.reason or \"none\"}}'", "",
                  f"    def page(self, items, number):", "        start = number * PAGE_SIZE", "        return items[start:start + PAGE_SIZE]", "", "", f"def build(store, clock):", f"    return {cls}Service(store, clock)", ""]
        path = f"{p}/{m}.py"; open(f"{out}/{path}", "w").write("\n".join(lines)); files.append(path)
json.dump(files, open(f"{here}/files.json", "w"))
tot = sum(len(open(f"{out}/{f}").read().split("\n")) for f in files); print(len(files), "files,", tot, "lines")
