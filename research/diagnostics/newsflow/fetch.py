"""Headlines with time stamps from the public article sitemaps of Cointelegraph (monthly files) and The Block; one request a second, no article bodies."""
import re, sys, time
from pathlib import Path
import pandas as pd, requests
O = Path(__file__).resolve().parents[3] / "data/raw/news_20261224"; S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; research-script)"
def get(u):
    for k in range(5):
        time.sleep(1 + 5 * k)
        try:
            r = S.get(u, timeout=60)
            if r.status_code == 200: return r.text
            print(u, r.status_code, flush=True)
            if r.status_code in (401, 403, 404): return ""
        except requests.RequestException as e: print(u, type(e).__name__, flush=True)
    return ""
idx = {"ct": [u for u in re.findall(r"<loc>([^<]+)", get("https://cointelegraph.com/sitemap.xml")) if re.search(r"articles/20(2[0-6])-", u)], "tb": [u for u in re.findall(r"<loc>([^<]+)", get("https://www.theblock.co/sitemap_tbco_index.xml") or get("https://www.theblock.co/sitemap.xml")) if "post_type_post_" in u]}
for src, us in idx.items():
    rows = []
    for u in us:
        x = get(u); n = 0
        for b in re.findall(r"<url>(.*?)</url>", x, re.S):
            g = lambda t: (re.findall(rf"<{t}>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</{t}>", b, re.S) or [None])[0]; rows.append((g("loc"), g("lastmod"), g("news:publication_date"), g("news:title"), u.split("/")[-1])); n += 1
        print(src, u.split("/")[-1], n, flush=True)
    pd.DataFrame(rows, columns=["url", "lastmod", "published", "title", "file"]).to_parquet(O / f"{src}.parquet"); print(src, "saved", len(rows), flush=True)
