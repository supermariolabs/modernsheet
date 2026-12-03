"""Delete the error reports older than 12 months, as the privacy policy says (SPEC §8.2c): python tools/report_worker/purge.py
[--days N] [--repo OWNER/NAME]. It lists them and asks before deleting; issues are deleted for good (closing one keeps its
text). It uses the `gh` command and its login: the Worker's own token cannot delete. Standard library only."""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timedelta, timezone

REPO = "supermariolabs/modernsheet-feedback"


def expired(issues: list[dict], days: int, now: datetime | None = None) -> list[dict]:
    limit = (now or datetime.now(timezone.utc)) - timedelta(days=days)
    return [i for i in issues if datetime.fromisoformat(i["createdAt"].replace("Z", "+00:00")) < limit]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--repo", default=REPO)
    args = ap.parse_args()
    out = subprocess.run(["gh", "issue", "list", "-R", args.repo, "--state", "all", "--limit", "10000",
                          "--json", "number,title,createdAt"], check=True, capture_output=True, text=True).stdout
    old = expired(json.loads(out), args.days)
    if not old:
        print(f"No report older than {args.days} days")
        return
    for i in old:
        print(f"#{i['number']}  {i['createdAt'][:10]}  {i['title']}")
    if input(f"Delete these {len(old)} reports for good? Type DELETE: ") != "DELETE":
        print("Nothing deleted")
        return
    for i in old:
        subprocess.run(["gh", "issue", "delete", str(i["number"]), "-R", args.repo, "--yes"], check=True)


if __name__ == "__main__":
    main()
