# Docker: a container stuck "Dead" or "removing"

Seen on 18 Dec 2026: `docker compose up --force-recreate codex` left the old container in "removing" for over 30
minutes, the new one waiting in "Created", and a throwaway gate container stuck the same way.

## Check

1. `docker ps -a --filter status=dead` and `docker ps -a --filter name=<service>`: is the old container Dead or
   removing, and is the new one only Created?
2. `docker inspect <id> --format '{{.State.Status}} {{.State.Error}}'`.
3. Wait up to 10 minutes. A second `docker rm -f` on a container already being removed does nothing.

## Fix, in this order

1. The owner closes and reopens Docker Desktop (agents never do this). Other services come back on their own;
   start any that stay down with `docker compose start`.
2. If the container is still stuck, stop and ask the owner. `wsl --shutdown` needs the owner's own approval.
3. Then run the recreate again: `docker compose --project-directory C:/Projects/ArgusWatch -p arguswatch -f <compose file> up -d --no-deps --force-recreate <service>`.

## Never

`docker compose down -v`, any `prune`, or removing a volume. The Codex login lives in the `cli-auth` volume.

## After it clears

Check `docker inspect <name>` for `Init`, `PidsLimit`, the mounts and the network; check the zombie count
(`grep -h State /proc/[0-9]*/status | sort | uniq -c` inside the container: no `Z`); check that both Codex clone
branches are unchanged.

## Learning hook (AGENTS rule 15)

Recorded in `docs/learning/findings.md` (zombie leak, 18 Dec). Measured by zombie count after each mutation run
(target 0) and by stuck removals per month. Reviewed in the 5-day workflow review. Revert: delete this page.
