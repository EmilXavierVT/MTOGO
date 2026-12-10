# Verifikation af ordreflowet

Dokumentet beskriver, hvordan hele flowet fra kunde til restaurant til kurer er verificeret i issue #63 (B28), og hvilke tests der dækker hvert acceptkriterium.

## Fuld rejse

`CheckoutIntegrationTest.fullJourneyFromCheckoutToDeliveryKeepsSavedAmountsAndBonus` kører hele flowet mod H2 med rigtige HTTP-kald og tre forskellige logins (kunde, restaurantejer, kurer):

1. Kunden opretter en ordre med godkendt betaling. Status er `PENDING`.
2. Ejeren accepterer og markerer ordren klar til levering.
3. Kureren accepterer, henter og afleverer ordren.
4. Efter levering kontrolleres status og gemte beløb fra kundens, ejerens og kurerens side.

Testen kontrollerer samtidig, at kureren på den leverede ordre er den samme, som tog ordren, og at kurerens aktive levering er tom efter afleveringen.

## Beløb

Eksemplet bruger en ordre på 100,00 kr.:

| Felt | Værdi | Regel |
| --- | --- | --- |
| Totalpris | 100,00 | Det kunden betaler |
| Nettobeløb | 80,00 | 80 % af totalprisen |
| Kommission | 4,80 | 6 % af nettobeløbet |
| Kurerbonus | 0,96 | 20 % af den sparede kommission |

Beløbene er gemt på ordren, og testen læser dem direkte fra databasen og sammenligner dem med forventningen.

## Dækning af acceptkriterierne

| Kriterium | Dækket af |
| --- | --- |
| Fuld rejse med korrekt kommission, bonus og gemte beløb | `fullJourneyFromCheckoutToDeliveryKeepsSavedAmountsAndBonus` |
| Ejerskabsgrænser, ugyldige statusskift, prisændringer, afvist betaling og afvist ordre | Eksisterende tests i `CheckoutIntegrationTest` og `CourierDeliveryIntegrationTest`, fx `restaurantRejectionIsPersistedAndCannotBeRepeated` |
| Konkurrerende tildeling og unik bonus på PostgreSQL | `DeliveryClaimPostgresConcurrencyTest` og `DeliveryBonusConcurrencyTest` |

## PostgreSQL-tests

PostgreSQL-testene kører kun, når miljøvariablen `MTOGO_COURIER_TEST_JDBC_URL` starter med `jdbc:postgresql:`. Lokalt springes de over, hvis den ikke er sat. I CI kører de mod en `postgres:17`-service i `ci.yml`, så konkurrerende tildeling og unik bonus verificeres mod en rigtig PostgreSQL-database.

Testene er:

- `DeliveryClaimPostgresConcurrencyTest.onlyOneCourierCanClaimTheSameOrderConcurrently`
- `DeliveryClaimPostgresConcurrencyTest.sameCourierCannotClaimTwoDifferentOrdersConcurrently`
- `DeliveryBonusConcurrencyTest.competingCompletionCallsEarnBonusOnlyOnce`
- `DeliveryBonusConcurrencyTest.failedCompletionRollsBackStatusAndBonusTogetherBeforeARetry`

## Kørsel

Kør `./mvnw verify` fra projektets rod.
