#!/usr/bin/env python3
"""Build stats.json from public GitHub release download counts."""
import json
import os
import time
import urllib.request

OWNER = "soufazri-wq"
NAMES = {
    "salati-kids": "صلاتي",
    "certificate-maker": "صانع الشهادات",
    "maktabati-islamiya": "مكتبتي الإسلامية",
    "prayer-times": "مواقيت الصلاة",
    "mushaf-hifz": "المصحف الشريف + اختبار الحفظ",
    "mushaf-warsh-android": "المصحف الشريف — رواية ورش",
    "mushaf-android": "المصحف الشريف — رواية حفص",
    "mosque-prayer-times-tv": "مواقيت المسجد",
    "wallpapers": "خلفياتي",
    "arabic-levels": "تعلّم العربية بالمستويات",
    "functions-calculator": "حاسبة الدوال",
}
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def get_json(url):
    request = urllib.request.Request(url)
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("X-GitHub-Api-Version", "2022-11-28")
    request.add_header("User-Agent", "Djlal-GitHub-Stats-Feed/1.0")
    if TOKEN:
        request.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    repos = get_json(f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner")
    output_repos = []
    for repo in repos:
        if repo.get("private") or repo.get("fork"):
            continue
        slug = repo["name"]
        releases = get_json(
            f"https://api.github.com/repos/{OWNER}/{slug}/releases?per_page=100")
        total = 0
        latest_tag = ""
        latest_count = 0
        breakdown = []
        for release in releases:
            if release.get("draft"):
                continue
            count = sum(asset.get("download_count", 0)
                        for asset in release.get("assets", []))
            if not release.get("assets"):
                continue
            total += count
            tag = release.get("tag_name", "")
            if not latest_tag:
                latest_tag = tag
                latest_count = count
            breakdown.append({"tag": tag, "downloads": count})
        if breakdown:
            output_repos.append({
                "slug": slug,
                "name": NAMES.get(slug, slug),
                "total": total,
                "latestTag": latest_tag,
                "latestCount": latest_count,
                "releases": breakdown,
            })
    output_repos.sort(key=lambda item: item["total"], reverse=True)
    stats = {
        "generatedAt": int(time.time() * 1000),
        "owner": OWNER,
        "grandTotal": sum(item["total"] for item in output_repos),
        "repos": output_repos,
    }
    # Keep the old timestamp when nothing changed, so the workflow's
    # `git diff` check sees no change and does not commit every 5 minutes.
    try:
        with open("stats.json", encoding="utf-8") as handle:
            previous = json.load(handle)
        if (previous.get("owner") == stats["owner"]
                and previous.get("grandTotal") == stats["grandTotal"]
                and previous.get("repos") == stats["repos"]
                and isinstance(previous.get("generatedAt"), int)):
            stats["generatedAt"] = previous["generatedAt"]
    except (OSError, ValueError):
        pass
    with open("stats.json", "w", encoding="utf-8") as handle:
        json.dump(stats, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("grandTotal", stats["grandTotal"], "repos", len(output_repos))


if __name__ == "__main__":
    main()
