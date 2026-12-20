"""Recover missed private report refreshes without invoking the publisher."""
import json
import os
import subprocess
from datetime import datetime


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()


def reconcile(repo):
    stamp = gh("api", f"repos/{repo}/branches/publishing-state",
               "--jq", ".commit.commit.committer.date")
    changed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    runs = json.loads(gh("run", "list", "-R", repo, "-w", "dashboard.yml",
                         "-b", "main", "-L", "20", "--json", "createdAt,status,conclusion"))
    for run in runs:
        # A report started before the receipt may have loaded the previous state.
        if datetime.fromisoformat(run["createdAt"].replace("Z", "+00:00")) <= changed:
            continue
        if run["status"] != "completed" or run["conclusion"] == "success":
            print("ReelScope refresh already requested or completed.")
            return
    gh("workflow", "run", "dashboard.yml", "--ref", "main", "-R", repo)
    print("Requested ReelScope refresh for updated publishing state.")


if __name__ == "__main__":
    reconcile(os.environ["GITHUB_REPOSITORY"])
