# Voorbeelden

English version: [examples.md](examples.md). Waarom je dit zou gebruiken: [use-cases.nl.md](use-cases.nl.md).
Volledige naslag: [manual.nl.md](manual.nl.md) en [api.nl.md](api.nl.md).

> Alle bedrijfsnamen, kentekens, adressen en sleutels hieronder zijn verzonnen. `lpr.example.test` staat voor het adres
> van je eigen installatie en `lpr_EXAMPLE...` voor een API-sleutel die je aanmaakt onder **Beheer › API-keys**.

De voorbeelden gaan uit van één verzonnen bedrijf, *Example Logistics*, met drie consoles (`Noordhaven`, `Zuidveld`,
`Westbaai`) en twee afdelingen (`Distributie`, `Service`).

## 1. CSV-bestanden

### Minimaal bestand

Twee kolommen zijn genoeg: kenteken en afdeling. De schrijfwijze van het kenteken maakt niet uit (`12xyz3`, `12-XYZ-3`
en `12 xyz 3` zijn hetzelfde voertuig).

```csv
kenteken,afdeling
99-XTZ-9,Distributie
VZX-01-T,Distributie
5-TTX-90,Service
```

### Excel-export met puntkomma's

De wizard herkent Nederlandse en Engelse kolomnamen (`kenteken`, `afdeling`, `standplaats`, `omschrijving`, ...), dus
een export uit Excel of een wagenparksysteem koppelt zichzelf meestal.

```csv
Kenteken;Afdeling;Standplaats;Omschrijving
99-XTZ-9;Distributie;Noordhaven;Trekker 4x2
VZX-01-T;Distributie;Zuidveld;Bakwagen met laadklep
5-TTX-90;Service;Westbaai;Servicebus
```

Resultaat in UniFi Access op elke gekozen console:

| Voornaam in Access | Achternaam in Access | Kenteken-credential | Groep |
| --- | --- | --- | --- |
| Distributie | 99-XTZ-9 | 99XTZ9 | Distributie Noordhaven |
| Distributie | VZX-01-T | VZX01T | Distributie Zuidveld |
| Service | 5-TTX-90 | 5TTX90 | Service Westbaai |

(De achternaam gebruikt de officiële schrijfwijze; het kenteken-credential gaat standaard zonder streepjes. Onder
**Consoles › UniFi Access-instellingen** zet je het credential op de officiële schrijfwijze.)

### Eigen groepsnamen en buitenlandse vrachtwagens

Gebruik een kolom `groep` als de standaardgroep (afdeling + standplaats) niet past, bijvoorbeeld voor een onderaannemer.
Kentekens die bij geen Nederlands formaat passen, zoals buitenlandse vrachtwagens, blijven zoals ingevoerd, in
hoofdletters.

```csv
kenteken;afdeling;standplaats;groep;omschrijving
DE-XY-1234;Onderaannemer;Noordhaven;Onderaannemers alle locaties;Example Haulage GmbH
BX-123-YY;Onderaannemer;Noordhaven;Onderaannemers alle locaties;Huurtrekker
```

### Een bestand zonder afdelingskolom

Vul in stap 2 van de wizard (**Kolommen koppelen**) een vaste waarde in voor een kolom die ontbreekt, bijvoorbeeld
afdeling `Distributie`. De koppeling wordt onthouden voor de volgende import.

## 2. REST API

Elke aanroep heeft `Authorization: Bearer <sleutel>` nodig. De interactieve naslag staat op
`https://lpr.example.test:8080/api/docs`.

### Verbindingstest

```bash
curl -s https://lpr.example.test:8080/api/v1/status \
  -H "Authorization: Bearer lpr_EXAMPLEKEY0000000000000000"
```

```json
{ "status": "ok", "version": "1.1.0", "key": "Wagenparksysteem", "allow_delete": false, "consoles": 3 }
```

### Eerst een proefrun

```bash
curl -s -X POST https://lpr.example.test:8080/api/v1/vehicles \
  -H "Authorization: Bearer lpr_EXAMPLEKEY0000000000000000" \
  -H "Content-Type: application/json" \
  -d '{
        "dry_run": true,
        "vehicles": [
          { "plate": "99-XTZ-9", "department": "Distributie", "location": "Noordhaven" },
          { "plate": "X", "department": "Distributie" }
        ]
      }'
```

Het antwoord telt wat `new`, `changed`, `unchanged` en `invalid` zou zijn, en noemt de overgeslagen regels met hun
fout, zodat je de koppeling kunt verbeteren voordat er iets op een console verandert.

### Toevoegen en bijwerken (upsert)

```bash
curl -s -X POST https://lpr.example.test:8080/api/v1/vehicles \
  -H "Authorization: Bearer lpr_EXAMPLEKEY0000000000000000" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $(uuidgen)" \
  -d '{
        "mode": "upsert",
        "vehicles": [
          { "plate": "99-XTZ-9", "department": "Distributie", "location": "Noordhaven", "description": "Trekker" },
          { "plate": "VZX-01-T", "department": "Distributie", "location": "Zuidveld" }
        ]
      }'
# {"job_id": 42, "status": "queued", "status_url": "/api/v1/jobs/42", "replayed": false}
```

### Alleen op bepaalde consoles

```json
{ "consoles": ["Noordhaven"], "vehicles": [ { "plate": "5-TTX-90", "department": "Service", "location": "Noordhaven" } ] }
```

`"consoles": []` bewaart de voertuigen in de applicatie zonder een console aan te raken.

### Volledige sync van één afdeling

Stuur de complete lijst van een afdeling met `"mode": "full"`. Voertuigen van `Distributie` die niet in de lijst staan,
worden van elke console verwijderd; voertuigen van `Service` blijven staan, omdat die afdeling niet in de lijst zit. De
sleutel heeft **Verwijderen van voertuigen toestaan** nodig.

```json
{
  "mode": "full",
  "vehicles": [
    { "plate": "99-XTZ-9", "department": "Distributie", "location": "Noordhaven" },
    { "plate": "VZX-01-T", "department": "Distributie", "location": "Zuidveld" }
  ]
}
```

### Eén voertuig verwijderen, lijst opvragen en opzoeken

```bash
KEY="Authorization: Bearer lpr_EXAMPLEKEY0000000000000000"
curl -s -X DELETE https://lpr.example.test:8080/api/v1/vehicles/VZX01T -H "$KEY"        # start een job
curl -s "https://lpr.example.test:8080/api/v1/vehicles?department=Service&location=Westbaai" -H "$KEY"
curl -s https://lpr.example.test:8080/api/v1/vehicles/5-ttx-90 -H "$KEY"                 # elke schrijfwijze
curl -s https://lpr.example.test:8080/api/v1/jobs/42 -H "$KEY"
```

### Python: aanleveren en op het resultaat wachten

```python
import time
import uuid

import requests

BASE = "https://lpr.example.test:8080/api/v1"
HEADERS = {"Authorization": "Bearer lpr_EXAMPLEKEY0000000000000000"}

vehicles = [
    {"plate": "99-XTZ-9", "department": "Distributie", "location": "Noordhaven"},
    {"plate": "VZX-01-T", "department": "Distributie", "location": "Zuidveld"},
]

# Eén Idempotency-Key per aanlevering: een herhaling met dezelfde sleutel start nooit een tweede job.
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

print(job["status"], f"{job['succeeded']} goed, {job['failed']} mislukt")
for line in job["log"]:
    if not line["ok"]:
        print("  ", line["message"])
```

### PowerShell

```powershell
$headers = @{ Authorization = "Bearer lpr_EXAMPLEKEY0000000000000000"; "Idempotency-Key" = [guid]::NewGuid() }
$body = @{ vehicles = @(@{ plate = "5-TTX-90"; department = "Service"; location = "Westbaai" }) } | ConvertTo-Json -Depth 4
Invoke-RestMethod -Method Post -Uri https://lpr.example.test:8080/api/v1/vehicles -Headers $headers `
  -ContentType "application/json" -Body $body
```

### Koppeling voor een wagenparksysteem zoals Lobster

Een gebruikelijke mapping van het voertuigrecord in het wagenparksysteem naar de API:

| Veld in het wagenparksysteem | API-veld | Voorbeeld |
| --- | --- | --- |
| Kenteken | `plate` | `99-XTZ-9` |
| Bedrijfsonderdeel | `department` | `Distributie` |
| Thuisdepot | `location` | `Noordhaven` |
| Merk + type | `description` | `Trekker 4x2` |

Aangeraden opzet: elke nacht een volledige sync per afdeling plus upserts wanneer overdag een voertuig wordt
toegevoegd, een sleutel die beperkt is tot het publieke IP-adres van het wagenparksysteem (bijvoorbeeld
`203.0.113.10`), en HTTPS of een VPN voor verkeer via internet.

## 3. Geplande imports

### Nachtelijke export op een SFTP-server

Het wagenparksysteem schrijft elke nacht om 02:00 `/exports/voertuigen.csv`.

| Instelling | Waarde |
| --- | --- |
| Waar | SCP/SFTP, host `files.example.test`, map `/exports`, bestand `voertuigen.csv` |
| Aanmelden | De SSH-sleutel van de applicatie (zet de publieke sleutel in `~/.ssh/authorized_keys` van de gebruiker) |
| Kolommen | Automatisch herkend |
| Alleen een deel van het bestand | Standplaatsen `Noordhaven` en `Zuidveld` |
| Wat doen | Alle actieve consoles, volledige sync, verwijderlimiet 25 |
| Wanneer | Dagelijks om 03:00 |

Is het bestand niet veranderd sinds de vorige run, dan gebeurt er niets. Exporteert iemand per ongeluk een bijna leeg
bestand, dan stopt de verwijderlimiet de run voordat er iets wordt verwijderd en krijg je een mail.

### Elk uur een bestand van een webadres

| Instelling | Waarde |
| --- | --- |
| Waar | `https://intranet.example.test/wagenpark/voertuigen.csv`, met gebruikersnaam en wachtwoord |
| Wat doen | Alleen toevoegen en bijwerken, console `Westbaai` |
| Wanneer | Elk uur |

## 4. Backups

| Instelling | Voorbeeld |
| --- | --- |
| Locatie | SCP naar `backup.example.test`, map `/srv/backups/lpr`, SSH-sleutel van de applicatie |
| Volledige backup | Wekelijks, zondag 01:00, bewaar 4 |
| Incrementele backup | Dagelijks 01:00 |
| Wachtwoordzin | Bewaar die in je wachtwoordmanager: zonder kun je een backup niet terugzetten |

Herstellen op een nieuwe server in één keer:

```bash
curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash -s -- --restore
```

## 5. Installatie in één regel

```bash
# Op een Proxmox-host: template downloaden, container aanmaken en starten
bash -c "$(curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/scripts/proxmox-create-ct.sh)"

# Op een kale Debian 13-server, als root
apt-get update -qq && apt-get install -y -qq curl && \
  curl -fsSL https://raw.githubusercontent.com/rhisijmuiden/unifi-fabric-lpr-importer/main/install.sh | bash
```

De installer eindigt met het webadres, de gebruikersnaam en het wachtwoord; de rest doe je in de setupwizard in de
browser.
