# MCP tools

The stateless HTTP endpoint is `/mcp`. The bearer binds each request to an active run and its assigned role. Tool lists and direct calls use the trusted role card. Paths start at the projects root. Contained absolute POSIX paths also work on Linux. All four file tools refuse links, protected directories and environment files. For `.env.example`, reads and searches expose assignment names and writes accept empty assignments.

## list_dir

`list_dir(path=".")` inspects up to 1,000 entries. The response includes the relative path, visible `entry_count`, `truncated` and a `result_id` for the listing. An unavailable directory returns a tool error.

## read_file

`read_file(path="project/README.md")` returns the relative path, on-disk `size_bytes` and a `result_id` for the text. Files must contain valid UTF-8 and fit within 1 MiB.

## write_file

`write_file(path="project/notes.txt", text="Done\n")` atomically creates or replaces a file and returns its relative path and `bytes_written`. The parent directory must exist. Input over 1 MiB or a nonempty assignment in `.env.example` causes refusal before replacement.

## search_files

`search_files(path="project", query="TODO")` searches recursively for a nonempty literal string. It returns `match_count` and a `result_id` for matching paths, line numbers and lines. The search inspects up to 5,000 entries and returns up to 200 hits. It skips inaccessible files, invalid UTF-8 and files larger than 1 MiB.

## read_more

Pass the returned ID to `read_more(result_id=…)`. Each response carries `quoted_data`. If it includes `next_section`, pass that value as `section` on the next call. The serialized MCP result fits within 4,000 characters, including JSON escaping. A pointer belongs to the issuing run and role, expires with its bearer, and can be evicted when the run exceeds 100 stored results.

- Each continuation can store up to 1 MiB of UTF-8 text.
- Each run can store up to 8 MiB across its continuations. The oldest entries are evicted first.
- A continuation over 1 MiB returns the tool error `Result too large.` and no `result_id`.
- The 4,000-character limit counts the MCP tool result (`CallToolResult`); the JSON-RPC wrapper around it adds a fixed ~40 characters.
- `read_file` returns the file's raw text: line endings (CRLF or LF) stay as they are on disk.

## git_status

`git_status(repo="project")` returns the branch in `quoted_data`, the number of visible changed files, and a `result_id` for the status listing. Git tools require an ordinary repository with its own local `.git` directory. Each command has a 30-second timeout and a combined 1 MiB stdout and stderr limit.

- The 256 MiB snapshot cap covers everything one Git call copies into the snapshot, including repository metadata, config, and working-tree files. A larger snapshot returns `Repository too large.`.
- Each Git call has a 60-second wall-clock budget, including file copies and all Git commands.

## git_diff

`git_diff(repo="project", staged=false)` returns `change_count` for visible files and a `result_id` for the patch. Set `staged` to true for index changes. Both views exclude protected paths and environment templates.

## git_log

`git_log(repo="project", limit=10)` returns `commit_count` and a `result_id` for commit IDs and subjects. The history limit accepts 1 through 100 inclusive.

## git_branch

`git_branch(repo="project", name="feat/example")` creates a new ref at HEAD. The response includes `created` and the ref name in `quoted_data`. The current checkout stays in place.

## git_commit

`git_commit(repo="project", message="Update notes", paths=["notes.txt"])` stages and commits the named files and returns `object_id`. Paths are literal and relative to the repository. Directory selections are refused. Git applies ignore rules to new files and preserves unrelated staged changes. Commits use the ArgusWatch identity with repository hooks and helpers disabled.

A commit accepts up to 8,000 message characters and 100 paths, both inclusive.

## fetch_url

`fetch_url(url="https://example.org/")` returns a quoted title and up to five preview lines. Pass `page_id` to `read_more` for the full extracted text. Each hop checks every DNS answer and opens a fresh connection to one verified public IP. HTTPS verifies the certificate against the URL hostname. HTTP and HTTPS on ports 80 and 443 are supported. The request allows five redirects and ten seconds total. HTML and plain text may use identity or gzip encoding, with independent 1 MiB limits before and after decompression.

## save_note

`save_note(text="Review complete")` appends a timestamped note to the verified role's entries in the run's `state.json` and returns `note_id`. Text may contain up to 8,000 characters.

## log_action

`log_action(action="Reviewed the plan", result="Ready")` records the action and result in the verified run's `steps.yaml` and returns `action_id`. Each field may contain up to 2,000 characters.

## ask_human

`ask_human(question="Which option should we use?")` saves a pending question in the verified run's `state.json` and returns `question_id` and status `pending`. Questions may contain up to 2,000 characters. Delivery comes in week 5.

The MCP server requires run storage and refuses to start without it. Each authenticated MCP request adds an audit entry to `steps.yaml` with the verified role, operation and outcome (`ok` or `refused`). Audit entries omit bearer tokens and argument payloads.
