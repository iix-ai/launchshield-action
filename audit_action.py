"""LaunchShield GitHub Action runner (pure Python stdlib, zero dependencies)."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

SECRET_CHECK_IDS = {"SEC-ENV", "SEC-GIT", "SEC-SECRETS", "SEC-KEYS", "SEC-01", "SEC-02"}


def _write_output(pairs: dict[str, str]) -> None:
    out_path = os.environ.get("GITHUB_OUTPUT")
    if not out_path:
        return
    with open(out_path, "a", encoding="utf-8") as fh:
        for k, v in pairs.items():
            fh.write(f"{k}={v}\n")


def _write_summary(lines: list[str]) -> None:
    sum_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not sum_path:
        return
    with open(sum_path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    target_url = os.environ.get("LS_URL", "").strip()
    if not target_url:
        print("::error::Input 'url' is required.")
        return 1

    min_score = int(os.environ.get("LS_MIN_SCORE", "70") or "70")
    fail_on_secrets = os.environ.get("LS_FAIL_ON_SECRETS", "true").strip().lower() not in {"false", "0", "no"}
    api_base = os.environ.get("LS_API_BASE", "https://audit.ii-x.com").rstrip("/")

    endpoint = f"{api_base}/api/v1/audit"
    payload = json.dumps({"url": target_url}).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "LaunchShield-GitHub-Action/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:400]
        print(f"::error::LaunchShield API returned HTTP {exc.code}: {body}")
        return 1
    except Exception as exc:
        print(f"::error::LaunchShield API request failed: {exc}")
        return 1

    score = int(data.get("score", 0))
    grade = str(data.get("grade", "F"))
    report_id = str(data.get("report_id", ""))
    report_url = data.get("report_url") or (f"{api_base}/r/{report_id}" if report_id else api_base)
    if report_url.startswith("/"):
        report_url = f"{api_base}{report_url}"
    checks = data.get("checks") or []

    failed = [c for c in checks if c.get("status") == "FAIL"]
    warned = [c for c in checks if c.get("status") == "WARN"]
    passed = [c for c in checks if c.get("status") == "PASS"]

    _write_output({
        "score": str(score),
        "grade": grade,
        "report_url": report_url,
        "failed_count": str(len(failed)),
    })

    summary = [
        f"## LaunchShield Audit: **{score}/100 (Grade {grade})**",
        "",
        f"- **Target**: `{target_url}`",
        f"- **Checks**: `{len(passed)} PASS` | `{len(warned)} WARN` | `{len(failed)} FAIL`",
        f"- **Full Interactive Report**: {report_url}",
        "",
        "| Check | Category | Status | Detail |",
        "|---|---|---|---|",
    ]
    for c in failed + warned:
        cid = str(c.get("id", "-"))
        cat = str(c.get("category", "-"))
        st = str(c.get("status", "-"))
        title = str(c.get("title", "")).replace("|", "/")
        summary.append(f"| `{cid}` | {cat} | **{st}** | {title} |")
    if not failed and not warned:
        summary.append("| All 25 checks | Security, Billing, EAA, GEO | **PASS** | Ready to launch |")
    summary += [
        "",
        f"> Powered by [LaunchShield]({api_base}) — 25 deterministic pre-launch checks (0 LLMs). Need copy-paste fix snippets or client-ready reports? Unlock directly from your report link.",
    ]
    _write_summary(summary)

    print(f"LaunchShield Score: {score}/100 (Grade {grade}) | PASS={len(passed)} WARN={len(warned)} FAIL={len(failed)}")
    print(f"Report URL: {report_url}")

    secret_fail = False
    for c in failed:
        cid = str(c.get("id", ""))
        title = str(c.get("title", ""))
        if cid in SECRET_CHECK_IDS or any(k in title.lower() for k in (".env", ".git", "secret", "api key", "leak")):
            secret_fail = True
            print(f"::error::Critical secret/exposure check failed: [{cid}] {title}")

    if fail_on_secrets and secret_fail:
        return 1
    if score < min_score:
        print(f"::error::LaunchShield score {score} is below required min-score {min_score}. See {report_url}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
