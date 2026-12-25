# Waarvoor je het kunt gebruiken

English version: [use-cases.md](use-cases.md). Uitgewerkte voorbeelden: [examples.nl.md](examples.nl.md).

De License Plate Importer houdt één lijst met voertuigen bij en zorgt dat elke UniFi-console in je UniFi Fabric ze
kent. Elk voertuig wordt een UniFi Access-gebruiker met het kenteken als credential, zodat de kentekenherkenning (LPR)
van UniFi Protect op elke locatie de poort of slagboom opent, zonder dat iemand kentekens met de hand in elke console
hoeft in te tikken.

> Alle bedrijfsnamen, kentekens, adressen en sleutels in deze documentatie zijn verzonnen.

## Typische situaties

### Een wagenpark dat tussen meerdere locaties rijdt

Een transportbedrijf heeft drie depots, elk met een eigen UniFi-console, LPR-camera en poort. Vrachtwagens horen bij
één depot, maar laden en lossen regelmatig bij de andere. Zonder deze applicatie moet een nieuwe vrachtwagen met de
hand op drie consoles worden toegevoegd, en een verkochte vrachtwagen ook van drie consoles worden verwijderd, wat
makkelijk wordt vergeten.

Met de importer levert het planning- of wagenparksysteem de lijst één keer aan (CSV of API) en staat de vrachtwagen
op alle drie de consoles. De voertuigenlijst toont per console of het kenteken aanwezig is, zodat een ontbrekende
registratie direct opvalt.

### Het wagenparksysteem is leidend

Het wagenpark- of TMS-systeem (bijvoorbeeld Lobster, een ERP of een planningspakket) weet al welke voertuigen in
dienst zijn. Het stuurt de lijst naar de REST API, of zet een exportbestand klaar dat de importer volgens schema
ophaalt. Met **volledige sync** worden voertuigen die niet meer in de lijst staan (verkocht, lease afgelopen) ook van
alle consoles verwijderd, maar alleen binnen de afdelingen in die lijst, zodat andere afdelingen nooit worden geraakt.
Een veiligheidslimiet stopt een geplande volledige sync die meer voertuigen zou verwijderen dan verwacht.

### Eenmalige migratie of opschoning

Je hebt al kentekens met de hand op sommige consoles gezet en wilt ze op één plek hebben. **Consoles uitlezen** haalt op
wat er al staat, **Overnemen** koppelt bestaande Access-gebruikers aan de voertuigenlijst, en vanaf dan houdt de
importer de consoles gelijk. De statistiekenpagina toont per console hoeveel voertuigen aanwezig zijn, ontbreken of
wel op de console staan maar niet in de app.

### Afdelingen en onderaannemers met eigen toegang

Voertuigen worden gegroepeerd op afdeling en standplaats (groep = afdeling + standplaats, bijvoorbeeld
`Distributie Noordhaven`). In UniFi Access geef je elke groep eigen deuren en tijden, bijvoorbeeld de servicebussen van
één afdeling alleen op hun eigen depot, terwijl de lijnvrachtwagens overal in mogen. Een import kan worden beperkt tot
een paar consoles, en een geplande import kan alleen de regels van bepaalde standplaatsen of afdelingen nemen.

### Tijdelijke voertuigen

Huurvrachtwagens, een vervangend voertuig tijdens onderhoud of een onderaannemer voor een project: voeg ze toe met een
CSV of een API-aanroep, en verwijder ze met één `DELETE`-aanroep of bij de volgende volledige sync. Elke toevoeging en
verwijdering staat in het auditlog met de gebruiker of API-sleutel die het deed.

## Wat het niet doet

- Het vervangt UniFi Protect of Access niet: herkenning, deurregels en tijden blijven in UniFi.
- Het gebruikt de UniFi-cloud (Site Manager / Fabric API) niet, want die heeft geen kentekenendpoints. Het praat met de
  lokale UniFi Access API van elke console op poort 12445.
- Het beheert geen personen, passen of pincodes; alleen voertuigen met een kenteken.

## Wie gebruikt welk deel

| Rol | Gebruikt |
| --- | --- |
| Wagenpark- of planningsmedewerker | CSV-importwizard, voertuigenlijst, statistieken |
| Leverancier van het wagenparksysteem (bijv. Lobster) | [REST API](api.nl.md) met een API-sleutel |
| IT-beheerder | Consoles, geplande imports, gebruikers en SSO, mail, backups, updates |
| Portier of beveiliging | Alleen-lezen voertuigenlijst: is dit kenteken bekend, en op welke console? |

## Eisen in het kort

- Een Debian 13-server, VM of Proxmox-container (2 cores, 2 GB RAM, 8 GB schijf is ruim voldoende).
- UniFi Access 3.3.10 of nieuwer op elke console (4.3.33 of nieuwer aangeraden), met een API-token.
- De server bereikt elke console op TCP 12445 (HTTPS).
- Voor aanleveringen via internet: HTTPS op de applicatie of een VPN, en een IP-allowlist op de API-sleutel.

Zie de [handleiding](manual.nl.md) voor de installatie en elk scherm, en [examples.nl.md](examples.nl.md) voor
CSV-bestanden, API-aanroepen en geplande imports om over te nemen.
