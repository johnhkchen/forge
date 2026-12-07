# Brief: a shared S3 store on the NUC

You are an agent running on **the NUC**, an always-on Debian machine on the owner's home network and tailnet, with
a 4 TB disk. Set up a self-hosted, S3-compatible object store in Docker that several of the owner's projects can use
for their files, starting with one project called **Forge**. Then prove it works and write a report.

Read the whole brief before changing anything. Where it says **ask**, stop and ask the owner. Do not guess.

## Why this exists

Forge is a 3D asset pipeline: AI pictures → 3D models → game-ready versions. Its generated files have lived
only in folders on a laptop that git ignores, spread over many working copies, with no backup. A cleanup lost three
characters' worth of paid-for models. The NUC is to become the one home for those files:

- **Sources:** paid or unrepeatable files (AI pictures, raw 3D models, motion clips, videos), about 2.5 GB today and
  growing slowly. Written once, never changed, kept.
- **Derived:** files that can be remade for free from a source and a recipe (cleaned meshes, renders, bakes), about
  20 GB today and growing faster. A cache: they may be evicted.

This box is **not an archive**: nothing is kept "just in case". It is also not the last line of defence for
revenue-critical data; the owner will add an off-site copy for that separately. So aim for simple, dependable and
recoverable, not for maximum redundancy.

## What to build

1. **An S3-compatible store in Docker**, started by Docker Compose, restarting on its own (`restart: unless-stopped`)
   and surviving a reboot.
   - Suggested: **Garage** (garagehq.deuxfleurs.fr). It's light, runs well as a single node, and has per-bucket keys
     and per-bucket size quotas, which suit many projects sharing one box.
   - Pin an exact current stable image tag; never `latest`.
   - If Garage doesn't fit what you find on the box, SeaweedFS is a reasonable alternative. Say why in the report.
     Avoid MinIO unless you've checked that its community edition is still maintained as a Docker image.
2. **Storage on the 4 TB disk.**
   - Find which mount that is (`lsblk`, `df -h`). Put the store's data under one directory there, for example
     `/srv/s3/data`, and its metadata and config next to it (`/srv/s3/meta`, `/srv/s3/config`).
   - **Ask** before formatting, repartitioning or mounting anything.
   - Leave room for other uses: give Garage a capacity of no more than about 70% of the free space, and report the
     figure.
3. **Reachable only from the owner's own network.**
   - Listen on the NUC's LAN address and its Tailscale address. Don't open router ports, and don't use Tailscale
     Funnel or any public exposure.
   - The S3 API over plain HTTP inside the tailnet is acceptable, since Tailscale encrypts the link. If `tailscale
     serve` makes an HTTPS name easy, offer it in the report as an option; don't require it.
   - The admin API listens on localhost only.
4. **One bucket set per project, each with its own keys and quota.** For Forge:

   | Bucket | Purpose | Quota |
   |---|---|---|
   | `forge-sources` | write-once source files | 200 GB |
   | `forge-derived` | regenerable cache | 1 TB |
   | `forge-scratch` | temporary uploads (for example a colleague's test models) | 50 GB |

   Then keys:
   - **`forge-laptop`:** read and write on all three. Used by the owner's Mac and the agents it runs.
   - **`forge-readonly`:** read only on all three. For pages and tools that only show files.

   Garage can't enforce write-once; the Forge client will (files are stored under their content hash and never
   overwritten). If your store can expire objects by age, set `forge-scratch` to expire after 30 days and say so;
   otherwise say it can't.
   - Write a short `/srv/s3/NEW-PROJECT.md` showing how to add the next project (buckets, keys, quota) in a few
     commands.
5. **Its own safety net.**
   - Garage's metadata database is what makes the data files readable. Snapshot or copy it daily (Garage has a
     metadata snapshot command; or stop, copy and start) to a second directory on the same disk. Keep 7.
   - Back up `/srv/s3/config` the same way.
   - Run the disk's SMART self-test summary (`smartctl -H`) if smartmontools is installed. **Ask** before installing
     packages.
6. **A daily health note.** A small script, run daily by cron or a systemd timer, that writes
   `/srv/s3/status.json`: time, store version, container up yes/no, disk total/used/free, each bucket's object count
   and size, the last metadata snapshot's time, and SMART health if available. It should also put a copy into each
   project's sources bucket as `_health/status.json`, so a client can check from afar.

## Secrets: handle with care

- Generate the RPC secret, admin token and the S3 keys on the box. Keep them in root-only files (`chmod 600`) under
  `/srv/s3/config`.
- **Never print a secret key in your report, your chat output or any log.** Give the owner the key *names* and *IDs*
  only, and tell them which file on the NUC holds the secret, so they can move it themselves. The owner has an
  Infisical instance on the tailnet; if it's easy, say how the secrets could be stored there. Don't put them there
  without asking.

## Prove it works (acceptance tests)

Run these and record each result, pass or fail, with numbers:

1. The containers are up; the S3 health endpoint answers.
2. With `forge-laptop`: put a 1 MB and a 200 MB test object in `forge-sources`, list them, get them back, and
   compare checksums. Then delete them.
3. With `forge-readonly`: a get works; a put is refused.
4. A key from one project can't read another project's bucket. Make a throwaway second project to test this, then
   remove it.
5. A quota is enforced: set a throwaway bucket to 10 MB and show that a 20 MB upload is refused.
6. **Restart:** `docker compose restart`, then gets still work. **Reboot:** only if the owner agrees (**ask**); if
   not, show that the restart policy and Docker's systemd unit are enabled.
7. The metadata snapshot runs and a copy exists. Restore it into a throwaway location and show the store starts
   from it (if that's practical; otherwise say what restoring would take).
8. From another machine on the tailnet, the endpoint is reachable at `http://nuc:<port>` (or the HTTPS name). The
   owner's Mac will confirm this; give the exact URL to try.
9. `status.json` is written, and `_health/status.json` is readable with `forge-readonly`.

## Report back

Write `/srv/s3/REPORT.md` and show it to the owner. Include:

- What you installed (store and version, image tag, compose file path) and why, if you didn't use Garage.
- The disk used, the capacity given to the store, and the free space left.
- The endpoint URL(s) and the region name the store expects (Garage defaults to `garage`).
- The buckets, quotas, key names and key IDs. **No secret keys.** Say where on the NUC each secret file is.
- Each acceptance test's result.
- The daily jobs: what runs, when, and where the output goes.
- How to add a new project (or point to `NEW-PROJECT.md`).
- Anything you chose not to do, couldn't do, or think the owner should decide.

## Don't

- Don't touch other services, containers or data on the NUC, beyond reading what's there to avoid clashes (ports,
  disk).
- Don't expose anything to the public internet.
- Don't install system packages, change the firewall, mount or format disks, or reboot without asking.
- Don't copy any Forge files onto the box yet. Moving the content in is the next step, done from the owner's Mac
  once this report is in.
