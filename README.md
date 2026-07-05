# ani-id
```bash
 ______     __   __     __        __     _____
/\  __ \   /\ "-.\ \   /\ \      /\ \   /\  __-. 
\ \  __ \  \ \ \-.  \  \ \ \  __ \ \ \  \ \ \/\ \
 \ \_\ \_\  \ \_\\"\_\  \ \_\     \ \_\  \ \____-
  \/_/\/_/   \/_/ \/_/   \/_/      \/_/   \/____/

   Yet another ani-cli alternative. By Exphert.
```

Yet another [ani-cli](https://github.com/pystardust/ani-cli) alternative. Browse anime from OtakuDesu, Samehadaku or ANY website you want!, search titles, browse episodes, and pick streaming or download links -- all from the terminal.

## Requirements

- Python 3.x
- pip

Install dependencies:

```
pip install -r requirements.txt
```

## Usage

```
python ani-id.py
```

1. Select a provider (OtakuDesu, Samehadaku or you can add another provider)
2. Search for an anime title
3. Browse episodes
4. Pick a streaming source (s.N) or download link (d.N)
5. Open in browser or download directly

### Streaming

Sources listed under `Streaming (s)`. Pick `s.1`, `s.2`, etc. to open the video URL in your browser or stream via a media player (mpv by default).

### Downloads

Sources under `Download (d)`. Multiple resolutions with the same provider are grouped under one code. Pick `d.1`, `d.2`, etc. to open the file page in your browser or download directly to a local path.

## Providers
To add a new provider, create a file in `providers/` with a class that implements three methods:

- `search(query: str) -> list[dict]`
- `get_episodes(anime_page_url: str) -> list[dict]`
- `get_episode_sources(episode_page_url: str, src_type: str) -> list[dict]`

Or just copy the `_template.py` file to start!. See `providers/__template.py` for the interface.

## Contributing

Contributions are welcome. The project is designed to be extended by the community, mainly by adding new providers.

### Adding a new provider

1. Fork the repository
2. Create a file in `providers/` (for example `providers/yourprovider.py`)
3. Implement a class with the three required methods (see `providers/__template.py`)
4. The main app auto-discovers all `.py` files in `providers/` and loads any class defined inside them
5. Test your provider by running `python ani-id.py` and selecting it from the provider list
6. Submit a pull request

### Pull request guidelines

- Keep changes focused on one provider or bug fix per PR
- Test with at least one real search and episode source fetch before submitting
- Do not add external dependencies beyond what is strictly necessary for your provider
- If your provider requires a new dependency, add it to `requirements.txt` and explain why in the PR description

### Reporting issues

Open an issue with the following information:

- Which provider you were using
- The anime title and episode you searched for
- The full error output (if any)
- Whether you can reproduce the issue multiple times

## License

MIT
