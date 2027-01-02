# Retail price findings: joystickBitV2Kit assembly

**Superseded price status:** the later manufacturer catalog lookup verified the kit at $15.90 USD. Combined with the $16.50 board below, the total is $32.40 USD. See [controller_price_verified.md](controller_price_verified.md); the unsuccessful kit lookup notes below are historical.

Observed 2027-01-02 UTC (local research session date 2027-01-01). No hardware JSON or code changed.

## Confirmed current retail board price

| Component | Retailer / exact identifier | Quantity | Observed unit price | Stock |
| --- | --- | --- | --- | --- |
| micro:bit v2 Board; board-only, accent colour may vary | SparkFun, SKU/MPN **DEV-17287**, storefront productId **4225** | **1** | **USD 16.50** | **In stock** |

Source: https://www.sparkfun.com/micro-bit-v2-board.html

Successful HTTP 200; retrieval timestamp and literal relevant text are in `price_sparkfun_DEV-17287_excerpt.txt` (lines 1–8). Raw page saved in `price_sparkfun_DEV-17287.html`. Page visibly states `$16.50`, `In stock`, and `This micro:bit v2 is only the board and does not include cables or power sources.` Its structured offer explicitly has `priceCurrency: USD`, `price: 16.5`. This is the individual-board retail offer, not a quantity-discount rate. Shipping/taxes were not quoted or calculated.

## Exact controller kit remains unpriced

Requested identity: ELECFREAKS micro:bit joystick:bit V2 KIT, EF08231 board, **grip-equipped** kit (manufacturer documentation calls this V2 Plus). Do not substitute a bare-board joystick, another controller, or a generic gamepad.

Requested manufacturer listing:
https://shop.elecfreaks.com/collections/all/products/elecfreaks-micro-bit-joystick-bit-v2-kit

**No verified kit price, currency, retail variant ID, stock status, or exact retail package contents was obtained.** No amount from the blocked manufacturer listing is claimed. In particular, whether this exact retail KIT includes a micro:bit remains unconfirmed; images of an installed board are not package-content evidence. Existing manufacturer documentation in this directory establishes physical identity, not current sale contents. The football-kit lesson is a different bundle and cannot establish standalone KIT contents.

Required assembly accounting is **1 controller KIT + 1 micro:bit board**. The verified board subtotal is **USD 16.50**. The complete assembly price is **unresolved**, not USD 16.50 and not zero. Once a controller KIT offer explicitly excluding micro:bit is verified, its price can be added once. If a seller's selected variant includes a micro:bit, do not add a second board; use or select an excluding-board variant to preserve the requested 1+1 component accounting.

## Retrieval limitations and rejected alternatives

These are attempted URLs and observed errors, not proof that a guessed retailer product slug is valid:

| URL | Outcome |
| --- | --- |
| https://shop.elecfreaks.com/products/elecfreaks-micro-bit-joystick-bit-v2-kit.json | HTTP 403 |
| https://thepihut.com/products/joystick-bit-v2-kit-for-micro-bit | HTTP 429 |
| https://thepihut.com/products/joystick-bit-v2-kit-for-micro-bit.json | HTTP 429 |
| https://shop.pimoroni.com/products/joystick-bit-v2-kit | HTTP 429 |
| https://shop.pimoroni.com/products/joystick-bit-v2-kit.json | HTTP 429 |
| https://www.robotshop.com/products/elecfreaks-joystickbit-v2-kit | HTTP 403 |
| https://www.robotshop.com/products/elecfreaks-joystickbit-v2-kit.js | HTTP 403 |
| https://www.adafruit.com/product/4869 | HTTP 403; product identity not verified |
| https://www.elektor.com/products/elecfreaks-joystick-bit-v2-kit-for-micro-bit | HTTP 429 |
| https://www.cytron.io/p-joystick-bit-v2-kit-for-micro-bit | HTTP 403 |
| https://www.robotics.org.za/EF08231 | HTTP 403 |
| https://kitronik.co.uk/search?q=joystick | HTTP 403 |
| https://botland.store/search?controller=search&s=EF08231 | HTTP 403 |
| https://www.berrybase.de/en/search?search=EF08231 | HTTP 403 |
| https://www.amazon.com/s?k=EF08231 | HTTP 503 |
| https://www.digikey.com/en/products/result?keywords=EF08231 | HTTP 403 |

Accessible SparkFun search returned other controllers, not EF08231. Accessible Elecrow search returned a different micro:bit gamer shield, not this KIT. Cool Components search returned no joystick products and prominently states `WE ARE CLOSED`; no price there was accepted. Google returned an interstitial, DuckDuckGo a human challenge (not attempted), and Bing returned irrelevant results, so no search-snippet prices were accepted. Public product JSON/JS endpoints were tried as explicitly permitted; no challenge or access control was bypassed.

## Next evidence needed

A successfully accessible exact EF08231 grip-equipped retail listing (or a user-provided current listing screenshot/export) showing selected variant, price/currency, stock, and explicit micro:bit inclusion/exclusion. A GBP offer would be acceptable as native GBP evidence, but no such verified offer was obtained here. No FX estimate was made.
