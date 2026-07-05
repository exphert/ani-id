import sys
import webbrowser
import subprocess
import os

sys.dont_write_bytecode = True

# static class for utility functions
class Utils:
    def _open_streaming_in_browser(url):
        """Open the streaming URL in the default web browser."""
        webbrowser.open(url)

    def _open_download_in_browser(url):
        webbrowser.open(url)

    def _direct_streaming(url, media_player="mpv"):
        """Directly stream the URL using the specified media player."""
        # if media_player not found, open in default media player for the current file extension
        try:
            subprocess.run([media_player, url])
        except Exception:
            print(f"{media_player} not found. Opening in default media player.")
            # Windows-specific; for cross-platform, consider using `subprocess.run(["xdg-open", url])` on Linux or `subprocess.run(["open", url])` on macOS
            # check os
            if os.name == "nt":  # Windows
                os.startfile(url)
            else:  # Linux or macOS
                try:
                    subprocess.run(["xdg-open", url])  # Linux
                except Exception:
                    subprocess.run(["open", url])  # macOS

    def _direct_download(url, save_to):
        """Directly download the URL using wget."""
        if os.name == "nt":  # Windows
            try:
                subprocess.run(["wget.exe", "-O", save_to, url])
            except Exception:
                subprocess.run(["curl.exe", "-o", save_to, url])
        else:  # Linux or macOS
            try:
                subprocess.run(["wget", "-O", save_to, url])
            except Exception:
                subprocess.run(["curl", "-o", save_to, url])
