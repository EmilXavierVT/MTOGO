# Isolerede belastningstests — #118

Testen måler API'et med rigtige login-, kunde-, restaurantejer- og budhandlinger.
En virtuel bruger styrer én komplet ordrejourney med sit eget kunde-/bud-par og
en af ti restaurantejere. Ved 1000 VU'er findes derfor **2010 syntetiske konti**.
Ordrer gentages og kan overstige 1000. Ingen almindelige driftsdata indgår.
Scenariet måler det autentificerede ordreflow; gæstecheckout fra #120 er ikke et
selvstændigt belastningsscenarie her.

## Forudsætninger og gentagelse

Runner og monitoring afvikles på Mac'en med Docker Desktop, Python 3.11+ og
Docker Compose v2. Backendens normale Java/Maven-buildmiljø bruges til kodechecks.
Runneren bygger med den eksisterende Dockerfile og bruger k6 **2.4.0**.
Den understøtter kun de administrerede teststacks; en vilkårlig API-URL eller
databaseforbindelse kan ikke angives. Fuld måling kræver en ren, committet checkout.

Alle private filer ligger under den ignorerede, adgangsbegrænsede `.loadtest/`:
state, tilfældige database-/JWT-/Grafana-hemmeligheder, fixtures, logs og rå samples.
Kopiér aldrig state, env eller fixtures ind i dokumentation eller Git.

Forbered en **frisk** lokal stack. Kommandoen viser den præcise state-fil:

```sh
python3 scripts/loadtest.py prepare --environment local
python3 scripts/loadtest.py run --state <state-fil> --profile smoke
python3 scripts/loadtest.py clean --state <state-fil>
```

Smoke gennemfører én journey og kontrollerer også PostgreSQL: leveret ordre,
leveringstider og bonus på 20 % af provisionen. Smoke og fuld måling bruger hver
sit friske datasæt. Efter relevante kodechecks og issue-commit:

```sh
python3 scripts/loadtest.py prepare --environment local
python3 scripts/loadtest.py run --state <ny-lokal-state-fil> --profile full
python3 scripts/loadtest.py report --state <ny-lokal-state-fil>
```

Åbn Grafana på [localhost:13001](http://localhost:13001/d/mtogo-backend/mtogo-backend).
Den isolerede, loopback-bundne Grafana tillader læseadgang uden login under testen.
Admin-login er `admin`; adgangskoden findes kun i den private state. Prometheus bruger
[localhost:19090](http://localhost:19090/targets). Gem billeder med de absolutte
vinduer fra rapporten, inklusive endpoint-tabellen. Rå queries og klientrapport
gemmes automatisk. Tag billeder **før** oprydning:

```sh
python3 scripts/loadtest.py clean --state <ny-lokal-state-fil>
python3 scripts/loadtest.py prepare --environment droplet --image-state <ny-lokal-state-fil>
python3 scripts/loadtest.py run --state <droplet-state-fil> --profile full
python3 scripts/loadtest.py clean --state <droplet-state-fil>
```

Droplet-forberedelsen bruger samme applikationscommit og konfiguration som den
lokale forberedelse. Images bygges til hver værts native arkitektur; ved samme
arkitektur genbruges det lokale image direkte. Den kræver den eksisterende SSH-nøgle og kendte host key.
Applikations- og workload-fingerprints skal være identiske; efterfølgende commits
med kun rapport/billeder forhindrer ikke genbrug af den målte applikationsversion.
Den afvikler headroom-kontrollen **før** upload eller oprettelse på serveren.
En afvist forberedelse efterlader kun lokal preflight-evidens. Til selvstændig kontrol:

```sh
python3 scripts/loadtest.py preflight --environment droplet
```

Hvis den eksisterende SSH-adgang har et andet brugernavn/værtsnavn eller en anden
port, kan `--ssh-target user@host --ssh-port 2222` angives ved preflight/prepare.
Host key skal allerede være kendt; HostKeyAlias peger på værtsnavnet, og strict
host-key-kontrol bevares. API-URL og database kan stadig ikke vælges frit.

Runneren genbruger én privat SSH-command-forbindelse pr. vært/bruger/port under
hver kommando og lukker den ved afslutning, også ved fejl. Den eksisterende
droplet begrænser nye SSH-forbindelser til seks inden for 30s; nye forbindelser
for hvert ressource-/containercheck ville derfor ramme firewallen. API/metrics-tunnelen
har en separat, overvåget proces og lukkes med målingen. Ingen serverregel ændres.
Mac'ens system-SSH kan stoppe med `poll: Invalid argument` ved cirka 1000 åbne
forwarding-kanaler. Kør den manuelle [SSH-regression og klientopsætning](../loadtest/ssh-forwarding.md)
før en ny fuld droplet-måling. `prepare/preflight --ssh-client /absolut/sti/ssh`
vælger en separat klient; stien gemmes i state, og version/binær-hash gemmes i
målingens miljøevidens. System-SSH erstattes ikke.
Runnerens forwarding-session verificerer desuden sin egen sshd-forælders
descriptor-kapacitet før trafik og hæver kun denne sessions soft limit til mindst
16384 inden for dens eksisterende hard limit. Før/efter-værdier gemmes i
`tunnel-session.json`; sessionsprocessen afsluttes med tunnelen. Serverens
daemonkonfiguration og andre SSH-sessioners limits ændres ikke.
Ændringer i runneren ændrer workload-fingerprintet: forbered en frisk lokal
reference før næste par af fulde målinger; gamle state-filer får ingen undtagelse.

Bygning, headroom-observation, databaseoprettelse og monitoring-opstart ligger
uden for de ca. 20 minutters måling. Fuld belastning køres manuelt.
Pausen anvendes ét sted efter hvert HTTP-kald, også ved fejl og efter skift til
observation. En manuel regression af den faktiske journey-modul kontrollerer,
at failed-journey-restart og observation ikke tilføjer en ekstra pause:

```sh
node --experimental-vm-modules loadtest/check-cadence.mjs
```

## Handlinger og profil

Journeys bruger disse registrerede rutemønstre:

| Rolle/handling | Metode og rute |
|---|---|
| Login, alle roller; JWT genbruges | POST /api/auth/login |
| Restaurantliste og menuer | GET /api/restaurants; GET /api/restaurants/{restaurantId}/menus |
| Adressesøgning | GET /api/customer/addresses |
| Checkout med godkendt simuleret betaling | POST /api/customer/orders |
| Ordrehistorik og bekræftelse | GET /api/customer/orders; GET /api/customer/orders/{orderId} |
| Ejerens liste, accept og klargøring | GET /api/owner/orders; POST /api/owner/orders/{orderId}/accept; POST /api/owner/orders/{orderId}/ready |
| Ledige ordrer og aktiv levering | GET /api/courier/orders/available; GET /api/courier/delivery/active |
| Tildeling, afhentning og levering | POST /api/courier/orders/{orderId}/delivery/accept; .../pickup; .../delivered |

Der ventes ét sekund efter hvert kald. Hver VU logger ind ved første behov og
genbruger tokens. Loginfejl registreres; efterfølgende iterationer kan prøve login
igen. Alle requests har 30s timeout og følger ingen redirects. HTTP-status, JSON,
ID'er, statusovergange, vare, pris, adresse og bonus kontrolleres.

En fejlet mutation genforsøges aldrig automatisk. VU'en registrerer en ufuldstændig
journey og går over til observation af historik/aktiv levering. Det undgår dubletter
ved timeout med ukendt udfald. Quarantine-tælleren og faldende gennemførte journeys
skal indgå i fortolkningen; observationstrafik er ikke gennemførte bestillinger.
Drain kan afbryde igangværende journeys; disse tælles som unfinished.

| Mål | Optrapning | Hold |
|---:|---:|---:|
| 1 VU | — | 3m |
| 10 VU | 1m | 2m |
| 100 VU | 1m | 2m |
| 500 VU | 1m | 2m |
| 1000 VU | 1m | 6m |
| 0 VU | 1m | — |

k6 tillader op til 30s til afslutning af en iteration ved nedtrapning/stop.
Den faktiske samtidighed gemmes; konfigurerede 1000 VU'er betyder ikke, at alle
har afsluttet login eller gennemført en ordre. Dette er en lukket workload:
langsommere svar sænker gennemløbet. Den dokumenterer ikke en fast ankomstrate.

## Datasæt, isolation og ressourceværn

Runneren opretter 1000 kunder, 1000 bud, 10 ejere, 10 restauranter, 30 menuer og
150 produkter med pris 100 DKK. Konti har `@loadtest.invalid` og bcrypt cost 12.
Hver VU har en fast restaurant/varefordeling. Ordrer oprettes gennem det rigtige
API. Den registrerede fixture-adresse er syntetisk: Testvej 1, 9999 Testby.

En separat PostgreSQL 17 starter med applikationens normale Flyway-migrationer.
Testdatabasens navn er `mtogo_loadtest`; en ekstra tabel indeholder kørslens
unikke marker. Container-/netværks-/volumenlabels, image-ID, loopback-porte,
forbindelsesindstillinger og markeren kontrolleres før trafik og sletning.
Oprydning gemmer en sidste audit og sletter kun denne stacks data.

Applikationsstakken har sit eget Docker-bridge-netværk og publicerer kun API/metrics
på loopback. `MTOGO_ADDRESS_BASE_URL=http://address/` peger på en lille nginx
fixture, der leverer søge- og adressekontrakten. Standardkonfigurationen i
applikationen er stadig `https://adressevaelger.dk/`. Adressekvalitet og den
offentlige tjenestes latency måles ikke her. Frontend/browser-rendering indgår ikke.

| Service | CPU | RAM og samlet RAM+swap |
|---|---:|---:|
| Backend | 0,5 | 384 MiB |
| PostgreSQL | 0,25 | 128 MiB |
| Adressefixture | 0,1 | 32 MiB |

Backendens JVM bruger `MaxRAMPercentage=50`; øvrig adfærd og SQL-logging følger
den byggede applikation. k6 og en separat Prometheus/Grafana kører på Mac'en.
Remote API/metrics føres gennem eksklusive SSH-loopback-tunneler. Ingen almindelig
Compose, database, Grafana eller Watchtower-konfiguration ændres.

Før opstart observeres værten i mindst 60s: mindst 896 MiB tilgængelig RAM i alle
samples og under 40 % gennemsnitlig CPU. Lokalt måles Docker Desktop-VM'en.
Under måling stopper runneren trafik og test-backend/adressefixture ved:

- RAM under 256 MiB i mindst 15s.
- CPU over 90 % i mindst 30s.
- OOM/stoppet testcontainer eller mistet SSH-tunnel.
- Tre på hinanden følgende fejlede healthchecks af den eksisterende produktionsbackend.

Disse er ressourceværn på en delt vært, ikke svartids-SLO'er. En afvist/afbrudt
kørsel gemmes ærligt; manglende niveauer eller remote-evidens er fortsat uafklaret.

Til automatisk billed-evidens kan en valgfri, lokal Playwright-installation bruges:

```sh
npm install --prefix .loadtest/browser-tools playwright@1.65.2 --no-audit --no-fund
.loadtest/browser-tools/node_modules/.bin/playwright install chromium
node loadtest/capture-grafana.mjs <state-fil>
```

Helperen logger ind med den private Grafana-adgangskode uden at skrive den i
output og gemmer overblik, endpoint-tabel og præcise URL'er i kørselsmappen.

## Rapport og sammenligning med Grafana

`report.md`, `summary.json` og `endpoints.csv` viser antal, p50/p95/p99, RPS,
fejlrate, statuskoder og fejltyper pr. endpoint/metode/niveau. Percentiler beregnes
af de individuelle samples med lineær interpolation. Klientens vægtidsmåling
inkluderer forbindelsesoprettelse; timeouts og fejlsvar er med. Succesfordelingen
vises separat. Rå `api_latency_ms` er k6's HTTP-varighed uden forbindelsesoprettelse.
Ingen fejlede 200-svar skjules som succeser. Under 100 samples markeres p99 som svag.
Timeout censurerer den langsomme hale omkring 30s; requests kan stadig arbejde på
serveren efter klientens timeout. Det er ikke evidens for en maksimal serversvartid.

Prometheus scraper samme testbackend hvert 15. sekund. `prometheus.json` gemmer
status-rater, p50/p95/p99 og target-status ved hvert nået holds afslutning.
`rolling_5m` i summary indeholder klientfordelingen for de samme foregående 300s.
De første vinduer kan også omfatte klargøring/healthchecks uden klientsamples;
de korte holds servervinduer overlapper tidligere niveauer. De sidste fem minutter
af det afsluttende seksminutters hold er et rent 1000-VU-vindue.
Nye endpoint-serier kræver mindst to scrapes. Deres første requests kan mangle i
rate-estimater, fordi Prometheus ikke har en sample fra før tællerens første stigning.

Serverhistogrammer er bucket-estimater for afsluttede kald i backendens request
logger. De indeholder ikke klientens netværk, forbindelse eller SSH-overhead;
transportfejl uden serversvar ses kun på klienten. Grafanas 5xx-kort tæller ikke
4xx eller fejl i JSON/forretningskontrol. GET / indeholder healthchecks.
Percentiler må ikke gennemsnitsberegnes mellem endpoints eller perioder.
Det aktuelle classic histogram har sidste endelige bucket ved 10s. Ligger en
percentil i +Inf-bucket, returnerer histogram_quantile grænsen 10s; det er ikke en
bevist maksimal svartid. De rå bucket-rater gemmes sammen med query-resultaterne.

Miljørapporten registrerer commit, source-hash, image-ID'er, CPU/RAM, arkitektur,
Docker-version og emulering. Runneren vælger native ARM64 på Mac og native AMD64
på en x86-droplet. Den første emulerede AMD64-kørsel blev OOM-stoppet ved seks VU'er
under den aftalte RAM-grænse og gemmes som separat fejlforsøg. Værterne giver
fortsat ikke en ren sammenligning af hardwarekapacitet.
Containerressourcer, host-RAM/CPU, order states og ufuldstændige journeys bruges
til at finde mulige flaskehalse. Årsager kræver evidens og beskrives ellers som hypoteser.

[Målingen fra 3. december 2026](operations/loadtest-2026-12-03.md) indeholder
resultater, Grafana-billeder, pool-timeouts, audit og den afviste remote-preflight.
[Nyt droplet-forsøg 5. december](operations/loadtest-2026-12-05-droplet-preflight.md)
blev fortsat afvist før trafik: utilstrækkelig ledig RAM og ustabil SSH-adgang.

[Det korrigerede målepar fra 7. december](operations/loadtest-2026-12-07.md) gennemførte hele den strikte profil til 1000 VU’er i begge native miljøer med samme applikation/workload og PostgreSQL 17.12. Rapporten indeholder fejl, ufuldstændige journeys, præcise Grafana-vinduer, ressourceforbrug og verifikation af genstart/oprydning. Tidligere afviste og afbrudte forsøg er adskilt fra det endelige målepar.

[Opfølgende performanceundersøgelse (#122)](operations/auth-performance-2026-12-07.md) isolerer login/connection-pool-fejlen, måler CPU- og admission-control-prototyper og viser en separat fejl i testens session-recovery. De oprindelige målinger bevares med deres faktiske workload.

Kilder: [k6 ramping VUs](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/ramping-vus/),
[k6 HTTP-målinger](https://grafana.com/docs/k6/latest/using-k6/metrics/reference/),
[lukkede workloads](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/),
[Prometheus histogram_quantile](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile),
[MTOGO monitoring](monitoring.md).
