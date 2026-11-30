import os, json, re, hashlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

FB_TOKEN = os.getenv("FB_TOKEN")
FB_PAGE_ID = os.getenv("FB_PAGE_ID") or "1293090263895541"
POSTED_FILE = "posted_news.json"
EAT = timezone(timedelta(hours=3))

# === ALL SOURCES IN THE WORLD ===
SOURCES = [
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("Sky Sports", "https://www.skysports.com/rss/12040"),
    ("Goal.com", "https://www.goal.com/en/feeds/news?fmt=rss"),
    ("ESPN", "https://www.espn.com/espn/rss/soccer/news"),
    ("The Guardian", "https://www.theguardian.com/football/rss"),
    ("Reuters", "https://www.reuters.com/rssFeed/sports"),
    ("Diario Sport", "https://news.google.com/rss/search?q=site:sport.es+football&hl=en&gl=ES&ceid=ES:en"),
    ("Marca", "https://news.google.com/rss/search?q=site:marca.com+football&hl=en&gl=ES&ceid=ES:en"),
    ("AS", "https://news.google.com/rss/search?q=site:as.com+football&hl=en&gl=ES&ceid=ES:en"),
    ("Mundo Deportivo", "https://news.google.com/rss/search?q=site:mundodeportivo.com+football&hl=en&gl=ES&ceid=ES:en"),
    ("Fabrizio Romano", "https://news.google.com/rss/search?q=Fabrizio+Romano+football&hl=en&gl=GB&ceid=GB:en"),
    ("Transfer Rumours", "https://news.google.com/rss/search?q=football+transfer+rumour+linked&hl=en&gl=GB&ceid=GB:en"),
    ("Transfer News", "https://news.google.com/rss/search?q=football+transfer+Here+we+go&hl=en&gl=GB&ceid=GB:en"),
    ("Football News", "https://news.google.com/rss/search?q=football+news&hl=en&gl=GB&ceid=GB:en"),
    ("Premier League", "https://news.google.com/rss/search?q=Premier+League+news&hl=en&gl=GB&ceid=GB:en"),
    ("LaLiga", "https://news.google.com/rss/search?q=LaLiga+news&hl=en&gl=GB&ceid=GB:en"),
    ("Serie A", "https://news.google.com/rss/search?q=Serie+A+news&hl=en&gl=GB&ceid=GB:en"),
    ("Bundesliga", "https://news.google.com/rss/search?q=Bundesliga+news&hl=en&gl=GB&ceid=GB:en"),
    ("Champions League", "https://news.google.com/rss/search?q=Champions+League+news&hl=en&gl=GB&ceid=GB:en"),
    ("Injury News", "https://news.google.com/rss/search?q=football+injury+out+weeks&hl=en&gl=GB&ceid=GB:en"),
    ("Saudi Pro League", "https://news.google.com/rss/search?q=Saudi+Pro+League+news&hl=en&gl=GB&ceid=GB:en"),
]

FOOTBALL_KEYWORDS = ["football","soccer","premier league","laliga","serie a","bundesliga","ligue 1","champions league","europa","transfer","here we go","manchester","arsenal","chelsea","liverpool","real madrid","barcelona","psg","bayern","juventus","inter","milan","ronaldo","messi","mbappe","haaland","goal","manager","signs","deal","contract","injury","squad","rumour","rumor","de jong","frenkie"]
BLOCK_WORDS = ["betting odds","casino","crypto","giveaway","win iphone","porn","bet365 promo"]

def load_posted():
    try:
        with open(POSTED_FILE) as f: return set(json.load(f))
    except: return set()
def save_posted(s):
    with open(POSTED_FILE,"w") as f: json.dump(list(s)[-2000:], f)

def fb_post_and_comment(msg, link, source_name):
    try:
        data = f"message={urllib.parse.quote(msg)}&access_token={FB_TOKEN}".encode()
        req = urllib.request.Request(f"https://graph.facebook.com/v20.0/{FB_PAGE_ID}/feed", data=data, method="POST")
        with urllib.request.urlopen(req, timeout=20) as r:
            post_id = json.loads(r.read()).get("id")
            if not post_id: return False
        comment_msg = f"🔗 Link in first comment 👇\n{link}\n\nSource: {source_name}"
        data2 = f"message={urllib.parse.quote(comment_msg)}&access_token={FB_TOKEN}".encode()
        req2 = urllib.request.Request(f"https://graph.facebook.com/v20.0/{post_id}/comments", data=data2, method="POST")
        with urllib.request.urlopen(req2, timeout=20) as r2: print(f"Comment {r2.status}")
        return True
    except Exception as e:
        print(f"FB Error: {e}"); return False

def clean_title(t):
    t = re.sub(r'\s+', ' ', str(t)).strip()
    # Clean Google News junk like " - BBC" at end, clean "Here we go! ..."
    t = re.sub(r'\s*-\s*(BBC|Sky Sports|Goal|ESPN|Marca|AS|Sport).*$', '', t, flags=re.I)
    # Make first letter capital, ensure ends with .
    if t and not t.endswith(('.', '!', '?')): t += '.'
    return t

def is_football(title, desc):
    text = (title + " " + desc).lower()
    if any(b in text for b in BLOCK_WORDS): return False
    return any(k in text for k in FOOTBALL_KEYWORDS)

def get_emoji(title):
    t = title.lower()
    if any(k in t for k in ["here we go","confirmed","official","done deal","deal agreed","signs","joins"]): return "🚩"
    if any(k in t for k in ["rumour","rumor","linked","interested","monitoring","could join","might join","eyeing","in talks","wants to sign"]): return "👀"
    if any(k in t for k in ["injury","injured","out for","out ","ruled out","sidelined"]): return "🚩"
    if any(k in t for k in ["sacked","fired","manager"]): return "🚩"
    return "🟢"

def main():
    print(f"=== NEWS V3 CLEAN {datetime.now(EAT)} ===")
    posted = load_posted(); new_count=0
    for source_name, url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r: data=r.read()
            root = ET.fromstring(data); items=[]
            for item in root.iter():
                if item.tag.endswith('item') or item.tag.endswith('entry'):
                    title=""; link=""; desc=""
                    for child in item:
                        if child.tag.endswith('title'): title=child.text or ""
                        if child.tag.endswith('link'): link=child.text or child.get('href') or ""
                        if child.tag.endswith('description') or child.tag.endswith('summary'): desc=child.text or ""
                    if title and link: items.append({"title":clean_title(title),"link":link.strip(),"desc":desc[:300]})
        except Exception as e:
            print(f"RSS Fail {source_name}: {e}"); continue
        for it in items[:3]:
            if not is_football(it["title"], it["desc"]): continue
            uid = hashlib.md5((it["title"].lower()+it["link"]).encode()).hexdigest()
            if uid in posted: continue
            emoji = get_emoji(it["title"])
            # CLEAN FORMAT - Like your example, no heading, no BREAKING in all
            msg = f"""🟢 {emoji} {it["title"]}

Source: {source_name}"""
            if fb_post_and_comment(msg, it["link"], source_name):
                posted.add(uid); new_count+=1
                print(f"POSTED: {msg}")
                if new_count>=2:
                    save_posted(posted); return
    save_posted(posted)
    print(f"DONE - {new_count}")

if __name__=="__main__": main()
