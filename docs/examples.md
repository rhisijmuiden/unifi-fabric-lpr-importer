# Examples

Nederlandse versie: [examples.nl.md](examples.nl.md). Why you would use these: [use-cases.md](use-cases.md).
Full reference: [manual.md](manual.md) and [api.md](api.md).

> Every company name, plate, address and key below is made up. `lpr.example.test` stands for the address of your own
> installation and `lpr_EXAMPLE...` for an API key you create under **Administration › API keys**.

The examples use one fictitious company, *Example Logistics*, with three consoles (`Northport`, `Southfield`,
`Westbay`) and two departments (`Distribution`, `Service`).

## 1. CSV files

### Minimal file

Two columns are enough: plate and department. Plate notation does not matter (`12xyz3`, `12-XYZ-3` and `12 xyz 3` are
the same vehicle).

```csv
plate,department
99-XTZ-9,Distribution
VZX-01-T,Distribution
5-TTX-90,Service
```

### Excel export with Dutch headers and semicolons

The wizard recognises Dutch and English column names (`kenteken`, `afdeling`, `standplaats`, `omschrijving`, ...), so an
export from Excel or a fleet system usually maps itself.

```csv
Kenteken;Afdeling;Standplaats;Omschrijving
99-XTZ-9;Distribution;Northport;Tractor unit 4x2
VZX-01-T;Distribution;Southfield;Rigid truck with tail lift
5-TTX-90;Service;Westbay;Service van
```

Result in UniFi Access on every selected console:

| Access first name | Access last name | Plate credential | Group |
| --- | --- | --- | --- |
| Distribution | 99-XTZ-9 | 99XTZ9 | Distribution Northport |
| Distribution | VZX-01-T | VZX01T | Distribution Southfield |
| Service | 5-TTX-90 | 5TTX90 | Service Westbay |

(The last name uses the official notation; the plate credential is sent without dashes by default. **Consoles ›
UniFi Access settings** can switch the credential to the official notation.)

### Own group names and foreign trucks

Use a `group` column when the default group (department + location) does not fit, for example for a sub-contractor.
Plates that match no Dutch format, such as foreign trucks, are kept as entered in capitals.

```csv
plate;department;location;group;description
DE-XY-1234;Subcontractor;Northport;Subcontractors all sites;Example Haulage GmbH
BX-123-YY;Subcontractor;Northport;Subcontractors all sites;Rental trailer tractor
```

### A file without a department column

In step 2 of the wizard (**Map columns**) enter a fixed value, for example department `Distribution`, for a column
that is missing. The mapping is remembered for the next import.

## 2. REST API

All calls need `Authorization: Bearer <key>`. The interactive reference is at `https://lpr.example.test:8080/api/docs`.

### Connection test

```bash
curl -s https://lpr.example.test:8080/api/v1/status \
  -H "Authorization: Bearer lpr_EXAMPLEKEY0000000000000000"
```

```json
{ "status": "ok", "version": "1.1.0", "key": "Fleet system", "allow_delete": false, "consoles": 3 }
```

### Dry run first

```bash
curl -s -X POST https://lpr.example.test:8080/api/v1/vehicles \
  -H "Authorization: Bearer lpr_EXAMPLEKEY0000000000000000" \
  -H "Content-Type: application/json" \
  -d '{
        "dry_run": true,
        "vehicles": [
          { "plate": "99-XTZ-9", "department": "Distribution", "location": "Northport" },
          { "plate": "X", "department": "Distribution" }
        ]
      }'
```

The answer counts what would be `new`, `changed`, `unchanged` and `invalid`, and lists the skipped rows with their
error, so you can fix the mapping before anything changes on a console.

### Add and update (upsert)

```bash
curl -s -X POST https://lpr.example.test:8080/api/v1/vehicles \
  -H "Authorization: Bearer lpr_EXAMPLEKEY0000000000000000" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $(uuidgen)" \
  -d '{
        "mode": "upsert",
        "vehicles": [
          { "plate": "99-XTZ-9", "department": "Distribution", "location": "Northport", "description": "Tractor unit" },
          { "plate": "VZX-01-T", "department": "Distribution", "location": "Southfield" }
        ]
      }'
# {"job_id": 42, "status": "queued", "status_url": "/api/v1/jobs/42", "replayed": false}
```

### Register on some consoles only

```json
{ "consoles": ["Northport"], "vehicles": [ { "plate": "5-TTX-90", "department": "Service", "location": "Northport" } ] }
```

`"consoles": []` stores the vehicles in the application without touching any console.

### Full sync of one department

Send the complete list of a department with `"mode": "full"`. Vehicles of `Distribution` that are not in the list are
removed from every console; vehicles of `Service` are left alone because that department is not in the list. The key
needs **Allow removing vehicles**.

```json
{
  "mode": "full",
  "vehicles": [
    { "plate": "99-XTZ-9", "department": "Distribution", "location": "Northport" },
    { "plate": "VZX-01-T", "department": "Distribution", "location": "Southfield" }
  ]
}
```

### Remove one vehicle, list and look up

```bash
KEY="Authorization: Bearer lpr_EXAMPLEKEY0000000000000000"
curl -s -X DELETE https://lpr.example.test:8080/api/v1/vehicles/VZX01T -H "$KEY"        # starts a job
curl -s "https://lpr.example.test:8080/api/v1/vehicles?department=Service&location=Westbay" -H "$KEY"
curl -s https://lpr.example.test:8080/api/v1/vehicles/5-ttx-90 -H "$KEY"                 # any notation
curl -s https://lpr.example.test:8080/api/v1/jobs/42 -H "$KEY"
```

### Python: deliver and wait for the result

```python
import time
import uuid

import requests

BASE = "https://lpr.example.test:8080/api/v1"
HEADERS = {"Authorization": "Bearer lpr_EXAMPLEKEY0000000000000000"}

vehicles = [
    {"plate": "99-XTZ-9", "department": "Distribution", "location": "Northport"},
    {"plate": "VZX-01-T", "department": "Distribution", "location": "Southfield"},
]

# One Idempotency-Key per delivery: a retry with the same key never starts a second job.
key = str(uuid.uuid4())
for pause in (0, 10, 30, 120):
    time.sleep(pause)
    try:
        r = requests.post(f"{BASE}/vehicles", json={"vehicles": vehicles},
                          headers={**HEADERS, "Idempotency-Key": key}, timeout=30)
    except requests.ConnectionError:
        continue
    if r.status_code not in (502, 503, 504):
        break
r.raise_for_status()
job_id = r.json()["job_id"]

job = {"status": "queued"}
while job["status"] not in ("done", "failed"):
    time.sleep(3)
    job = requests.get(f"{BASE}/jobs/{job_id}", headers=HEADERS, timeout=30).json()

print(job["status"], f"{job['succeeded']} ok, {job['failed']} failed")
for line in job["log"]:
    if not line["ok"]:
        print("  ", line["message"])
```

### PowerShell

```powershell
$headers = @{ Authorization = "Bearer lpr_EXAMPLEKEY0000000000000000"; "Idempotency-Key" = [guid]::NewGuid() }
$body = @{ vehicles = @(@{ plate = "5-TTX-90"; department = "Service"; location = "Westbay" }) } | ConvertTo-Json -Depth 4
Invoke-RestMethod -Method Post -Uri https://lpr.example.test:8080/api/v1/vehicles -Headers $headers `
  -ContentType "application/json" -Body $body
```

### Mapping for a fleet system such as Lobster

A typical message mapping from the fleet system's vehicle record to the API:

| Fleet system field | API field | Example |
| --- | --- | --- |
| Registration number | `plate` | `99-XTZ-9` |
| Business unit | `department` | `Distribution` |
| Home depot | `location` | `Northport` |
| Make + model | `description` | `Tractor unit 4x2` |

Recommended setup: a nightly full sync per department plus upserts when a vehicle is added during the day, a key
limited to the fleet system's public IP address (for example `203.0.113.10`), and HTTPS or a VPN for traffic over the
internet.

## 3. Scheduled imports

### Nightly export on an SFTP server

The fleet system writes `/exports/vehicles.csv` every night at 02:00.

| Setting | Value |
| --- | --- |
| Where | SCP/SFTP, host `files.example.test`, folder `/exports`, file `vehicles.csv` |
| Sign in | The application's SSH key (add the public key to `~/.ssh/authorized_keys` of the user) |
| Columns | Detected automatically |
| Only part of the file | Locations `Northport` and `Southfield` |
| What to do | All active consoles, full sync, removal limit 25 |
| When | Daily at 03:00 |

If the file did not change since the last run, nothing happens. If someone exports an almost empty file by mistake,
the removal limit stops the run before anything is removed and you get a mail.

### Hourly file from a web address

| Setting | Value |
| --- | --- |
| Where | `https://intranet.example.test/fleet/vehicles.csv`, with username and password |
| What to do | Add and update only, consoles `Westbay` |
| When | Hourly |

## 4. Backups

| Setting | Example |
| --- | --- |
| Location | SCP to `backup.example.test`, folder `/srv/backups/lpr`, application SSH key |
| Full backup | Weekly, Sunday 01:00, keep 4 |
| Incremental backup | Daily 01:00 |
| Passphrase | Store it in your password manager: without it a backup cannot be restored |

Restore on a new server in one go:

```bash
curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash -s -- --restore
```

## 5. Installation in one line

```bash
# On a Proxmox host: download the template, create and start the container
bash -c "$(curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/scripts/proxmox-create-ct.sh)"

# On a bare Debian 13 server, as root
apt-get update -qq && apt-get install -y -qq curl && \
  curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash
```

The installer ends with the web address, username and password; the rest is done in the setup wizard in the browser.
