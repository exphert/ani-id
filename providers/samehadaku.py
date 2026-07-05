import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests
from utils.parser import Parser

sys.dont_write_bytecode = True

class Samehadaku:
    def __init__(self) -> None:
        self.base_url = "https://v2.samehadaku.how"
        self._ajax_url = "https://v2.samehadaku.how/wp-admin/admin-ajax.php"

    def _call_player_ajax(self, post: str, nume: str, typ: str) -> str:
        """POST admin-ajax → returns raw iframe HTML."""
        data = {"action": "player_ajax", "post": post, "nume": nume, "type": typ}
        # print(f"Calling AJAX with data: {data}")  # Debugging line
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        r = requests.post(self._ajax_url, data=data, headers=headers)
        r.raise_for_status()
        return r.text

    def search(self, query: str):
        query = query.replace(" ", "+")
        r = requests.get(f"{self.base_url}/?s={query}")
        r.raise_for_status()

        p = Parser.from_string(r.text)
        articles = p.find_all('//article[contains(@class,"animpost")]//div[contains(@class,"animposx")]/a')
        if not articles:
            return []
        items = []
        for a in articles:
            href = a.get("href")
            title_el = a.cssselect("div.data div.title h2")
            title = (title_el[0].text_content() or "").strip() if title_el else (a.get("title") or "").strip()
            if href and title:
                items.append({"href": href, "content": title})
        items.sort(key=lambda x: x["content"])
        return items

    def get_episodes(self, anime_page_url: str, sort_by: str = "date"):
        """sort_by = 'date' (newest first), 'episode' (episode number ascending)"""
        r = requests.get(anime_page_url)
        r.raise_for_status()

        p = Parser.from_string(r.text)
        lis = p.find_all('//div[contains(@class,"lstepsiode")]//ul/li')
        if not lis:
            return []

        months = {
            "Januari":"01", "Februari":"02", "Maret":"03", "April":"04",
            "Mei":"05", "Juni":"06", "Juli":"07", "Agustus":"08",
            "September":"09", "Oktober":"10", "November":"11", "Desember":"12",
        }

        items = []
        for li in lis:
            a = li.cssselect("div.epsleft span.lchx a")
            if not a:
                continue
            href = a[0].get("href")
            content = (a[0].text_content() or "").strip()
            date_el = li.cssselect("div.epsleft span.date")
            date = (date_el[0].text_content() or "").strip() if date_el else ""
            items.append({"href": href, "content": content, "date": date})

        def _date_int(d: str) -> int:
            m = re.match(r"(\d+)\s+([A-Za-z]+)\s+(\d{4})", d)
            if m:
                mon_num = months.get(m.group(2), "99")
                return int(f"{m.group(3)}{mon_num}{int(m.group(1)):02d}")
            return 99999999

        def _ep_num(item) -> int:
            ep = re.search(r"Episode (\d+)", item["content"])
            return int(ep.group(1)) if ep else 999

        if sort_by == "episode":
            items.sort(key=_ep_num)
        else:
            items.sort(key=lambda x: (-_date_int(x["date"]), _ep_num(x)))
        return items

    def get_episode_sources(self, episode_page_url: str, src_type: str = "streaming"):
        """src_type = 'streaming', 'download', or 'all' (returns dict {streaming: [], download: []})"""
        r = requests.get(episode_page_url)
        r.raise_for_status()
        html = r.text
        p = Parser.from_string(html)

        if src_type == "all":
            return {"streaming": self.get_episode_sources(episode_page_url, "streaming"),
                    "download": self.get_episode_sources(episode_page_url, "download")}

        if src_type == "streaming":
            items = []
            # each li contains a div.east_player_option with data-post, data-nume, data-type
            opts = p.find_all('//div[@id="server"]//li/div[contains(@class,"east_player_option")]')
            # print(f"Found {len(opts)} streaming sources.")
            if not opts:
                return []
            # the div itself has data-post, data-nume, data-type
            post = opts[0].get("data-post", "")
            typ = opts[0].get("data-type", "")
            # extract labels from each div's span
            labels = []
            for opt in opts:
                sp = opt.cssselect("span")
                label = (sp[0].text_content() or "").strip() if sp else ""
                labels.append(label)
            # fetch AJAX for each (nume from data-nume, but we can also just use index+1)
            for i, opt in enumerate(opts):
                label = labels[i]
                nume = opt.get("data-nume", str(i + 1))
                rm = re.search(r'(\d+p)\b|(4K)\b', label, re.IGNORECASE)
                res = (rm.group(1) or rm.group(2)).upper() if rm else label
                embed_html = ""
                iframe_src = ""
                try:
                    embed_html = self._call_player_ajax(post, nume, typ)
                    if embed_html:
                        ep = Parser.from_string(embed_html)
                        iframe = ep.find("//iframe")
                        if iframe is not None:
                            iframe_src = iframe.get("src", "")
                except Exception:
                    pass
                items.append({"resolution": res, "provider": label, "embed_html": embed_html, "iframe_src": iframe_src})
            return items

        else:
            items = []
            download_divs = p.find_all('//div[contains(@class,"download-eps")]')
            for dd in download_divs:
                # get format label from <p><b>FORMAT</b></p>
                format_el = dd.cssselect("p b")
                fmt = (format_el[0].text_content() or "").strip() if format_el else ""

                # short format names
                fmt_short = fmt
                if "x265" in fmt.lower() or "irit" in fmt.lower():
                    fmt_short = "x265"
                for li in dd.cssselect("ul li"):
                    strong = li.cssselect("strong")
                    res = (strong[0].text_content() or "").strip() if strong else ""
                    combined_res = f"{fmt_short} {res}".strip()
                    for a in li.cssselect("span a"):
                        items.append({
                            "resolution": combined_res,
                            "provider": (a.text_content() or "").strip(),
                            "href": a.get("href", ""),
                            "size": "",
                        })
            return items

# For debugging and testing purposes
if __name__ == "__main__":
    s = Samehadaku()
    print(s._call_player_ajax("50469", "1", "schtml"))  # Example usage of the AJAX call
    results = s.search(input("Search: "))
    for idx, r in enumerate(results):
        print(f"{idx + 1}. {r['content']}")

    choice = int(input("\nSelect an anime: ")) - 1
    if 0 <= choice < len(results):
        episodes = s.get_episodes(results[choice]["href"])
        for idx, ep in enumerate(episodes):
            print(f"{idx + 1}. {ep['content']} ({ep['date']})")
    else:
        print("Invalid choice.")
        sys.exit(1)

    ep_choice = int(input("\nSelect an episode: ")) - 1
    if 0 <= ep_choice < len(episodes):
        print("\n── Download Sources ──")
        downloads = s.get_episode_sources(episodes[ep_choice]["href"], src_type="download")
        for idx, src in enumerate(downloads):
            print(f"{idx + 1}. [{src['resolution']}] {src['provider']} → {src['href'][:60]}")
        print("\n── Streaming Sources ──")
        streams = s.get_episode_sources(episodes[ep_choice]["href"], src_type="streaming")
        for idx, s in enumerate(streams):
            print(f"{idx + 1}. [{s['resolution']}] {s['provider']} → iframe: {s['iframe_src'][:60]}")
    else:
        print("Invalid choice.")
