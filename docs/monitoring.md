# Backendens driftsdashboard

[Issue #117](https://github.com/EmilXavierVT/MTOGO/issues/117) udbygger den eksisterende
Prometheus/Grafana-opsætning. Standardvisningen består af seks nøgletal og to grafer.
Endpoint-tabellen og JVM-heap er foldet sammen, så de kan åbnes ved undersøgelse.

## Adgang og miljø

Start den lokale stack som beskrevet i [README](../README.md#overvågning-med-prometheus-og-grafana).
Åbn [MTOGO Backend](http://localhost:3001/d/mtogo-backend/mtogo-backend).
Prometheus findes på [localhost:9090](http://localhost:9090/targets).
Begge tjenester er bundet til loopback; Grafana kræver det eksisterende admin-login.

Dashboardet viser den backend, som **den pågældende Grafanas Prometheus-datakilde**
indsamler fra. Lokal Docker viser lokale data. Produktion skal åbnes gennem en
SSH-tunnel til den delte droplet, med den eksisterende SSH-adgang:

```sh
ssh -N -L 3001:127.0.0.1:3001 -L 9090:127.0.0.1:9090 jetty@<deployment-host>
```

Vælg ledige lokale porte, fx `13001` og `19090`, hvis de almindelige porte er
optaget; tilpas venstresiden af tunnelens `-L`-argumenter. Åbn da Grafana på den valgte port.
Kontrollér target-adresse og seneste scrape i den **samme** Prometheus, inden
graferne bruges som produktionsevidens. En lokal verificering dokumenterer ikke
automatisk produktion. Produktionsopsætning og delte services er beskrevet i
[deploymentvejledningen](deployment.md#compose-og-watchtower).

Grafana opdaterer data hvert **15. sekund** og de provisionerede dashboardfiler
hvert **30. sekund**. Standardperioden er de seneste 30 minutter, og tidszonen følger
browseren. Skift tilbage til en relativ periode med slutpunkt **now** for aktuelle
driftsmålinger. Ved en historisk periode gælder statuskortene periodens slutpunkt.

## Læs overblikket

| Felt | Betydning |
| --- | --- |
| Backend health | Seneste metrics-scrape: **Up**, **Down**, **Stale data** eller **No data** |
| Availability | Andel vellykkede, observerede scrapes i den valgte periode; hele backenden |
| Collection age | Sekunder siden seneste scrape-forsøg, også når forsøget fejlede |
| Traffic | Afsluttede HTTP-kald pr. sekund over de seneste fem minutter |
| Server errors | HTTP 5xx som procent af alle afsluttede kald i samme femminuttersvindue |
| p95 response | Estimeret svartid i millisekunder, som 95 % af kaldene ligger under |

Endpoint og HTTP-metode filtrerer alle HTTP-kort, grafer og endpoint-tabellen.
**All** samler de valgte ruter; en enkelt rute viser dens egen fordeling.
Status, tilgængelighed, indsamling og JVM-målinger gælder altid hele backenden.
Endpoint-tabellen viser p50, p95, p99, kald/s og 5xx-procent pr. rutemønster/metode.
Trafikgrafen viser konkrete HTTP-statuskoder; 4xx er klientfejl og indgår ikke i
kortets 5xx-procent. Farverne er visningshjælp, ikke vedtagne SLO'er eller alarmer.

Alle HTTP-punkter bruger det foregående **rullende femminuttersvindue**. Grafernes
x-akse følger dashboardets valgte periode. p50/p95/p99 beregnes fra histogram-
buckets, efter at tællernes rater er beregnet; det er estimater, ikke individuelle
request-tider. Langsomt igangværende requests medregnes først, når de afsluttes.

| Situation | Synlig forskel |
| --- | --- |
| Friske, vellykkede scrapes uden HTTP-kald | **Up**, frisk collection age, **No traffic** i trafik/p95/fejlprocent |
| Metrics-target kan ikke nås | **Down**; HTTP-kort viser **No data**, og grafer har hul |
| Seneste scrape er over 45 sekunder gammelt | **Stale data**, orange collection age, HTTP-kort viser **No data** |
| Target mangler eller har ingen aktuelle samples | **No data**, også i collection age; ingen falsk nultrafik |
| Færre end to scrapes efter opstart eller af en ny HTTP-serie | HTTP-rater viser **No data**, indtil der er nok samples; registrerede requests skjules ikke som nultrafik |
| Selve Prometheus eller datakilden er utilgængelig | Grafana viser en query-/datakildefejl; tidligere grønne værdier er ikke sundhedsevidens |

Nul kald giver ingen meningsfuld percentil eller fejlprocent. Derfor vises
**No traffic** frem for 0 ms eller 0 % på disse kort. Ved nedetid eller forældede
scrapes skjules gamle HTTP-rater, selv om deres femminuttersvindue stadig indeholder
tidligere trafik. Tilgængelighed måler metrics-targetets nåbarhed, ikke et eksternt
HTTP-uptime-SLA. Perioder uden scrape-samples er ukendte og tælles ikke som succeser.

## Kontrollér seneste indsamling

Åbn **Status → Target health** i Prometheus og kontrollér job `mtogo-backend`,
target-adresse, health, last scrape og last error. I API'et findes de samme oplysninger:

```sh
curl -fsS http://localhost:9090/api/v1/targets
curl -fsSG http://localhost:9090/api/v1/query \
  --data-urlencode 'query=up{job="mtogo-backend"}'
curl -fsSG http://localhost:9090/api/v1/query \
  --data-urlencode 'query=time() - min(timestamp(up{job="mtogo-backend"}))'
```

For et sundt aktuelt target er `up=1`, alderen normalt 0–15 sekunder og last error
tom. `timestamp(up{job="mtogo-backend"})` viser det seneste scrape-tidspunkt i
Unix-sekunder; API-resultatets ydre timestamp er selve query-tidspunktet.
Et fejlet scrape giver `up=0` og kan stadig have en frisk collection age.

## Reproducer verifikationen

Kør fra repoets rod med Docker tilgængelig:

```sh
python3 scripts/check-monitoring.py
```

Scriptet bruger samme pinnede Prometheus-image som Compose. Det validerer
konfigurationen og indsætter dashboardets **faktiske PromQL** i Prometheus' native
testformat. Forventningerne kommer fra kendte tællere og histogrammer: bl.a.
5 kald/s, 20 % 5xx og p50/p95/p99 på 500/950/990 ms. Der testes filtre, nultrafik,
counter-reset, fejlede scrapes, forældede samples og manglende targets.
Ready- og PR-verifikation kører scriptet. `check.sh quick` og `verify` bevarer
deres eksisterende kontrakt uden Docker-opstart; kør monitoring-scriptet separat lokalt.

Til en visuel kontrol: generér ufarlige lokale requests over mindst to scrapes,
vælg deres rutemønster og metode, og fold endpoint-tabellen ud. Brug et separat
fixture-target til nedetid og tomme metrics; stop ikke produktion for at teste visningen.
[Den gemte verifikation](operations/monitoring-verification-2026-12-03.md) indeholder
tidsvindue, screenshots og de observerede resultater.

Ved [belastningstest #118](https://github.com/EmilXavierVT/MTOGO/issues/118): gem
miljø, target, klientens præcise start/slut i UTC, trafik og statuskoder. Vælg samme
absolutte **From/To** i Grafana, samme endpoint/metode og samme tidszone som i
klientrapporten. Servergrafen er et rullende femminuttersestimat; et punkt tidligt i
testen inkluderer også tid før teststart. Sammenlign derfor med klientmålinger for
det samme femminuttersvindue og brug kun steady-state-punkter efter fem minutter,
hvis der ønskes vinduer, som udelukkende indeholder testtrafik. Gennemsnit af p95-værdier
er ikke det samme som testens samlede p95. Gem URL'ens `from`, `to`, `var-endpoint`
og `var-method` sammen med screenshot eller paneldata.

## Konfiguration og labels

Dashboardet versionsstyres i
`monitoring/grafana/dashboards/mtogo-backend.json`. UID, datasource og den eksisterende
JVM-heap-måling bevares. Grafana-filen skal distribueres til den eksisterende
dashboard-mount på værten; et nyt backend-image opdaterer ikke en separat bind-mount.
Bevar datasource-adgang, login, volumener og den delte Compose-konfiguration.

HTTP-labels er fortsat kun metode, registreret rutemønster og status.
Konkrete bruger-/ordre-ID'er, queryparametre og adresser bruges ikke; ukendte
ruter samles under `unmatched`. Dashboardets regex-filtre bruger Grafanas escaping
af valgte labelværdier. Alarmer indgår ikke i denne ændring.

Kilder: [Prometheus' rate og histogram-funktioner](https://prometheus.io/docs/prometheus/latest/querying/functions/),
[Prometheus' native query-tests](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/),
[Grafanas Prometheus-variabler](https://grafana.com/docs/grafana/latest/datasources/prometheus/template-variables/).
