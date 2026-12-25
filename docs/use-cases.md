# What you can use it for

Nederlandse versie: [use-cases.nl.md](use-cases.nl.md). Worked examples: [examples.md](examples.md).

The License Plate Importer keeps one list of vehicles and makes sure every UniFi console in your UniFi Fabric knows
them. Each vehicle becomes a UniFi Access user with its license plate as credential, so UniFi Protect's license plate
recognition (LPR) opens the gate or barrier for it at every location, without anybody typing plates into each console
by hand.

> All company names, plates, addresses and keys in this documentation are made up.

## Typical situations

### A fleet that drives between several sites

A transport company has three depots, each with its own UniFi console, camera with LPR and gate. Trucks are assigned
to one depot but regularly load and unload at the others. Without this application, a new truck has to be added to
three consoles by hand, and a sold truck has to be removed from three consoles too, which is easily forgotten.

With the importer, the planning or fleet system delivers the list once (CSV or API) and the truck is registered on all
three consoles. The vehicle list shows per console whether the plate is present, so a missing registration is visible
at a glance.

### The fleet system is the source of truth

The fleet or transport management system (for example Lobster, an ERP or a planning tool) already knows which vehicles
are in service. It pushes the list to the REST API, or drops an export file that the importer fetches on a schedule.
With **full sync**, vehicles that are no longer in the list (sold, end of lease) are removed from every console as
well, but only within the departments in that list, so other departments are never touched. A safety limit stops a
scheduled full sync that would remove more vehicles than expected.

### One-off migration or clean-up

You already registered plates by hand on some consoles and want them in one place. **Read consoles** imports what is
already there, **Adopt** links existing Access users to the vehicle list, and from then on the importer keeps the
consoles in step. The statistics page shows per console how many vehicles are present, missing, or on the console
but not in the app.

### Departments and sub-contractors with their own access

Vehicles are grouped by department and location (group = department + location, for example
`Distribution Northport`). In UniFi Access you can give each group its own doors and schedules, for example the
service vans of one department only at their own depot, while the line-haul trucks may enter everywhere. An import can
be limited to some consoles, and a scheduled import can take only the rows of certain locations or departments.

### Temporary vehicles

Rental trucks, a replacement vehicle during maintenance or a sub-contractor for a project: add them with a CSV or an
API call, and remove them with one `DELETE` call or the next full sync. Every addition and removal is in the audit log
with the user or API key that did it.

## What it does not do

- It does not replace UniFi Protect or Access: recognition, door rules and schedules stay in UniFi.
- It does not use the UniFi cloud (Site Manager / Fabric API), because that has no license plate endpoints. It talks to
  each console's local UniFi Access API on port 12445.
- It does not manage people, cards or PIN codes; only vehicles with a plate.

## Who uses which part

| Role | Uses |
| --- | --- |
| Fleet or planning staff | CSV import wizard, vehicle list, statistics |
| Supplier of the fleet system (e.g. Lobster) | [REST API](api.md) with an API key |
| IT administrator | Consoles, scheduled imports, users and SSO, mail, backups, updates |
| Gatehouse or security | Read-only vehicle list: is this plate known, and on which console? |

## Requirements in short

- A Debian 13 server, VM or Proxmox container (2 cores, 2 GB RAM, 8 GB disk is plenty).
- UniFi Access 3.3.10 or newer on every console (4.3.33 or newer recommended), with an API token.
- The server reaches every console on TCP 12445 (HTTPS).
- For deliveries over the internet: HTTPS on the application or a VPN, and an IP allowlist on the API key.

See the [manual](manual.md) for installation and every screen, and [examples.md](examples.md) for CSV files, API calls
and scheduled imports you can copy.
