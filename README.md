# UniFi Fabric License Plate Importer

Web application that registers company vehicles as UniFi Access users with linked license plates on every console in a UniFi Fabric, using the local UniFi Access API, so the gates open for them at every location.

Vehicles arrive in three ways:

- **CSV import** from the admin panel, with validation, preview and dry-run.
- **Scheduled imports**: a CSV file fetched on a schedule from a web address or an SCP/SFTP, FTPS or FTP server.
- **REST API**: external systems such as Lobster push vehicles to this application. API documentation (OpenAPI) is published so vendors can set up the integration themselves.

Each vehicle becomes an Access user named by convention (first name = department, last name = plate, group =
department + location, e.g. `Netwerktransport Wognum`). The vehicle list shows per console whether a plate is
present. An import adds and updates by default; a full sync also removes vehicles of the same departments that the
source no longer lists. Every add and removal on a console is in the audit log with the user or API key.

## What you can use it for

- **A fleet that drives between several sites**: register a truck once and its plate opens the gate at every depot.
- **The fleet system is the source of truth**: Lobster, an ERP or a planning tool pushes the list (REST API) or drops
  an export (scheduled import); a full sync also removes sold or returned vehicles from every console.
- **Migration and clean-up**: read the plates already on the consoles, adopt them and keep all consoles in step.
- **Groups per department and location**, so UniFi Access can give each group its own doors and schedules.
- **Temporary vehicles** such as rentals and sub-contractors, added and removed with one CSV or API call.

More in [docs/use-cases.md](docs/use-cases.md), with copy-paste examples (CSV, curl, Python, PowerShell, scheduled
imports, backups) in [docs/examples.md](docs/examples.md).

## Documentation

| Document | English | Nederlands |
| --- | --- | --- |
| What you can use it for | [use-cases.md](docs/use-cases.md) | [use-cases.nl.md](docs/use-cases.nl.md) |
| Examples | [examples.md](docs/examples.md) | [examples.nl.md](docs/examples.nl.md) |
| Manual (installation and every screen) | [manual.md](docs/manual.md) | [manual.nl.md](docs/manual.nl.md) |
| REST API guide for suppliers | [api.md](docs/api.md) | [api.nl.md](docs/api.nl.md) |
| OpenAPI specification | [openapi-v1.json](docs/openapi-v1.json) | |
| Changes | [CHANGELOG.md](CHANGELOG.md) | |
| Plan | [ROADMAP.md](ROADMAP.md) | |

Current version: see [VERSION](VERSION) and the [releases](https://github.com/rhisijmuiden/unifi-fabric-lpr-importer/releases).

## Linking a console

In UniFi Access on each console: **Settings › General › Advanced › API Token**, create a token with view and edit
rights for users and user groups, then add the console under **Consoles** with its local IP address. This server
must reach the console on port 12445 (HTTPS). Minimum version: UniFi Access 3.3.10 (license plates in the Access API); 4.3.33 or newer is recommended.

## Installation (Debian 13 or Proxmox LXC)

**Proxmox**: in the template storage (usually *local*) › **CT Templates** › **Download from URL**, paste
`https://github.com/rhisijmuiden/unifi-fabric-lpr-importer/releases/latest/download/debian-13-lpr-importer_amd64.tar.zst`,
then create a container from it (unprivileged, nesting on, 2 cores, 2 GB RAM, 8 GB disk) and start it. Its console
shows the address, username and password after the first start. Or on the Proxmox host, in one go:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/scripts/proxmox-create-ct.sh)"
```

**Bare Debian 13** (VM, physical server or container), as root:

```bash
apt-get update -qq && apt-get install -y -qq curl && curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash
# or the test channel:
curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash -s -- --branch test
```

The installer asks nothing and ends with only the web address (`http://<ip>:8080`), the username and a generated
password. It installs PostgreSQL, Python and Node.js, builds the app into `/opt/lpr-importer` and starts the
`lpr-importer` service on port 8080. Running it again is safe. Options: `--branch main|test`, `--https`,
`--cert FILE --key FILE`, `--http`, `--restore`.

The first sign-in opens the **setup** in the web interface: own password, web address and HTTP/HTTPS (self-signed or
own certificate), update channel, and start fresh or restore a backup. Web address and HTTPS can be changed later under
**System & updates**. The template is built by `.github/workflows/lxc-template.yml` (`scripts/build-lxc-template.sh`)
on every change to `main` (release `v<VERSION>`) and `test` (pre-release `template-test`).

| Path | Contents |
| --- | --- |
| `/etc/lpr-importer/lpr-importer.env` | Configuration (database, secret key, public URL, HTTPS certificate) |
| `/etc/lpr-importer/tls/` | HTTPS certificate and key (when HTTPS is on) |
| `/var/log/lpr-importer/` | Update status and update log (written by the root-run updater) |
| `/var/lib/lpr-importer/` | Database snapshots made before each update, backup state |
| `journalctl -u lpr-importer -f` | Application log |

Forgot the admin password? `cd /opt/lpr-importer/backend && sudo -u lprimporter env $(cat /etc/lpr-importer/lpr-importer.env | xargs) ../.venv/bin/python -m app.cli reset-password admin`

## Backup and restore

**Backup & restore** in the admin menu sends encrypted backups to one or more of your own servers over SCP (SSH),
FTPS or FTP. A full backup holds all data of the application; an incremental backup only what changed since the
previous backup on that location. Both run on their own schedule, and old backups are removed after the number of
full backups you keep. Every file is encrypted with AES-256-GCM using the backup passphrase: store it in your password
manager, because a backup cannot be restored without it.

For SCP, sign in with a password or (recommended) with the application's own SSH key: add the public key shown on the
page to `~/.ssh/authorized_keys` of the backup user. The server's host key is trusted on the first connection and
checked after that.

Restore from the list of backups on a location, or upload `.lprbak` files. Restoring an incremental backup uses its
full backup and the incrementals in between. A copy of the current data is saved in
`/var/lib/lpr-importer/backup/pre-restore/` first. Nothing changes on the UniFi consoles.

On a new server, install with `--restore` to restore a backup straight away (it asks for the location and the
passphrase), or run it later:

```bash
curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash -s -- --restore
cd /opt/lpr-importer/backend && sudo -u lprimporter env $(cat /etc/lpr-importer/lpr-importer.env | xargs) ../.venv/bin/python -m app.cli restore
```

Passwords and tokens in the backup are re-encrypted with the new server's secret key during the restore.

## Updates and channels

The **Info** button (bottom of the menu) and **System & updates** show the installed version and check GitHub for new
releases. Updating, or switching between production (`main`) and test (`test`), runs `scripts/update.sh` through the
`lpr-importer-update` systemd unit: it makes a database snapshot, checks out the branch, rebuilds, runs migrations and
restarts. If the app does not come back, it rolls back to the previous commit.

Releases: bump `VERSION`, merge into `test`, try it, then merge `test` into `main`.

## Development

```bash
cd backend && python3 -m venv ../.venv && ../.venv/bin/pip install -r requirements-dev.txt
LPR_DATABASE_URL=sqlite:///dev.db ../.venv/bin/alembic upgrade head
LPR_DATABASE_URL=sqlite:///dev.db ../.venv/bin/python -m app.cli create-admin
LPR_DATABASE_URL=sqlite:///dev.db ../.venv/bin/uvicorn app.main:app --port 8080 --reload
../.venv/bin/pytest            # backend tests
# No console at hand? LPR_ACCESS_MOCK=demo fakes UniFi Access consoles with a few vehicles (empty = no data).
cd ../frontend && npm ci && npm run dev   # UI on http://localhost:5173, API proxied to 8080
```

The UI follows the RHIS house style (`frontend/public/brand`, tokens in `frontend/src/index.css`); the source of the
brand package is `brand/` in the rhis-website repository.

## Standard features

- Installer for Debian 13 (VM, physical server or container) and a ready-made Proxmox LXC template
- First-run setup in the web interface (password, web address, HTTPS, channel, restore)
- Web interface on port 8080, modern UI with the admin menu on the left
- English by default, Dutch translation included
- Optional Microsoft Entra ID single sign-on
- Configurable SMTP mail server (STARTTLS/SSL, OAuth2)
- Mail notifications: import report, failed sync on a console, available update
- Scheduled imports and automatic console reads; dashboard with the status per location
- Security: HTTPS on port 8080, rate limiting, session management with idle timeout, encrypted secrets, security headers
- Full and incremental backups to FTP, FTPS and SCP, with restore from remote
- Info button with version, update check and in-app update
- Audit log of every change, with who made it (user or API key)
- Separate `main` (production) and `test` branches, switchable from the UI

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Production releases |
| `test` | Test releases, merged into `main` after approval |

## License

Copyright (C) 2026 RHIS

This program is free software: you can redistribute it and/or modify it under the terms of the
[GNU Affero General Public License](LICENSE) as published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version (SPDX: `AGPL-3.0-or-later`).

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied
warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero General Public License for more
details.

Because the application is used over a network, section 13 of the AGPL applies: if you run a modified version, you
must offer its users the corresponding source code. The Info dialog and the login page link to the source of the
running installation (the `origin` remote of the installed checkout, without credentials), so a fork that is
installed from its own repository points to that repository automatically.

---

## Nederlands

Webapplicatie die bedrijfswagens als UniFi Access-gebruikers met gekoppeld kenteken registreert op elke console, via de lokale UniFi Access API, zodat de slagbomen op alle locaties voor ze opengaan. Voertuigen komen binnen via CSV-import, geplande imports of de REST API (bijvoorbeeld vanuit Lobster). Waarvoor je het kunt gebruiken staat in [docs/use-cases.nl.md](docs/use-cases.nl.md), voorbeelden om over te nemen in [docs/examples.nl.md](docs/examples.nl.md) en de volledige handleiding in [docs/manual.nl.md](docs/manual.nl.md). Installeren gaat met de installer of de Proxmox-template hierboven; de installer vraagt niets en de rest stel je in via de setupwizard in de browser.

### Licentie

Deze software valt onder de [GNU Affero General Public License v3.0 of later](LICENSE) (`AGPL-3.0-or-later`). Je mag
de software gebruiken, aanpassen en verspreiden, maar wie een aangepaste versie via het netwerk aanbiedt, moet de
gebruikers ook de broncode van die versie aanbieden. Het Info-venster en de inlogpagina linken daarom naar de broncode
van de draaiende installatie.
