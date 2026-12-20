#!/usr/bin/env python3
"""Print Metricool createScheduledPost payloads for klaar voorraad items with a 'planned' slot
and no 'planner' yet. One line per call: {"nr", "kind", "date", "info"}.
kind 'main' = tiktok + youtube short, kind 'ig' = instagram reel (separate, per socials-automatisering.md).
Usage: metricool_voorraad.py voorraad.json [nr ...]
"""
import json, subprocess, sys

REPO = "novelgrooves/novelgrooves-media"


def raw_url(path):
    h = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", path], text=True).strip()
    if not h:
        raise SystemExit(f"not committed: {path}")
    return f"https://raw.githubusercontent.com/{REPO}/{h}/{path}"


def main():
    d = json.load(open(sys.argv[1]))
    only = {int(x) for x in sys.argv[2:]}
    for it in sorted(d["items"], key=lambda x: x.get("planned", "")):
        if it["status"] != "klaar" or not it.get("planned") or it.get("planner"):
            continue
        if only and it["nr"] not in only:
            continue
        url = raw_url(it["file"])
        date = it["planned"] + ":00"
        cat = it.get("yt_category") or ("COMEDY" if it["format"] == "meme" else "MUSIC")
        pub = {"dateTime": date, "timezone": "Europe/Amsterdam"}
        main_info = {
            "autoPublish": True, "draft": False, "descendants": [], "firstCommentText": "",
            "media": [url], "providers": [{"network": "tiktok"}, {"network": "youtube"}],
            "publicationDate": pub, "shortener": False, "text": it["caption"],
            "tiktokData": {"privacyOption": "PUBLIC_TO_EVERYONE", "title": it["tiktok_title"], "isAigc": True},
            "youtubeData": {"title": it["yt_title"], "type": "short", "privacy": "public",
                             "tags": it.get("yt_tags", []), "category": cat, "madeForKids": False,
                             "isAiGeneratedContent": True},
        }
        ig_info = {
            "autoPublish": True, "draft": False, "descendants": [], "firstCommentText": "",
            "media": [url], "providers": [{"network": "instagram"}],
            "publicationDate": pub, "shortener": False, "text": it["caption"],
            "instagramData": {"type": "REEL", "showReelOnFeed": True, "isAiGenerated": True},
        }
        for kind, info in (("main", main_info), ("ig", ig_info)):
            print(json.dumps({"nr": it["nr"], "kind": kind, "date": date + "+01:00",
                              "info": json.dumps(info, ensure_ascii=False)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
