# Dashboardverifikation — 3. december 2026

Issue: [MTOGO #117](https://github.com/EmilXavierVT/MTOGO/issues/117).
Den versionsstyrede kandidat blev kontrolleret i **Grafana 13.3.2** mod
**Prometheus 3.16.0**. Browserkontrollen brugte Chromium med 1440 × 1100 viewport.
Der blev ikke genereret belastning eller simuleret nedetid i produktion.

## Kendt lokal trafik

Miljø: den eksisterende lokale Docker-backend på `localhost:7070`, indsamlet af
lokal Prometheus på `localhost:9090`. En separat, midlertidig Grafana på loopback
viste kandidatens provisionerede dashboard mod samme Prometheus. Kun denne lokale
test-Grafana havde anonym læseadgang; den eksisterende Grafanas login blev bevaret.

Trafikken løb **10:34:07.286–10:34:48.677 UTC**
(11:34:07–11:34:48 Europe/Copenhagen):

| Requests | Resultat | Observeret label |
| --- | --- | --- |
| 20 × `GET /` | HTTP 200 | `method=GET`, `route=/` |
| 20 × `GET /api/restaurants/1170001/menus` | HTTP 401 uden login | `method=GET`, `route=/api/restaurants/{restaurantId}/menus` |
| 20 × `POST /api/auth/login` med tomt JSON-objekt | HTTP 401 | `method=POST`, `route=/api/auth/login` |

Ingen bruger blev oprettet, og ingen ordre eller restaurant blev ændret.
Prometheus viste tælleren for menus-ruten gå fra **8 til 28**, og login-rutens
POST-tæller fra fraværende til **20**. `/` indeholdt desuden almindelige healthchecks.
De rå query-resultater og tidsstempler er gemt i
[evidensfilen](monitoring-verification-2026-12-03.json).

Screenshots bruger det absolutte vindue **10:29:27.286–10:35:08.677 UTC**
(`from=1796293767286`, `to=1796294108677`). Slutpunktet tillader den næste scrape
efter sidste request. HTTP-punkterne bruger fortsat rullende femminuttersvinduer;
dette er en funktionskontrol, ikke en steady-state-belastningstest.

![Overblik med seks kort og to grafer](../images/monitoring-overview.png)

Endpoint-tabellen viste separate GET- og POST-rækker med kald/s, 5xx-procent og
p50/p95/p99 i millisekunder. Ved menus-ruten var estimaterne ca. **2,63 / 5,00 /
22,00 ms**. 401-svarene blev vist som klientfejl i trafikgrafen og gav korrekt
**0 % serverfejl**.

![Endpoint-tabellen med kendt trafik](../images/monitoring-endpoints.png)

Valg af `/api/restaurants/{restaurantId}/menus` og `GET` blev kontrolleret i den
renderede Grafana, inklusive rutemønstrets klammer. Kun den valgte rute/metode
blev vist; status og tilgængelighed blev ved med at dække hele backenden.
JVM-rækken kunne åbnes og viste den bevarede heap-graf.

![Endpoint- og metodefilter](../images/monitoring-filtered.png)

## Nultrafik og indsamlingsfejl

Et separat Docker-netværk med en fixture-exporter, Prometheus på loopback-port
39090 og Grafana på 3302 blev brugt til fejltilstandene. Exporteren udsendte en
JVM-gauge uden HTTP-tællere. Den normale lokale backend og produktionsbackenden
blev ikke stoppet.

| Fixture | Forventet visning |
| --- | --- |
| Friske vellykkede scrapes, ingen HTTP-serier | **Up**, frisk collection age og **No traffic** i trafik/fejlprocent/p95 |
| Fixture-exporteren stoppet, næste scrape fejler | **Down**, frisk collection age og **No data** i HTTP-kortene |
| Tom Prometheus uden backend-target | **No data** i både status, collection age og HTTP-kort |
| Fixture-scrapeinterval sat til 2m, sample over 45s gammelt | **Stale data**, orange alder og **No data** i HTTP-kort |

Missing-target-kontrollen brugte en tom Prometheus, så tidligere samples ikke
kunne forveksles med friske data. Ved fjernelse af et eksisterende target kan
Prometheus' staleness-markering være forsinket; collection age afslører mellemtiden.

![Sund indsamling uden trafik](../images/monitoring-no-traffic.png)
![Utilgængeligt metrics-target](../images/monitoring-down.png)
![Manglende target-data](../images/monitoring-missing.png)
![Forældede samples](../images/monitoring-stale.png)

## Automatiske query-kontroller

`python3 scripts/check-monitoring.py` består med **16 scenarier og 58 assertions**.
Der evalueres dashboardets faktiske queries i Prometheus' native engine, inklusive:

- Endpoint/metode-isolation: **5 kald/s**, **20 % 5xx**, p50/p95/p99 **500/950/990 ms**.
- En anden rute/metode med **10 kald/s** og ingen 5xx-serie giver **0 %**, uden at
  fejlprocenten afhænger af, om en fejlserie nogensinde er oprettet.
- Fraværende HTTP-serier og uændrede tællere giver **No traffic** ved sund indsamling.
- Gamle HTTP-rater vises ikke som aktuelle ved failed/stale/missing scrapes.
- Availability beregnes fra kendte succes-/fejlscrapes i den valgte periode.
- Counter-reset giver fortsat positiv korrekt rate; ét scrape er utilstrækkeligt
  til at vise en bekræftet nulrate. Det gælder også en ny HTTP-serie på en etableret,
  sund backend: en første tæller på 20 giver **No data** under indsamling, også når
  en anden etableret serie har nul trafik.

## Produktionsadgang

Ved read-only-kontrol **3. december kl. 10:37:30 UTC** var produktionsjobbet
`mtogo-backend` **up**, target `mtogo-backend:9464`, last error tom og intervallet
15 sekunder. Produktions-Grafana svarede med database **ok**, version **13.3.2**.
Begge blev læst på droplettens loopback gennem den eksisterende SSH-adgang.

Dashboardets driftsfil er
`/home/jetty/deployment/monitoring/grafana/dashboards/mtogo-backend.json` og er
root-ejet. Den skal opdateres med den leverede JSON efter Takt-verifikation;
backend-image-publicering distribuerer ikke denne bind-mount. Bevar en privat kopi
af den tidligere fil, og kontrollér efter filopdateringen, at Grafanas provisionerede
UID `mtogo-backend` indeholder den nye endpoint-/metodefiltrering og de seks kort.
Der kræves ingen ændring i backend, database, login, datasource eller Compose.
Se [driftsvejledningen](../monitoring.md) for adgang og kontrol af seneste indsamling.
