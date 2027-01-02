# Verified controller price evidence

Retrieved 2027-01-01 from public storefront APIs; no access challenge bypassed.

## Recommended calculated component price: USD 32.40

- ELECFREAKS grip-equipped Joystick:bit V2 Kit **without** micro:bit: **USD 15.90**.
- SparkFun micro:bit V2 DEV-17287: **USD 16.50**, previously verified by the main task; not independently re-fetched here.
- Calculation: 15.90 + 16.50 = **32.40 USD**; merchandise only, excluding delivery and any checkout taxes.

## Official evidence

Public catalog response URL:
https://shop.elecfreaks.com/recommendations/products.json?product_id=6848281673807&limit=10

Full response saved as `manufacturer_recommendations_public.json`; exact product extracted without modification of its fields to `manufacturer_kit_price_evidence.json`.

Exact product ID: 6846790729807
Product handle: elecfreaks-micro-bit-joystick-bit-v2-kit
Product URL: https://shop.elecfreaks.com/products/elecfreaks-micro-bit-joystick-bit-v2-kit?variant=40604220293199

Verified variant:
- ID: 40604220293199
- Title: Joystick:bit V2 Kit Without micro:bit Board
- SKU: EF08231
- Available: true
- Price: 1590 USD cents = USD 15.90
- Compare-at price: 1890 cents; use current price 1590, not compare-at price.

The same response separately identifies variant 40604220325967, SKU EF08231+EF01037, title "Joystick:bit V2 Kit With micro:bit Board", price 3799 cents = USD 37.99. This bundled option is NOT the 15.90 item and is NOT the sum above.

Currency confirmed by https://shop.elecfreaks.com/cart.js returning currency USD; saved as `manufacturer_cart_public.json`.

The product description explicitly describes the handle design and a four-direction joystick with four buttons. SKU EF08231 distinguishes this kit from the separate no-handle board product. Product images and description remain in the saved catalog object for inclusion checks.

## Independent reseller corroboration

https://www.ratoeducation.be/en/shop?search=joystick

Saved as `rato_search_price.html`. Public results list "Elecfreaks Joystick:bit V2 Kit for Micro:bit" at EUR 17.50 and link to the exact SKU product:
https://www.ratoeducation.be/en/shop/efr-ef08231-elecfreaks-joystick-bit-v2-kit-for-micro-bit-2757

This reseller listing was found before the official API succeeded. Its tax basis and detailed box contents were not verified; prefer the fully identified official variant above.

## Access caveat

The direct official product `.js` response was rate-limited (saved as `manufacturer_kit_public.json`, whose content is an error string, NOT product evidence). No price is inferred from that failed response. The successful recommendations response supplies the actual verified variant information.
