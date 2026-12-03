# Verified delivery addresses

[Backend #116](https://github.com/EmilXavierVT/MTOGO/issues/116) supplies the address
contract for [frontend #22](https://github.com/EmilXavierVT/MTOGO-Front/issues/22).
Guests can search and check out without an Authorization header. Responses return `Cache-Control: no-store`.

## Search and selection

`GET /api/customer/addresses?q=Sortemosevej%2010%203450` searches the current
Danmarks Adresseregister data through KDS' Adressevælger. Queries contain 3–73
characters. A shorter query returns an empty list; a longer query returns 400.
Results have this shape:

```json
[
  {
    "id": "c394076c-e0a8-46d8-87c2-9df0b2d19e04",
    "label": "Sortemosevej 10, 3450 Allerød",
    "selectable": true
  }
]
```

Only `selectable: true` identifies a complete DAR address. Other results narrow
the search to a street, postcode or house number; choosing one updates the search
text and requires a further search. The customer may need to add floor and door.
No results is a successful empty list, rather than a registry outage.

Frontend must clear the selected ID whenever the user changes the text. Pay stays
disabled until a complete address is selected. Send that `addressId` in the
existing `POST /api/customer/orders` body; `address` is unnecessary for new clients.
Never treat a suggestion or client-supplied label as checkout verification.

## Verification and snapshots

Checkout resolves `addressId` again using `/adresser/{id}`. The address and its
house number must both be current (DAR status 3, with no end of effect or
registration), and the house number must include street, house number, postcode
and town. Unknown, provisional, retired, incomplete and malformed IDs are rejected.
The saved `deliveryAddress` comes exclusively from the registry's canonical
`adressebetegnelse`, including any floor and door. Any accompanying client `address`
is ignored when `addressId` is supplied.

Older clients can still send `address` without an ID. The backend requires a
unique match from Adressevask (code 1000, current address), then performs the same
ID verification. This supports the backend-first rollout without accepting street
names or invented addresses. It does not relax frontend #22's explicit selection
requirement.

Registry requests finish before a checkout transaction opens or product locks are
taken. Every verification failure leaves orders and order lines untouched.
Order confirmation, history, restaurant and courier flows use the existing saved
`deliveryAddress`; reading an order does not contact the registry or rewrite an old
snapshot. Existing orders are preserved without being retroactively verified.

| HTTP | `code` | Frontend behavior |
| --- | --- | --- |
| 400 | `ADDRESS_INVALID` | Ask the customer to select a complete address again. Keep the cart and contact details. |
| 400 | `INVALID_REQUEST` | Ask for a shorter search (maximum 73 characters). |
| 503 | `ADDRESS_LOOKUP_UNAVAILABLE` | Explain that address verification is temporarily unavailable. Allow retry; retain the cart and selection. |

Errors include a readable English `error` field. Frontend translates the stable
codes into Danish and English. Network failures, timeouts, unsuccessful upstream
responses and invalid JSON fail closed. Requests have a four-second timeout.

## Registry configuration

Production uses `https://adressevaelger.dk/`. Set `MTOGO_ADDRESS_TOKEN` on the backend
when KDS introduces personal tokens. Until then, the default is the public
`adressevaelger123` value recommended by KDS; it is not a private credential.
Compose forwards this variable. No registry token is sent to the browser.

DAWA was closed on 1 October 2026. This implementation uses its current official
replacement rather than a commercial compatibility service. The registry updates
from DAR daily, so a newly registered address may appear the following day.

Sources, checked 2 December 2026:

- [KDS Adressevælger overview](https://confluence.kds.dk/spaces/ADV/overview)
- [Search parameters and result types](https://confluence.kds.dk/pages/viewpage.action?pageId=244318431)
- [Lookup by ID and DAR fields](https://confluence.kds.dk/pages/viewpage.action?pageId=246743156)
- [Adressevask and its match codes](https://confluence.kds.dk/display/ADV/Adressevask)
- [Current token requirements](https://confluence.kds.dk/display/ADV/Brugerstyring)
