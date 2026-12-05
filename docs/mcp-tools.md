# MCP file tools

The stateless HTTP endpoint is `/mcp`. The bearer binds each request to an active run and its assigned role. Tool lists and direct calls use the trusted role card. Paths start at the projects root. Contained absolute POSIX paths also work on Linux. All four file tools refuse links, protected directories and environment files. For `.env.example`, reads and searches expose assignment names and writes accept empty assignments.

## list_dir

`list_dir(path=".")` inspects up to 1,000 entries. The response includes the relative path, visible `entry_count`, `truncated` and a `result_id` for the listing. An unavailable directory returns a tool error.

## read_file

`read_file(path="project/README.md")` returns the relative path, on-disk `size_bytes` and a `result_id` for the text. Continuations use LF line endings on every platform. Files must contain valid UTF-8 and fit within 1 MiB.

## write_file

`write_file(path="project/notes.txt", text="Done\n")` atomically creates or replaces a file and returns its relative path and `bytes_written`. The parent directory must exist. Input over 1 MiB or a nonempty assignment in `.env.example` causes refusal before replacement.

## search_files

`search_files(path="project", query="TODO")` searches recursively for a nonempty literal string. It returns `match_count` and a `result_id` for matching paths, line numbers and lines. The search inspects up to 5,000 entries and returns up to 200 hits. It skips inaccessible files, invalid UTF-8 and files larger than 1 MiB.

## read_more

Pass the returned ID to `read_more(result_id=…)`. Each response carries `quoted_data`. If it includes `next_section`, pass that value as `section` on the next call. The serialized MCP result fits within 4,000 characters, including JSON escaping. A pointer belongs to the issuing run and role, expires with its bearer, and can be evicted when the run exceeds 100 stored results.
