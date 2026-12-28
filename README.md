# MCP Registry CSV Export

A CSV export of the [Model Context Protocol (MCP) Registry](https://registry.modelcontextprotocol.io), the public directory of MCP servers. It lists what each server does, which version is published, and how to connect to it.

The export contains registry metadata only. It does not include server code or the tools each server exposes.

## File name

Each export is named with the UTC date and time it finished, such as `mcp_servers_2026-12-28_17-03-45Z.csv`. The `Z` means UTC.

## Columns

The file has a header row and 18 columns, with **one row per address**. A server with two remote URLs and one package gets three rows, all with the same `name`. By default, only the latest version of each server is included.

Blank cells mean the server did not provide that value or the column does not apply to it.

### Server

| Column | Description | Example |
|---|---|---|
| `name` | Unique server name, in the form `domain/server`. | `mizan.ac/registry` |
| `domain` | The publisher's domain on its own. | `mizan.ac` |
| `title` | Human-readable display name. | `Mizan` |
| `description` | Short summary written by the publisher. | `Create meeting polls, compare time zones, and share voting links. No account needed to start.` |
| `repository_url` | Source code repository. | `https://github.com/founden-bot/pdufa-calendar` |
| `website_url` | Homepage or documentation. | `https://mizan.ac/capabilities` |

### Version and status

| Column | Description | Example |
|---|---|---|
| `version` | Version of the server entry. | `1.20.0` |
| `status` | Lifecycle status: `active`, `deprecated` or `deleted`. | `active` |
| `is_latest` | Whether this is the latest published version (`True` or `False`). | `True` |
| `published_at` | When the entry was published (ISO 8601, UTC). | `2026-11-05T23:35:33.188176Z` |
| `updated_at` | When the entry was last updated (ISO 8601, UTC). | `2026-11-05T23:35:33.188176Z` |

### Connection

| Column | Description | Example |
|---|---|---|
| `address_kind` | How the server is reached: `remote` for a hosted URL, `package` for something you install and run, `none` if the server lists neither. | `remote` |
| `transport` | MCP transport: `streamable-http`, `sse` (deprecated) or `stdio` (local). | `streamable-http` |
| `url` | Endpoint an MCP client connects to. Always used for remote servers, and occasionally set for packages. | `https://mizan.ac/mcp` |
| `requires_headers` | Names of the HTTP headers a remote server lists, separated by `; `. Some may be optional. | `Authorization` |
| `package_registry` | Where the package is hosted, such as `npm`, `pypi`, `nuget`, `oci` or `mcpb`. | `npm` |
| `package_identifier` | Package name or location within that registry. | `@example/my-mcp-server` |
| `package_version` | Version of the package, which can differ from `version`. | `1.0.0` |

The `requires_headers` and `package_*` examples are illustrative. All other examples are real values from the export.

## Sample rows

Selected columns only:

| name | domain | title | version | status | transport | url |
|---|---|---|---|---|---|---|
| `colleague.ac/meeting-polls` | `colleague.ac` | Colleague Meeting Polls | 0.20.0 | active | streamable-http | `https://colleague.ac/polls/mcp` |
| `sh.inference.ac/mcp` | `sh.inference.ac` | inference.sh | 2.0.1 | active | streamable-http | `https://api.inference.sh/mcp` |
| `mizan.ac/registry` | `mizan.ac` | Mizan | 1.20.0 | active | streamable-http | `https://mizan.ac/mcp` |
| `newscience.ac/pdufa-calendar` | `newscience.ac` | FDA decision dates (PDUFA calendar) | 1.0.0 | active | streamable-http | `https://newscience.ac/api/mcp/fda-dates` |

## Notes

- **`url` is not unique.** Several entries can share one endpoint. For example, `newscience.ac/clinical-evidence` and `newscience.ac/clinical-trial-readouts` both use `https://newscience.ac/api/mcp`. Use `name` to identify a server.
- **Names are converted from the registry's format.** The MCP Registry writes domains backwards, so `mizan.ac/registry` is listed there as `ac.mizan/registry`. Use that form to look a server up in the registry.
- **`domain` identifies the publisher, not the address.** Use `url` to connect. GitHub publishers (`io.github.username/...`) appear as `username.github.io`, which may not be a working website.
- **Treat versions as text.** `1.110.0` is newer than `1.20.0`, but a plain text sort puts them the other way round.
- **Blank `requires_headers` does not guarantee open access.** A server may still ask you to sign in or provide a key.
- **Titles and descriptions come from publishers.** Being listed is not an endorsement or a security review, so check a server before connecting to it.
