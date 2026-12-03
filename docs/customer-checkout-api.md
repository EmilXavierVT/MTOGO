# Kundens checkout og ordrebekræftelse

B18 / [issue #52](https://github.com/EmilXavierVT/MTOGO/issues/52). Gæster udelader Authorization-headeren ved checkout og viser bekræftelsen fra 201-svaret direkte. En indlogget kunde sender sit CUSTOMER-token og kan genindlæse ordren fra sin historik.

Webappen bruger sin eksisterende samme-origin `/api`-proxy til backend. Branchens appkonfiguration følger den aktuelle CORS-konfiguration fra `main`. Integrationstestene sender en realistisk `Origin`-header gennem login og checkout.

## Opret ordre

`POST /api/customer/orders` modtager:

```json
{
  "restaurantId": "restaurantens UUID",
  "products": [{ "productId": "rettens UUID", "quantity": 2 }],
  "name": "Kundens navn",
  "phone": "12345678",
  "email": "kunde@example.com",
  "addressId": "verificeret adresse-UUID fra adresseopslaget",
  "acceptedTotal": 100.00,
  "simulatedPaymentResult": "APPROVED"
}
```

Gæster skal sende navn, e-mail, telefon og leveringsadresse. For indloggede kunder bruges kontoens e-mail, hvis feltet udelades.

Priser og accepteret total er DKK inklusive moms. Frontend summerer i hele øre. Backend kontrollerer fortsat restaurant, antal, tilgængelighed og aktuelle priser før den lokale betalingssimulation.

Leveringsadressen verificeres i adresseregistret ved hver bestilling. Se
[adressekontrakten](delivery-addresses.md) for søgning, valg, fejl og den midlertidige
kompatibilitet med ældre klienters `address`-felt. Ordresnapshottets `deliveryAddress`
indeholder registrets adressebetegnelse.

`201` returnerer `id`, `status`, `total`, `orderTime`, `restaurant` (`id`, `name`, `address`), `customerName`, `customerPhone`, `deliveryAddress` og `lines`. Hver linje indeholder `productId`, `productName`, `quantity`, `unitPrice` og `lineTotal`. Succes giver `PENDING` (afventer restaurant), tømmer kurven og åbner ordrebekræftelsen. Ingen reel betaling foretages.

## Fejl og ny prisaccept

- `409` med `code: "PRICE_CHANGED"` indeholder `updatedTotal` og `products` med `productId`, `productName` og `unitPrice`. Frontend opdaterer de viste linjer og totalen. Kunden skal markere en ny prisaccept og aktivt indsende igen. Der sker ingen automatisk genbestilling; endnu en prisændring kræver endnu en accept.
- `409` for en utilgængelig ret eller `404` for en slettet ret indeholder `code: "PRODUCT_UNAVAILABLE"` og `productId`. Retten identificeres med navn i UI og kan fjernes fra kurven. Betaling er blokeret, indtil den berørte ret er fjernet.
- `402` betyder afvist betalingssimulation. Ingen ordre eller ordrelinjer gemmes. Kurv og leveringsoplysninger bevares, så kunden kan forsøge igen.
- `401`/`403` kræver en gyldig kundekonto. Validerings- og forbindelsesfejl vises i formularen. En forbindelsesfejl alene beviser ikke, om serveren nåede at gemme ordren.

Fejlobjekter beholder et læsbart `error`-felt. Formularen deaktiveres under et igangværende kald for at forhindre samtidige indsendelser fra samme visning.

## Genindlæs bekræftelse

`GET /api/customer/orders/{orderId}` returnerer samme ordresvar for den indloggede kundes egen ordre. En ukendt ordre og en anden kundes ordre giver begge `404`; andre roller giver `403`, og ugyldigt UUID giver `400`. Svar med ordreoplysninger bruger `Cache-Control: no-store`.

Bekræftelsessiden bruger kun GET. Den opretter aldrig en ny ordre ved genindlæsning og henter produktnavne, priser, antal og leveringsoplysninger fra det gemte ordresnapshot. Senere menu- og profilændringer påvirker derfor ikke disse oplysninger. Ordrestatus læses fra den eksisterende ordre. En samlet ordrehistorik tilhører B23 / #58.

## Verifikation

`CheckoutIntegrationTest` afprøver HTTP-kald mod Javalin og en isoleret H2-database med produktionsentiteterne: prisaccept, utilgængelige/slettede retter, afvist simulation, gemte snapshots, gentagne GET-kald og rolle-/ejerskabsgrænser. Kør med Java 17:

```sh
mvn --batch-mode --no-transfer-progress verify
```

Frontend verificeres med `npm test`, `npm run lint` og `npm run build`. Testene omfatter gentagne prisændringer, bevarede formularoplysninger, fjernelse af utilgængelige retter, samtidige klik, beløb i hele øre og genindlæsning af ordrebekræftelsen.

## Language-independent saved orders

Order lines additionally return nullable `productNameEn`. Checkout snapshots it
from the dish alongside the existing base `productName` and prices. Confirmation
and history can switch display language without fetching today's menu; later dish
edits do not alter either saved name or the saved prices. Older orders use their
existing base name when the English snapshot is null.

Order and courier restaurant objects additionally return nullable `nameEn`.
Expected API errors retain the existing `error` sentence for older clients and add
a stable `code`. The frontend maps codes such as `INVALID_CREDENTIALS`,
`ACCOUNT_EXISTS`, `INVALID_REQUEST`, `SIGN_IN_REQUIRED`, `ACCESS_DENIED`,
`ORDER_ASSIGNED`, `ACTIVE_DELIVERY` and `NOT_READY` to dictionary messages. Existing
checkout codes `PRICE_CHANGED` and `PRODUCT_UNAVAILABLE` are unchanged. Unknown
failures use the frontend's translated general error.
