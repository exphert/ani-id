import os
import subprocess
import sys
import importlib, inspect

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from terminaltables import SingleTable
from utils.utils import Utils

available_providers = []  # list of (name, class)
providers_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "providers")

for fname in os.listdir(providers_dir):
    if fname.endswith(".py") and not fname.startswith("__"):
        module_name = f"providers.{fname[:-3]}"
        try:
            module = importlib.import_module(module_name)
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if obj.__module__ == module.__name__:
                    print(f"Loaded Provider: {name}")
                    available_providers.append((name, obj))
        except ImportError as e:
            print(f"Failed to load {module_name}: {e}")
            continue

# color helpers (ANSI 256 / truecolor fallback)
def _c(text, color="reset"):
    tbl = {"reset":0, "bold":1, "dim":2, "cyan":36, "yellow":33, "green":32,
           "magenta":35, "red":31, "blue":34, "white":37}
    return f"\033[{tbl.get(color,0)}m{text}\033[0m"

def _table(headers, rows, title=None):
    """Build a SingleTable from headers + rows."""
    data = [headers] + rows
    tbl = SingleTable(data, title=_c(f"[ {title} ]", "bold") if title else None)
    tbl.inner_heading_row_border = True
    tbl.outer_border = True
    return tbl.table


if __name__ == "__main__":
    subprocess.call("cls" if os.name == "nt" else "clear", shell=True)

    print(_c(""" ______     __   __     __        __     _____    """, "cyan"))
    print(_c("""/\\  __ \\   /\\ "-.\\ \\   /\\ \\      /\\ \\   /\\  __-.  """, "cyan"))
    print(_c("""\\ \\  __ \\  \\ \\ \\-.  \\  \\ \\ \\  __ \\ \\ \\  \\ \\ \\/\\ \\ """, "cyan"))
    print(_c(""" \\ \\_\\ \\_\\  \\ \\_\\\\"\\_\\  \\ \\_\\     \\ \\_\\  \\ \\____- """, "cyan"))
    print(_c("""  \\/_/\\/_/   \\/_/ \\/_/   \\/_/      \\/_/   \\/____/ """, "cyan"))
    print(_c("""                                                   """, "cyan"))
    print(_c("   Yet another ani-cli alternative. By Exphert.", "yellow"))
    print(_c("   Credits: pystardust/ani-cli", "dim"))
    print(_c("   ANI-ID, use ctrl+c to exit at any time.", "dim"))

    try:
        # ── pick provider ──
        print(_c("\nAvailable Providers:", "bold"))
        for idx, (name, _) in enumerate(available_providers):
            print(f"  {_c(str(idx + 1), 'cyan')}. {name}")
        sel = int(input(_c(f"\nSelect a provider (1 - {len(available_providers)}): ", "yellow"))) - 1
        if not (0 <= sel < len(available_providers)):
            print(_c("Invalid choice.", "red"))
            sys.exit(1)
        ProviderClass = available_providers[sel][1]
        provider = ProviderClass()

        # ── main search loop ──
        while True:
            query = input(_c("Search Title: ", "green"))
            if not query:
                continue
            search = provider.search(query)
            if not search:
                print(_c("No results.", "red"))
                continue

            # ── anime selection loop ──
            while True:
                rows = [[_c(str(i + 1), "cyan"), _c(r["content"], "reset")] for i, r in enumerate(search)]
                print("")
                print(_table([_c("#","cyan"), _c("Title","reset")], rows, title="Search Results"))
                print(_c("  [00] New Search", "dim") + "\n")

                choice_raw = input(_c("Select an anime: ", "green")).strip()
                if choice_raw == "00":
                    break  # back to search
                try:
                    choice = int(choice_raw) - 1
                except ValueError:
                    print(_c("Invalid.", "red"))
                    continue
                if not (0 <= choice < len(search)):
                    print(_c("Invalid.", "red"))
                    continue

                # ── episode selection loop ──
                while True:
                    episode = provider.get_episodes(search[choice]["href"])
                    rows = [[_c(str(i + 1), "cyan"), _c(e["content"], "reset"), _c(e["date"], "yellow")] for i, e in enumerate(episode)]
                    print("")
                    print(_table([_c("#","cyan"), _c("Title","reset"), _c("Date","yellow")], rows, title=search[choice]["content"]))
                    print(_c("  [00] Back to anime  [11] New Search", "dim") + "\n")

                    ep_raw = input(_c("Select an episode: ", "green")).strip()
                    if ep_raw in ("00", "11"):
                        break
                    try:
                        episode_choice = int(ep_raw) - 1
                    except ValueError:
                        print(_c("Invalid.", "red"))
                        continue
                    if not (0 <= episode_choice < len(episode)):
                        print(_c("Invalid.", "red"))
                        continue

                    # ── source display + action loop ──
                    # fetch once
                    fetched_episode = provider.get_episode_sources(episode[episode_choice]["href"], src_type="all")
                    streams = fetched_episode.get("streaming", [])
                    downloads = fetched_episode.get("download", [])
                    print("")

                    while True:
                        if streams:
                            srows = [[_c(f"s.{i + 1}", "cyan"), _c(s["resolution"], "yellow"), _c(s["provider"], "reset")] for i, s in enumerate(streams)]
                            print(_table([_c("Code","cyan"), _c("Res","yellow"), _c("Provider","reset")], srows, title=_c("Streaming (s)", "magenta")))
                        else:
                            print(_c("── Streaming: none ──\n", "dim"))

                        if downloads:
                            from collections import OrderedDict
                            groups = OrderedDict()
                            for d in downloads:
                                key = (d["href"], d["provider"])
                                if key not in groups:
                                    groups[key] = {"href": d["href"], "provider": d["provider"], "items": []}
                                groups[key]["items"].append(d)
                            drows = []
                            download_lookup = {}
                            for g_idx, g in enumerate(groups.values(), 1):
                                first = True
                                for item in g["items"]:
                                    code = f"d.{g_idx}" if first else "  ↳"
                                    download_lookup[g_idx] = g["href"]
                                    first = False
                                    res = item["resolution"]
                                    if len(res) > 20:
                                        res = res[:18] + ".."
                                    code_col = _c(code, "cyan") if code.strip() else code
                                    drows.append([code_col, _c(res, "yellow"), _c(item["provider"], "reset"), _c(item["size"], "dim")])
                            print(_table([_c("Code","cyan"), _c("Res","yellow"), _c("Provider","reset"), _c("Size","dim")], drows, title=_c("Download (d)", "blue")))
                        else:
                            print(_c("── Download: none ──", "dim"))

                        print(_c("  [00] Back to episodes  [11] New Search", "dim") + "\n")

                        action_choice = input(_c("Select source (e.g. d.1 / s.1): ", "green")).strip()
                        if action_choice in ("00", "11"):
                            break

                        if not (action_choice.startswith("d.") or action_choice.startswith("s.")):
                            print(_c("Invalid. Use d.N or s.N", "red"))
                            continue

                        try:
                            idx = int(action_choice.split(".")[1]) - 1
                        except (IndexError, ValueError):
                            print(_c("Invalid index.", "red"))
                            continue

                        if action_choice.startswith("d."):
                            group_num = int(action_choice.split(".")[1])
                            if group_num not in download_lookup:
                                print(_c("Invalid choice.", "red"))
                                continue
                            link = download_lookup[group_num]
                            open_in = input(_c("Open in (b)rowser or (d)irect? [b/d]: ", "yellow")).strip().lower()
                            if open_in == "b":
                                Utils._open_download_in_browser(url=link)
                            elif open_in == "d":
                                save_to = input(_c("Save path: ", "yellow")).strip()
                                Utils._direct_download(url=link, save_to=save_to)
                            else:
                                print(_c("Invalid option. Opening browser.", "dim"))
                                Utils._open_download_in_browser(url=link)

                        elif action_choice.startswith("s."):
                            if not (0 <= idx < len(streams)):
                                print(_c("Invalid choice.", "red"))
                                continue
                            link = streams[idx]["iframe_src"]
                            open_in = input(_c("Open in (b)rowser or (d)irect? [b/d]: ", "yellow")).strip().lower()
                            if open_in == "b":
                                Utils._open_streaming_in_browser(url=link)
                            elif open_in == "d":
                                Utils._direct_streaming(url=link, media_player="mpv")
                            else:
                                print(_c("Invalid option. Opening browser.", "dim"))
                                Utils._open_streaming_in_browser(url=link)

                    if action_choice == "11":
                        ep_raw = "11"
                        break
                    # action_choice == "00" → back to episode list
                if ep_raw == "11":
                    break  # → new search

    except KeyboardInterrupt:
        print(_c("\nThank you, I hope you enjoy the anime :)", "yellow"))
        print(_c("Exiting...", "dim"))
