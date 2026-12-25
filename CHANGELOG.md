# Changelog

## 1.1.0 – 2026-12-25

### Security
- **Updater can no longer be used to become root.** The update unit runs a root-owned copy in
  `/usr/local/libexec/lpr-importer/`, fetches the code as root into a root-owned mirror from a pinned repository URL
  (`/etc/lpr-importer/update.conf`), installs the systemd/sudoers files from that verified commit instead of the
  app-writable `/opt/lpr-importer`, and writes its log and status to root-owned `/var/log/lpr-importer/`. Existing
  servers switch over during the first update with this version. The web address / HTTPS helper (`configure.sh`) gets
  the same treatment: it runs from the root-owned copy, writes its status and log to `/var/log/lpr-importer/` and no
  longer creates or `chown`s files in the app's state directory.
- **UniFi Access consoles: certificate pinning.** The console's self-signed certificate is pinned on first contact
  (trust on first use); a different certificate is refused (`certificate_changed`), so the Access API token cannot be
  intercepted. New **Trust current certificate** button for a console reinstall or certificate renewal.
- **Stored secrets stay with their server.** The Access token, backup-target and import-schedule passwords and pinned
  SSH host keys are only used for the address they were entered for: connection tests against another address and
  saving a new address no longer reuse them (a console asks for the token again).
- **SSO**: a sign-in never takes over another Entra account by user name (reused UPN); sign-in starts are rate limited
  and capped. Login fields have a maximum length.
- Dependencies updated; `npm audit` and `pip-audit` report no known vulnerabilities (fixes react-router
  GHSA-2rq8-3rm6-2w8f and GHSA-qhgm-jj2j-75wj).

### Fixed
- LXC template build: the chroot gets its own sysfs instead of a recursive bind of the host's `/sys` (whose cgroup mount
  stayed busy and failed the build), and the build never removes its work directory while anything is still mounted
  in it.
- First sign-in of a new Entra SSO user was refused as “account disabled”.

### Changed
- **UniFi Access API** re-checked against the official reference (change log up to Access 4.2.16): no endpoint
  changes. Plates whose credential or Access user is deactivated are now shown as **Deactivated** instead of present.
- **Faster**: job progress is written at most once a second instead of rewriting the whole log on every step; consoles
  are read in parallel; job lists no longer load job logs; a console read no longer queries every plate one by one;
  new index for the dashboard's last-read lookup; vehicle search waits for typing to pause; vehicle rows re-render
  only when they change; pages are loaded on demand and libraries sit in their own cached chunk.

### Added
- **Proxmox LXC template** (Debian 13) with the application installed, published as a release asset on every change
  to `main` (and as pre-release `template-test` for the test channel). Download it in Proxmox under CT Templates ›
  Download from URL. A new container finishes the installation on its first start (own database, secret key, first
  admin) and shows the address, username and password on its console.
- `scripts/proxmox-create-ct.sh`: on the Proxmox host, downloads the template, creates and starts the container and
  prints the sign-in.
- **Documentation**: what you can use the application for (`docs/use-cases.md`) and copy-paste examples for CSV files,
  the REST API (curl, Python, PowerShell), scheduled imports and backups (`docs/examples.md`), both also in Dutch; the
  README has a documentation index.
- **Setup in the web interface** on the first sign-in: own password, language, web address, HTTP / HTTPS
  (self-signed or own certificate, paste or upload), update channel, start fresh or restore a backup.
- **System & updates › Web address & HTTPS**: change the address or certificate later; the app restarts and opens on
  the new address.

### Changed
- The installer asks nothing any more (no dialogs) and works the same on a bare Debian 13 server, VM or container.
  It ends with only the web address, username and password. `--unattended` is still accepted but no longer needed.
- **License**: the software is now licensed under the GNU Affero General Public License v3.0 or later
  (`AGPL-3.0-or-later`, see `LICENSE`). The Info dialog and the login page show the license and link to the source code
  of the running installation, as section 13 of the AGPL asks for network applications.

## 1.0.1 – 2026-10-23

### Fixed
- **Installer on containers without a locale** (such as the Debian 13 LXC template): the database is now always
  created as UTF8 (`-E UTF8 -T template0 --locale=C.UTF-8`) instead of SQL_ASCII, so step 7 (database migrations)
  no longer fails. An empty SQL_ASCII database left behind by an earlier failed run is recreated.
- The install instructions are one line that installs curl first, which a minimal Debian 13 image does not have;
  the installer itself also installs curl (and whiptail) before its first step.

## 1.0.0 – 2026-10-23

First production release.

### Added
- **Scheduled imports**: fetch a CSV file from a web address (HTTPS, optional basic authentication) or an SCP/SFTP,
  FTPS or FTP server on an hourly, daily, weekly or monthly schedule, with the wizard's column mapping, fixed values
  and a location/department filter. Unchanged files are skipped, a file without valid vehicles never imports, and a
  full sync stops without changes when it would remove more vehicles than the set limit. Test button shows the
  columns and what an import would do.
- **Automatic console reads** (hourly by default) so presence on every console stays current.
- **Dashboard**: status per location (in order / attention / problem) with coverage, last read, last change,
  changes in 7 days, failures in 24 hours and the last error; recent syncs with their source; scheduled imports;
  last backup.
- **Security page**: session length and idle timeout, sign-in lockout, REST API rate limit, server checks (HTTPS,
  secure cookies, secret key) and all signed-in sessions with sign-out.
- **My sessions** for every user (click your name): see and sign out other browsers.
- **HTTPS on port 8080** from the installer, with a self-signed or your own certificate (`--https`, `--cert/--key`).
- **Graphical installer** (whiptail): dialogs for channel, HTTP/HTTPS and restore, a progress bar with "step X of 10",
  an error screen with the log, and the address and first password at the end. `--unattended` for scripts.
- Manual in English and Dutch (`docs/manual.md`, `docs/manual.nl.md`).

### Security
- Rate limiting: 5 failed sign-ins lock a user name for 15 minutes (an IP address after 20); 600 API requests per
  minute per key; addresses sending many wrong API keys are paused. Answers `429` with `Retry-After`.
- Sessions record IP address, browser and last activity; idle sessions end after 60 minutes. A password change ends
  the user's other sessions; a role change, a disabled account or a password reset by an admin ends all of them.
- Security headers on every response (Content-Security-Policy, X-Frame-Options, nosniff, Referrer-Policy, HSTS with
  HTTPS) and `Cache-Control: no-store` on the API.
- The application refuses to start on PostgreSQL with the example secret key; the Security page warns about a weak one.
- Sign-in takes the same time for unknown user names. Passwords of scheduled imports are encrypted like other secrets
  and re-encrypted on restore.
- systemd unit hardened (ProtectHome, ProtectKernelTunables, ProtectControlGroups).

### Changed
- Import reports also cover scheduled imports.
- Remote file access no longer creates missing folders when only reading (scheduled imports).

## 0.4.0
Lobster REST API hardening: status endpoint, Idempotency-Key, IP allowlist per key, serialized console jobs, mail
notifications (import report, failed sync, update available), OpenAPI document and supplier guide (EN/NL).

## 0.3.0
Backup and restore: encrypted full and incremental backups to SCP, FTPS and FTP with schedules and retention, restore
from the UI, from uploaded files and from the installer on a new server.

## 0.2.0
Consoles (UniFi Access API), vehicle list with presence per console, adopting existing Access users, CSV import
wizard with dry run and full sync, statistics, API keys and the first REST API.

## 0.1.0
Foundation: Debian 13 installer, admin layout in the RHIS house style (EN/NL, light/dark), local accounts with roles,
Microsoft Entra single sign-on, SMTP mail server, audit log, Info button with update check, in-app updates and
switching between production and test.
