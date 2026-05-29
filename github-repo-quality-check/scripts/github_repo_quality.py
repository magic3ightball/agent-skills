#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request


API = "https://api.github.com"


def ssl_context():
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


CTX = ssl_context()


def fetch_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "codex-github-repo-quality-check",
        },
    )
    with urllib.request.urlopen(req, timeout=30, context=CTX) as res:
        return json.loads(res.read().decode("utf-8"))


def parse_repo(value):
    value = value.strip()
    match = re.search(r"github\.com[:/]([^/\s]+)/([^/\s#?]+)", value)
    if match:
        return f"{match.group(1)}/{match.group(2).removesuffix('.git')}"
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", value):
        return value
    raise SystemExit(f"Could not parse repo: {value}")


def days_since(iso_ts):
    if not iso_ts:
        return None
    then = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    return (now - then).days


def issue_stats(repo):
    issues = fetch_json(f"{API}/repos/{repo}/issues?state=open&per_page=100")
    plain = [item for item in issues if "pull_request" not in item]
    comments = [int(item.get("comments", 0)) for item in plain]
    return {
        "open_issues_sample": len(plain),
        "open_issue_comments": sum(comments),
        "commented_open_issues": sum(1 for count in comments if count > 0),
        "max_open_issue_comments": max(comments) if comments else 0,
    }


def recent_commits(repo):
    commits = fetch_json(f"{API}/repos/{repo}/commits?per_page=5")
    dates = []
    for item in commits:
        commit = item.get("commit", {})
        date = commit.get("committer", {}).get("date") or commit.get("author", {}).get("date")
        if date:
            dates.append(date)
    return dates


def looks_like_curated_list(repo):
    name = (repo.get("name") or "").lower()
    full_name = (repo.get("full_name") or "").lower()
    description = (repo.get("description") or "").lower()
    list_markers = ("awesome", "list", "curated", "collection")
    automation_markers = ("digest", "radar", "newsletter", "brief", "news", "agent", "automation")
    if name.startswith("awesome") or "/awesome" in full_name:
        return not any(marker in description for marker in automation_markers)
    return "curated list" in description and not any(marker in description for marker in automation_markers)


def looks_topic_relevant(repo, query):
    query = (query or "").lower()
    if not any(term in query for term in ("news", "digest", "newsletter", "radar", "brief")):
        return True
    haystack = " ".join(
        [
            repo.get("name") or "",
            repo.get("full_name") or "",
            repo.get("description") or "",
        ]
    ).lower()
    if not any(term in haystack for term in ("news", "digest", "newsletter", "radar", "brief", "newspaper", "feed")):
        return False
    if any(term in query for term in ("ai", "llm", "agent", "gpt", "claude")):
        return bool(re.search(r"(^|[^a-z0-9])(ai|llm|agent|gpt|claude|openclaw)([^a-z0-9]|$)|artificial intelligence", haystack))
    return True


def search_alternatives(query, limit, include_lists):
    if not query:
        return []
    encoded = urllib.parse.quote(f"{query} in:name,description,readme")
    data = fetch_json(f"{API}/search/repositories?q={encoded}&sort=stars&order=desc&per_page={limit}")
    items = data.get("items", [])
    if include_lists:
        return [item for item in items if looks_topic_relevant(item, query)]
    return [item for item in items if not looks_like_curated_list(item) and looks_topic_relevant(item, query)]


def fmt_num(value):
    return f"{value:,}" if isinstance(value, int) else str(value)


def verdict(meta, stats, alternatives):
    stars = meta.get("stargazers_count", 0)
    pushed_days = days_since(meta.get("pushed_at"))
    comment_total = stats.get("open_issue_comments", 0)
    better = [repo for repo in alternatives if repo.get("full_name") != meta.get("full_name") and repo.get("stargazers_count", 0) > stars]
    if meta.get("archived") or pushed_days is not None and pushed_days > 365:
        return "Risky base"
    if stars < 1000 or comment_total <= 1:
        return "Usable but niche" if not better else "Usable, but compare alternatives first"
    return "Strong candidate"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", help="GitHub URL or owner/name")
    parser.add_argument("--alternatives", help="GitHub search query for alternatives")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--include-lists", action="store_true", help="Do not filter curated awesome-list repositories.")
    args = parser.parse_args()

    repo = parse_repo(args.repo)
    meta = fetch_json(f"{API}/repos/{repo}")
    stats = issue_stats(repo)
    commits = recent_commits(repo)
    alternatives = search_alternatives(args.alternatives, args.limit, args.include_lists)
    result = verdict(meta, stats, alternatives)

    print(f"# GitHub Repo Quality Check: {repo}")
    print()
    print(f"Verdict: {result}")
    print()
    print("## Repository Signals")
    print()
    print(f"- Stars: {fmt_num(meta.get('stargazers_count'))}")
    print(f"- Forks: {fmt_num(meta.get('forks_count'))}")
    print(f"- Watchers: {fmt_num(meta.get('subscribers_count'))}")
    print(f"- Open issues plus PRs: {fmt_num(meta.get('open_issues_count'))}")
    print(f"- Archived: {meta.get('archived')}")
    print(f"- Created: {meta.get('created_at')}")
    print(f"- Last pushed: {meta.get('pushed_at')} ({days_since(meta.get('pushed_at'))} days ago)")
    print(f"- Description: {meta.get('description') or ''}")
    print(f"- URL: {meta.get('html_url')}")
    print()
    print("## Community Response")
    print()
    print(f"- Open issues sampled: {stats['open_issues_sample']}")
    print(f"- Total comments on open issues: {stats['open_issue_comments']}")
    print(f"- Open issues with comments: {stats['commented_open_issues']}")
    print(f"- Max comments on one open issue: {stats['max_open_issue_comments']}")
    print()
    if commits:
        print("## Recent Commits")
        print()
        for date in commits:
            print(f"- {date}")
        print()
    if alternatives:
        print("## Alternative Candidates")
        print()
        for item in alternatives:
            if item.get("full_name") == meta.get("full_name"):
                continue
            print(
                f"- {item.get('full_name')}: {fmt_num(item.get('stargazers_count'))} stars, "
                f"{fmt_num(item.get('forks_count'))} forks, pushed {item.get('pushed_at')}, "
                f"{item.get('html_url')}"
            )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"quality check failed: {exc}", file=sys.stderr)
        sys.exit(1)
