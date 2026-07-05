import base64
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests
from utils.parser import Parser

sys.dont_write_bytecode = True

class OtakuDesu:
    def __init__(self) -> None:
        self.base_url = "https://otakudesu.blog"
        self.api_url = f"{self.base_url}/wp-admin/admin-ajax.php"
        self._nonce: str | None = None

    def _ensure_nonce(self):
        """Fetch WP AJAX nonce if not cached."""
        if self._nonce:
            return self._nonce
        r = requests.post(self.api_url, data={"action": "aa1208d27f29ca340c92c66d1926f13f"})
        r.raise_for_status()
        self._nonce = r.json().get("data")
        return self._nonce

    def _call_stream_ajax(self, payload: dict) -> str:
        """Call the WP AJAX endpoint to resolve a streaming URL."""
        nonce = self._ensure_nonce()
        data = {**payload, "nonce": nonce, "action": "2a3505c93b0035d3f455df82bf976b84"}
        r = requests.post(self.api_url, data=data)
        r.raise_for_status()
        raw = r.json().get("data", "")
        # response is base64-encoded HTML
        return base64.b64decode(raw).decode() if raw else ""

    def _homepage(self):
        r = requests.get(self.base_url)
        r.raise_for_status()
        return r

    def search(self, query: str):
        query = query.replace(" ", "+")
        r = requests.get(f"{self.base_url}/?s={query}&post_type=anime")
        r.raise_for_status()

        p = Parser.from_string(r.text)
        lis = p.find_all('//div[contains(@class,"venutama")]//ul[contains(@class,"chivsrc")]/li')
        if not lis:
            return []
        items = []
        for li in lis:
            a = li.cssselect("h2 a")
            if a:
                items.append({"href": a[0].get("href"), "content": (a[0].text_content() or "").strip()})
        items.sort(key=lambda x: x["content"])
        return items

    def get_episodes(self, anime_page_url: str, sort_by: str = "episode"):
            """sort_by = 'date' (newest first), 'episode' (episode number ascending)"""
            r = requests.get(anime_page_url)
            r.raise_for_status()

            p = Parser.from_string(r.text)
            lis = p.find_all('//div[contains(@class,"episodelist")]//ul/li')
            if not lis:
                return []
            items = []
            for li in lis:
                a = li.cssselect("span a")
                if not a:
                    continue
                href = a[0].get("href")
                content = (a[0].text_content() or "").strip()
                date_spans = li.cssselect("span.zeebr")
                date = (date_spans[0].text_content() or "").strip() if date_spans else ""
                items.append({"href": href, "content": content, "date": date})

            months = {
                "Januari":"01", "Februari":"02", "Maret":"03", "April":"04",
                "Mei":"05", "Juni":"06", "Juli":"07", "Agustus":"08",
                "September":"09", "Oktober":"10", "November":"11", "Desember":"12",
            }

            def _parse_date(d: str) -> int:
                m = re.match(r"(\d+)\s+([A-Za-z]+),?\s*(\d{4})", d)
                if m:
                    mon_num = months.get(m.group(2), "99")
                    return int(f"{m.group(3)}{mon_num}{int(m.group(1)):02d}")
                return 99999999

            def _ep_num(item) -> int:
                ep = re.search(r"Episode (\d+) Subu", item["content"])
                return int(ep.group(1)) if ep else 999

            if sort_by == "episode":
                items.sort(key=_ep_num)
            else:  # date - newest first, then episode asc
                items.sort(key=lambda x: (-_parse_date(x["date"]), _ep_num(x)))
            return items

    def get_episode_sources(self, episode_page_url: str, src_type: str = "streaming") -> list[dict]:
        r = requests.get(episode_page_url)
        r.raise_for_status()
        p = Parser.from_string(r.text)

        def _extract_by_type(p, src_type: str) -> list[dict]:
            if src_type == "streaming":
                items = []
                uls = p.find_all('//div[contains(@class,"mirrorstream")]//ul')
                for ul in uls:
                    # extract resolution from ul class e.g. "m360p" → "360p"
                    res = ""
                    cls = ul.get("class", "")
                    m = re.search(r"m(\d+p)", cls)
                    if m:
                        res = m.group(1)
                    if not res:
                        res = (ul.text_content() or "").strip().split("\n")[0].strip()

                    for a in ul.cssselect("li a"):
                        data_b64 = a.get("data-content") or a.get("data")
                        if not data_b64:
                            continue
                        provider = (a.text_content() or "").strip()
                        try:
                            payload = json.loads(base64.b64decode(data_b64).decode())
                        except Exception:
                            continue
                        # call ajax → get embed HTML → extract iframe src
                        embed_html = self._call_stream_ajax(payload)
                        iframe_src = ""
                        if embed_html:
                            ep = Parser.from_string(embed_html)
                            iframe = ep.find("//iframe")
                            if iframe is not None:
                                iframe_src = iframe.get("src", "")
                        items.append({
                            "resolution": res,
                            "provider": provider,
                            "embed_html": embed_html,
                            "iframe_src": iframe_src,
                        })
                return items

            else:
                items = []
                uls = p.find_all('//div[contains(@class,"download")]//ul')
                for ul in uls:
                    for li in ul.cssselect("li"):
                        strong = li.cssselect("strong")
                        res = (strong[0].text_content() or "").strip() if strong else ""
                        size_el = li.cssselect("i")
                        size = (size_el[0].text_content() or "").strip() if size_el else ""
                        for a in li.cssselect("a"):
                            items.append({
                                "resolution": res,
                                "provider": (a.text_content() or "").strip(),
                                "href": a.get("href", ""),
                                "size": size,
                            })
                return items

        if src_type == "all":
            combine = {
                "streaming": _extract_by_type(p, "streaming"),
                "download": _extract_by_type(p, "download")
            }

            return combine
        else:
            return _extract_by_type(p, src_type)
