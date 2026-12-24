# fast-setup

One-command development environment setup for Linux VPS. It works on both
**Debian-family** and **RHEL-family** distributions, on **amd64** and **arm64**.

## Quick start

```bash
curl -fsSL https://raw.githubusercontent.com/lawrencehe/fast-setup/main/run.sh | bash
```

Or clone and run locally:

```bash
git clone https://github.com/lawrencehe/fast-setup.git
cd fast-setup
./run.sh
```

Run it as a **normal user with sudo**. The script refuses to run as root.

## Requirements

- A Linux VPS with internet access
- A normal user that can use `sudo`
- A supported distribution/architecture (see below)

## Supported platforms

| Family   | Distributions                                             | Package manager |
| -------- | --------------------------------------------------------- | --------------- |
| Debian   | Debian 12+, Ubuntu 22.04+                                 | `apt`           |
| RHEL     | RHEL, CentOS, Rocky Linux, AlmaLinux, Oracle Linux, Fedora | `dnf` (`yum` on EL7) |

Architectures: **x86_64 / amd64** and **aarch64 / arm64**.

On RHEL-family systems the script automatically enables **EPEL** (and
**CodeReady Builder** on Enterprise Linux) so that packages such as `mosh`,
`neovim` and `btop` are available.

## What gets installed

- **Base packages** — `curl`, `wget`, `tar`, `gzip`, `ca-certificates`, `gnupg`,
  `jq`, `ncurses`, `git`, `tmux`, `mosh`, `rsync`, `lsof`, `unzip`/`zip`, `xz`,
  and a build toolchain (`build-essential` or `gcc`/`gcc-c++`/`make`)
- **zsh** — installed if missing, upgraded when an update is available, otherwise left as-is
- **Database clients** — MySQL/MariaDB client, PostgreSQL client and `redis-cli`
  (`redis-tools` on Debian/Ubuntu; `redis` on RHEL, or `valkey` + `valkey-compat-redis` where redis is no longer packaged)
- **OpenJDK 21** — pinned to the 21 line (latest 21.x); no other major version is installed if 21 is unavailable.
  The global `java`/`javac` alternatives are left as they are; instead:
  - `/etc/mavenrc` sets `JAVA_HOME` so `mvn` always runs on 21 (override per user in `~/.mavenrc`)
  - `/etc/profile.d/fast-setup-java.sh` sets `JAVA_HOME` to 21 for login shells, only when it is not already set
    (on Debian/Ubuntu, `/etc/zsh/zprofile` is given one line that sources it, since zsh there skips `/etc/profile.d`)
  - stale `alternatives` entries under `/usr/lib/jvm` (targets removed by a 21.x update) are cleaned up,
    so e.g. `javac` does not stay on a deleted JDK; entries that still exist are never changed
  - `JAVA_HOME` is the distro's version-less path (`/usr/lib/jvm/java-21-openjdk` on RHEL,
    `/usr/lib/jvm/java-21-openjdk-<arch>` on Debian/Ubuntu), so it survives 21.x updates
- **Apache Maven 3.9.9** — downloaded from Maven Central and SHA-512 verified, installed as
  `/opt/apache-maven-3.9.9`, with `/opt/maven` → that directory and `/usr/local/bin/mvn` → `/opt/maven/bin/mvn`.
  When the pinned version changes, the previous version `/opt/maven` pointed to is removed
- **uv** and the latest stable Python (managed by uv)
- **nvm** and the latest Node.js LTS
- **Rust** — `rustup` (official installer via `sh.rustup.rs`) with the latest stable toolchain (`rustc`, `cargo`, `clippy`, `rustfmt`); updated with `rustup update stable`
- **Go** — latest stable release from `go.dev/dl` (SHA-256 verified), installed to `/usr/local/go`; `/etc/profile.d/fast-setup-go.sh` puts `/usr/local/go/bin` and `$GOPATH/bin` (`~/go/bin`) on `PATH`
- **[pi](https://pi.dev)** coding agent (native managed installer via `pi.dev/install.sh`)
- **[T3 Code](https://t3.codes)** (`t3`, native standalone installer via `t3.codes/install.sh`)
- **[Paseo](https://paseo.sh)** (`paseo`, official CLI `@getpaseo/cli` via nvm-managed Node.js)
- **[Codex CLI](https://github.com/openai/codex)** (`codex`, native standalone installer via `chatgpt.com/codex/install.sh`)
- **[Claude Code](https://claude.ai)** (`claude`, native standalone installer via `claude.ai/install.sh`)
- **[Antigravity CLI](https://antigravity.google)** (`agy`, native standalone installer via `antigravity.google/cli/install.sh`)
- **[herdr](https://herdr.dev)**
- **[Tailscale](https://tailscale.com)** (`tailscale` + `tailscaled` from the official stable
  repository, enabled at boot)
- **Docker CE** with Buildx and Compose plugins
- **kubectl** (latest stable)
- **Alibaba Cloud CLI**
- **[rclone](https://rclone.org)** (latest stable, official installer via `rclone.org/install.sh`)
- **lazygit** (latest)
- **Ghostty terminfo** (installed globally)
- **fast-setup scripts** — `mosh-sessions` and the Claude Code status line, via
  [`install.sh`](install.sh) (see [below](#fast-setup-scripts))
- **Daily auto-update (Linux system cron)** — installs `cron`/`cronie`, configures `/etc/cron.d/fast-setup-auto-update` to run daily at `03:00` Singapore time (`Asia/Singapore`, UTC+8; automatically converted to the server's local timezone) to update `t3`, `paseo`, `codex`, `claude`, `agy`, `pi`, Rust (`rustup`), `mosh`, and `tailscale`

## Install policy

Rules every step in `run.sh` follows (see `CLAUDE.md` for details):

- **Both distro families** — every step works on Debian/Ubuntu (`apt`) and
  the RHEL family (`dnf`/`yum`).
- **Install / update / skip** — missing tools are installed, installed tools
  are updated, and tools already at the latest version are skipped (pinned
  versions such as Maven and the OpenJDK 21 line stay on their pin).
- **Official installer first** — when a tool ships an official install script,
  use it rather than distro packages or hand-rolled downloads.
- **Native installer first** — when a tool ships a native/standalone installer,
  use it rather than npm/pip; fall back to the package manager or npm only when
  neither exists or works.

## Notes

- **Docker group** — after the first install, log out and back in (or run
  `newgrp docker`) so you can use `docker ps` without `sudo`.
- **mosh / Tailscale firewall** — the script opens UDP `60000-61000` (mosh) and
  UDP `41641` (Tailscale direct connections) on `firewalld` or `ufw` when one of
  them is active. If your provider uses a cloud firewall, open the same ports
  there.
- **mosh-server timeout** — `MOSH_SERVER_NETWORK_TMOUT=259200` is added to
  `/etc/environment`, so a `mosh-server` that hears nothing from its client for
  3 days exits instead of lingering as an orphaned process. It applies to
  sessions started after the change.
- **Tailscale** — installed from Tailscale's official stable repository. For
  Debian/Ubuntu derivatives whose codename is not published there, the nearest
  LTS suite is used; on RHEL-family systems the matching `centos/<major>` tree
  is used, falling back to EL9. Logging in is interactive: after the script
  finishes, run `tailscale up` (the invoking user is made the Tailscale operator,
  so no sudo is needed). For unattended installs, export
  `TAILSCALE_AUTH_KEY=tskey-auth-…` before running the script.
- **Best-effort optional packages** — tools such as `mosh`, `neovim`, `btop`,
  `tmux`, the database clients and the build toolchain are installed
  best-effort. If one of them is unavailable on an older release, the rest of
  the setup still completes.
- **Auto-update via cron** — `/etc/cron.d/fast-setup-auto-update` runs daily at
  `03:00` Singapore time (`Asia/Singapore`, UTC+8), automatically converted to
  the host's local timezone for compatibility with both Debian `cron` and RHEL
  `cronie`:
  - User tools (`t3`, `paseo`, `codex`, `claude`, `agy`, `pi`, `rustup` + Rust stable) are updated by
    `~/.local/bin/fast-setup-update` (logs in `~/.local/state/fast-setup/auto-update.log`).
    You can also run `fast-setup-update` manually at any time.
  - `mosh` and `tailscale` are updated by `/usr/local/sbin/fast-setup-pkg-update`
    via `apt`/`dnf`/`yum` (logs in `/var/log/fast-setup-pkg-update.log`).
- **Idempotent** — the script can be re-run safely: missing tools are installed,
  outdated tools are upgraded to the latest available version, and already-latest
  tools are skipped. Maven is pinned to 3.9.9.

## fast-setup scripts

Besides third-party tools, this repo ships a few scripts of its own. `run.sh`
installs all of them, and [`install.sh`](install.sh) installs any of them on
its own — no `run.sh`, no root or sudo, on Linux or macOS:

```bash
# one script
curl -fsSL https://raw.githubusercontent.com/lawrencehe/fast-setup/main/install.sh | bash -s -- mosh-sessions
# several, or all
curl -fsSL https://raw.githubusercontent.com/lawrencehe/fast-setup/main/install.sh | bash -s -- mosh-sessions statusline
curl -fsSL https://raw.githubusercontent.com/lawrencehe/fast-setup/main/install.sh | bash -s -- all
```

Re-running it updates a script whose contents changed and skips one that is
already the latest. Run from a clone (`./install.sh …`), it installs the files
in that clone.

| Name            | Source                                       | Installed to                   |
| --------------- | -------------------------------------------- | ------------------------------ |
| `mosh-sessions` | [`bin/mosh-sessions`](bin/mosh-sessions)     | `~/.local/bin/mosh-sessions`   |
| `statusline`    | [`claude/statusline.sh`](claude/statusline.sh) | `~/.claude/statusline.sh`      |
| `codex-bars`    | [`codex/statusline.py`](codex/statusline.py) | `~/.codex/codex-bars.py` |

Every script is a single self-contained file, so it can also be run once
without installing:

```bash
curl -fsSL https://raw.githubusercontent.com/lawrencehe/fast-setup/main/bin/mosh-sessions | bash
```

### mosh-sessions

Inspects mosh sessions: lists running `mosh-server` processes and their UDP
sockets, and marks the current session. If `tcpdump` is installed, it briefly
captures packets to detect each client's source IP. Requires `lsof`; some
details need `sudo`.

### Codex status line

Run `./install.sh codex-bars` and preview it with
`python3 ~/.codex/codex-bars.py --preview`. The installer leaves your Codex
configuration unchanged. Merge [the example settings](codex/statusline.toml)
into `~/.codex/config.toml`, using the absolute path to `~/.codex/codex-bars.py`.
Restart Codex to load the provider.

The footer separates fields with ` · `. It shows the model and reasoning level
(when available), Git root folder and thread name, followed by
context, five-hour and weekly usage bars with a dark gray background.
Outside Git it shows the current folder. Unnamed threads show `未命名`.
Thread names longer than 30 characters display as the first 27 characters followed by `...`.

### Claude Code status line

`statusline` is a status line for [Claude Code](https://claude.ai). It needs
`bash`, `jq` and `git`. Install or update it with one command (no root, Linux
or macOS):

```bash
curl -fsSL https://raw.githubusercontent.com/lawrencehe/fast-setup/main/install.sh | bash -s -- statusline
```

This copies the script to `~/.claude/statusline.sh` and sets `statusLine` in
`~/.claude/settings.json`, unless another status line is already configured
there (then it leaves the setting alone and warns). Re-run the same command to
pick up later changes.

Start a new Claude Code session and it shows two lines:

```
Fable 5.2 high · my-project*↑1 · fix-login-bug · ctx █▌          12% · 5h ▍           3% ↻2h13m · 7d ██▎         19% ↻3d4h
you@example.com · ⚡
```

- **Model** and its reasoning effort (left out when the model has none), then
  the **repository** — the name of the git repository the current directory
  belongs to, followed by its state: `⎇` when it is not on the default branch
  (`main`, `master` or what `origin/HEAD` points to; a detached HEAD counts
  too), `*` when there are uncommitted changes,
  `↑N` for commits not yet pushed and `↓N` for commits not yet pulled (against
  the local copy of the upstream branch, i.e. as of the last fetch/pull/push; no
  arrows when the branch has no upstream). The branch name is not shown. Outside
  a git repository, the current directory's name is shown.
- **Session name** — the name set with `--name` or `/rename`, otherwise the
  AI-generated session title; left out when there is neither (e.g. a new
  session). Cut to 30 columns with `…`.
- **ctx** — context window usage of the current session
- **5h / 7d** — subscription rate-limit usage. Claude Code only reports these
  when a session gets a response, so they are shared between sessions through
  `~/.claude/cache/statusline-ratelimits`: each run keeps whichever is newer, its
  own value or the cached one (within the same limit window usage only grows, so
  the higher one wins; otherwise the later window wins). New and idle sessions
  therefore show the latest usage any session has seen. A value whose reset
  time has passed shows as 0%.
- **↻** — time until that limit resets, rounded down: 5h shows minutes
  (`↻4h52m`, `↻3h08m`, `↻39m`, `↻00m`), 7d shows whole hours (`↻6d23h`,
  `↻20h`, `↻1h`), then minutes in the last hour (`↻59m`, `↻00m`). `↻--` means the window has already reset and the next one
  starts with your next message, so its reset time is not known yet; left out
  when there is no reset time at all
  The installer sets `"refreshInterval": 60` on the status line, so it re-runs
  every minute and the countdown and git state stay current while the session
  is idle. A `refreshInterval` you already set is left alone.
- When a value is unavailable (before the first response of a session, on a
  fresh install with no cache yet, or for API-key users who have no rate
  limits), its bar is empty and shows `?%` — ctx, 5h and 7d are always shown.
- **Account** — the logged-in email, read locally from `~/.claude.json`
- **⚡** — Code Mode, shown at the end of the second line and only when `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` is set
- Each bar is 12 characters wide on a dark track; the last cell uses ⅛-block
  characters (`▏▎▍▌▋▊▉`), so a bar has 96 steps of about 1%. Any non-zero usage
  shows at least one step. A bar turns red at 85% or more.
- Everything is read locally — the session JSON Claude Code passes in,
  `~/.claude.json` and the local git repository. It makes no network or API
  calls and uses no tokens; one run takes under 20 ms and starts at most two
  processes (one `jq`, one `git`).

## Repository layout

- [`run.sh`](run.sh) — the server setup script (third-party tools)
- [`install.sh`](install.sh) — installs fast-setup's own scripts (see [above](#fast-setup-scripts))
- [`bin/`](bin) — command-line scripts, installed to `~/.local/bin`
- [`claude/`](claude) — Claude Code add-ons, installed to `~/.claude`
