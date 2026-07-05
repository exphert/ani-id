import base64
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests
from parser import Parser

sys.dont_write_bytecode = True

"""_template_

This is a template for creating a new provider. You can copy this file and rename it to your desired provider name, then implement the necessary methods to interact with the provider's website.
"""
# Unchangable function: search, get_episodes, get_episode_sources

class Template:
    def __init__(self) -> None:
        self.base_url = ""
        self.api_url = f"{self.base_url}"
        self._nonce: str | None = None

    # For Wordpress type sites, you may need to implement a nonce fetcher and an AJAX call handler similar to the other provider.
    def _ensure_nonce(self):
        """Fetch WP AJAX nonce if not cached."""
        if self._nonce:
            return self._nonce
        r = requests.post(self.api_url, data={"action": ""})
        r.raise_for_status()
        self._nonce = r.json().get("data")
        return self._nonce

    # For Wordpress type sites, you may need to implement a nonce fetcher and an AJAX call handler similar to the other provider.
    def _call_stream_ajax(self, payload: dict) -> str:
        """Call the WP AJAX endpoint to resolve a streaming URL."""
        nonce = self._ensure_nonce()
        data = {**payload, "nonce": nonce, "action": ""}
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
        r = requests.get(f"{self.base_url}") # You may need to adjust the search URL based on the provider's search endpoint.
        r.raise_for_status()

        p = Parser.from_string(r.text)
        lis = p.find_all('//div[contains(@class,"")]//ul/li') # You may need to adjust the XPath based on the provider's HTML structure.
        if not lis:
            return []
        items = []
        for li in lis:
            a = li.cssselect("a") # You may need to adjust the CSS selector based on the provider's HTML structure.
            if a:
                items.append({"href": a[0].get("href"), "content": (a[0].text_content() or "").strip()})
        items.sort(key=lambda x: x["content"])
        return items

    def get_episodes(self, anime_page_url: str, sort_by: str = "episode"):
            """sort_by = 'date' (newest first), 'episode' (episode number ascending)"""
            r = requests.get(anime_page_url)
            r.raise_for_status()

            p = Parser.from_string(r.text)
            lis = p.find_all('//div[contains(@class,"")]//ul/li') # You may need to adjust the XPath based on the provider's HTML structure.
            if not lis:
                return []
            items = []
            for li in lis:
                # do something with li to extract episode information, e.g., href, content, date, etc.
                a = li.cssselect("a") or ""
                if a:
                    items.append({"href": a[0].get("href"), "content": a[0].text_content(), "date": a[0].get("date")})
            return items

    def get_episode_sources(self, episode_page_url: str, src_type: str = "streaming"):
        r = requests.get(episode_page_url)
        r.raise_for_status()
        p = Parser.from_string(r.text)

        def _extract_by_type(p, src_type: str) -> list[dict]:
            if src_type == "streaming":
                items = []
                uls = p.find_all('//div[contains(@class,"")]//ul')
                for ul in uls:
                    # do something with ul to extract streaming information, e.g., resolution, provider, embed_html, iframe_src, etc.
                    items.append({
                        "resolution": "some_resolution", # replace with actual extraction logic
                        "provider": "some_provider", # replace with actual extraction logic
                        "embed_html": "some_embed_html", # replace with actual extraction logic
                        "iframe_src": "some_iframe_src", # replace with actual extraction logic
                    })
                return items

            else:
                items = []
                uls = p.find_all('//div[contains(@class,"")]//ul')
                for ul in uls:
                    for li in ul.cssselect("li"):
                        for a in li.cssselect("a"):
                            items.append({
                                "resolution": "some_resolution", # replace with actual extraction logic
                                "provider": "some_provider", # replace with actual extraction logic
                                "href": a.get("href", ""),
                                "size": "some_size", # replace with actual extraction logic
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
