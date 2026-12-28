# export_mcp_registry.py

Downloads every server listed in the official [MCP Registry](https://registry.modelcontextprotocol.io) and saves the list as a CSV file.

## Requirements

Python 3.8 or later. There is nothing to install, and no account or API key is needed.

## Usage

```bash
python3 export_mcp_registry.py
```

This creates a file in the current folder named with the UTC date and time the export finished, such as `mcp_servers_2026-12-28_17-03-41Z.csv`.

## Options

| Option | What it does |
|---|---|
| `-o FILE`, `--output FILE` | Save to this exact filename, replacing any existing file. No date is added. |
| `--all-versions` | Include every published version, not just the latest. |
| `--include-deleted` | Include servers marked as deleted. |
| `--remote-only` | Only include addresses that are hosted remotely. |
| `--pause SECONDS` | Time to wait between pages. Default: `0.25`. |
| `--base-url URL` | Read from a different registry that uses the same API. |

Options can be combined:

```bash
python3 export_mcp_registry.py --remote-only -o remote_servers.csv
```

## How it works

1. **Downloads the list.** It requests servers from the registry's `/v0.1/servers` API, up to 100 at a time, until there are no more pages.
2. **Retries when needed.** If the registry is busy or the connection drops, it waits and tries again, up to 5 attempts per page.
3. **Builds the rows.** It writes one row per address, so a server with two remote URLs and one package gets three rows. A server with no address still gets one row.
4. **Makes names readable.** The registry writes domains backwards, so `ac.colleague/meeting-polls` is saved as `colleague.ac/meeting-polls`. The domain is also saved in its own column.
5. **Saves the file.** Rows go into a temporary `.partial` file, which is renamed to the final `.csv` once everything has downloaded.

Progress and a final count of servers, URLs and rows are shown in the terminal.

## Troubleshooting

- **A `.partial` file is left behind:** the run did not finish. Run the script again; you can safely delete the `.partial` file.
- **`Request failed`:** the registry could not be reached or returned an error. Check your connection and try again later.
- **HTTP 429 messages:** the registry is limiting requests. The script retries by itself, but a longer pause such as `--pause 1` can help.
