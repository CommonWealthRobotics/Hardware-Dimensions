# ELECFREAKS joystick:bit V2 kit vitamin

## Selection

- Vitamin type: `microbit`
- Size: **`joystickBitV2Kit`**
- Dimensions: `json/microbit.json`
- Generator repository: `madhephaestus/microbitCadGenerator`
- Entry point: `microbit.groovy`
- Controller geometry: `joystickBitV2Kit.groovy`

This variant represents the grip-equipped controller kit **plus one installed micro:bit V2 board**. The existing `elecfreak` Wukong variant remains available and retains its geometry. Restart CaDoodle if its cached vitamin list does not show the new size.

## Price: $32.40 USD

| Purchased component | Quantity | Verified unit price |
| --- | ---: | ---: |
| ELECFREAKS EF08231 Joystick:bit V2 kit **without** micro:bit | 1 | $15.90 |
| SparkFun DEV-17287 micro:bit V2 board | 1 | $16.50 |
| **Assembly total** | | **$32.40** |

Shipping, checkout taxes and AAA batteries are excluded. This is a two-item purchase total, not the price of the separate ELECFREAKS with-board bundle.

Sources:

- [Requested controller kit](https://shop.elecfreaks.com/collections/all/products/elecfreaks-micro-bit-joystick-bit-v2-kit)
- [Manufacturer public catalog response](https://shop.elecfreaks.com/recommendations/products.json?product_id=6848281673807&limit=10)
- [micro:bit V2 board](https://www.sparkfun.com/micro-bit-v2-board.html)

The controller selection is product **6846790729807**, variant **40604220293199**, SKU **EF08231**, titled `Joystick:bit V2 Kit Without micro:bit Board`. The other manufacturer variant contains a board and costs $37.99; it is not added to another board. Currency was confirmed as USD through the manufacturer's `/cart.js` response.

`price_sources.json` contains an `assembly` mapping with both purchase components. The updater selects the reviewed product and variant IDs and sums both current USD quotes. If either component cannot be verified, it retains the prior complete price rather than writing a partial total. `assembly_prices.json` records the dated initial breakdown; it is evidence, not a future cached-price fallback.

```sh
python3 update_prices.py --report controller_price_report.json --csv-report controller_price_audit.csv
```

Add `--apply` to write newly verified prices. Historical evidence is saved in `controller_reference/`; `controller_price_verified.md` supersedes the earlier unsuccessful lookup notes.

## Geometry and limitations

The manufacturer documents the grip-equipped version as **V2 Plus** under its V2 kit documentation. The model follows its photos and exploded assembly:

- Four thin grip plates, with blue/cyan left and red right parts in component previews.
- One left-hand joystick with a green base and white thumb cap.
- Four right-hand buttons in the D/C/F/E diamond layout.
- Parallel installed micro:bit, connector, contacts, LED matrix and A/B buttons.
- Mounting screws/nuts, power switch and a rear two-AAA holder envelope.

The **138.1 x 71.5 mm** grip outline, **109.61 x 49.56 mm** PCB outline, **3.2 mm** mounting holes, and the **62.4 / 66.6 mm** upper/lower hole spacing come from published drawings. Controls and curved outlines were fitted to the reference photographs.

The 1.6 mm PCB, 3 mm grip plates, control heights, mounting height, rear holder layout/depth and 85 g mass are **estimates**. The generated depth is approximately **27.2 mm**. Batteries are not modeled. This is a visual and preliminary-clearance vitamin, not a fabrication-ready drawing.

X runs left/right, Y toward the upper edge, and +Z toward the operator. The origin is the centre of the controller PCB's rear plane. Dimensions and component positions are adjustable in `json/microbit.json`.

Previews and an STL are in the generator repository's `preview/` directory. Its `tests/run_tests.sh` validates actual CSG geometry, the original variant and parameter-driven regeneration. Colored previews show named components; the vitamin itself returns a single CSG and uses CaDoodle's normal material display.
