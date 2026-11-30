import os, json, re, hashlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

FB_TOKEN = os.getenv("FB_TOKEN")
FB_PAGE_ID = os.getenv("FB_PAGE_ID") or "1293090263895541"
POSTED_FILE = "posted_news.json"
EAT = timezone(timedelta(hours=3))

SOURCES = [
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("Sky Sports", "https://www.skysports.com/rss/12040"),
    ("Goal.com", "https://www.goal.com/en/feeds/news?fmt=rss"),
    ("ESPN Football", "https://www.espn.com/espn/rss/soccer/news"),
    ("The Guardian Football", "https://www.theguardian.com/football/rss"),
    ("Reuters Sports", "https://www.reuters.com/rssFeed/sports"),
    ("Fabrizio Romano", "https://news.google.com/rss/search?q=Fabrizio+Romano+transfer+football&hl=en&gl=GB&ceid=GB:en"),
    ("Transfer Rumours", "https://news.google.com/rss/search?q=football+transfer+rumour+linked+interested&hl=en&gl=GB&ceid=GB:en"),
    ("Transfer News", "https://news.google.com/rss/search?q=football+transfer+news+Here+we+go&hl=en&gl=GB&ceid=GB:en"),
    ("Football News", "https://news.google.com/rss/search?q=football+news&hl=en&gl=GB&ceid=GB:en"),
    ("Premier League", "https://news.google.com/rss/search?q=Premier+League+news&hl=en&gl=GB&ceid=GB:en"),
    ("Champions League", "https://news.google.com/rss/search?q=Champions+League+news&hl=en&gl=GB&ceid=GB:en"),
]

FOOTBALL_KEYWORDS = ["football","soccer","premier league","laliga","serie a","bundesliga","ligue 1","champions league","europa","transfer","here we go","manchester","arsenal","chelsea","liverpool","real madrid","barcelona","psg","bayern","juventus","inter","milan","ronaldo","messi","mbappe","haaland","goal","manager","signs","deal","contract","injury","squad","rumour","rumor"]
BLOCK_WORDS = ["betting odds","casino","crypto","giveaway","win iphone","porn","bet365 promo"]

def load_posted():
    try:
        with open(POSTED_FILE) as f: return set(json.load(f))
    except: return set()

def save_posted(s):
    with open(POSTED_FILE,"w") as f: json.dump(list(s)[-2000:], f)

def fb_post_and_comment(msg, link, source_name):
    # 1. Post TEXT ONLY - NO LINK in post
    try:
        data = f"message={urllib.parse.quote(msg)}&access_token={FB_TOKEN}".encode()
        req = urllib.request.Request(f"https://graph.facebook.com/v20.0/{FB_PAGE_ID}/feed", data=data, method="POST")
        with urllib.request.urlopen(req, timeout=20) as r:
            res = json.loads(r.read())
            post_id = res.get("id")
            print(f"Posted: {post_id}")
            if not post_id: return False
        # 2. Post LINK in FIRST COMMENT
        comment_msg = f"🔗 Read full story here 👇\n{link}\n\nSource: {source_name}"
        data2 = f"message={urllib.parse.quote(comment_msg)}&access_token={FB_TOKEN}".encode()
        req2 = urllib.request.Request(f"https://graph.facebook.com/v20.0/{post_id}/comments", data=data2, method="POST")
        with urllib.request.urlopen(req2, timeout=20) as r2:
            print(f"Comment {r2.status} - Link in first comment DONE")
        return True
    except Exception as e:
        print(f"FB Error: {e}")
        return False

def clean_title(t): return re.sub(r'\s+', ' ', str(t)).strip()

def is_football(title, desc):
    text = (title + " " + desc).lower()
    if any(b in text for b in BLOCK_WORDS): return False
    return any(k in text for k in FOOTBALL_KEYWORDS)

def classify(title):
    t = title.lower()
    # BREAKING - Only for real confirmed / official
    if any(k in t for k in ["here we go","confirmed","official","done deal","breaking","deal agreed","signs for","joins","completed"]):
        return "BREAKING", "🚨 BREAKING NEWS 🚨", "Confirmed! Drop your reaction 👇"
    # RUMOUR - For unconfirmed
    if any(k in t for k in ["rumour","rumor","linked","interested","monitoring","target","could join","might join","wants to sign","considering","eyeing","in talks","negotiations","offer","bid"]):
        return "RUMOUR", "👀 TRANSFER RUMOUR 👀", "Real or fake rumour? YES or NO 👇"
    # NORMAL NEWS
    return "NEWS", "📰 FOOTBALL NEWS 📰", "What do you think? 👇"

def fetch_rss(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 UnfilteredScoresBot/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = r.read()
        root = ET.fromstring(data)
        items = []
        for item in root.iter():
            if item.tag.endswith('item') or item.tag.endswith('entry'):
                title=""; link=""; desc=""
                for child in item:
                    if child.tag.endswith('title'): title = child.text or ""
                    if child.tag.endswith('link'): link = child.text or child.get('href') or ""
                    if child.tag.endswith('description') or child.tag.endswith('summary'): desc = child.text or ""
                if title and link: items.append({"title": clean_title(title), "link": link.strip(), "desc": desc[:300]})
        return items
    except Exception as e:
        print(f"RSS Fail {url}: {e}")
        return []

def main():
    print(f"=== NEWS V2 START {datetime.now(EAT)} ===")
    posted = load_posted()
    new_count = 0
    for source_name, url in SOURCES:
        items = fetch_rss(url)
        print(f"{source_name}: {len(items)}")
        for it in items[:3]:
            title = it["title"]
            if not is_football(title, it["desc"]): continue
            uid = hashlib.md5((title.lower() + it["link"]).encode()).hexdigest()
            if uid in posted: continue
            cat, header, cta = classify(title)
            # NO LINK in post - link goes in first comment
            msg = f"""{header}

📰 {title}

🏷️ {cat} | Source: {source_name}

{cta}

#FootballNews #UnfilteredScores #Transfers #Football #Soccer #FYP #Viral #FollowForMore

Follow @Unfiltered Scores 🔔 Turn ON notifications - You will miss BOOM if you don't!

🔗 Link in first comment 👇"""
            if fb_post_and_comment(msg, it["link"], source_name):
                posted.add(uid)
                new_count += 1
                print(f"POSTED [{cat}]: {title}")
                if new_count >= 2:
                    save_posted(posted)
                    print("Limit 2 per run reached")
                    return
    save_posted(posted)
    print(f"NEWS V2 DONE - Posted {new_count}")

if __name__ == "__main__":
    main()
