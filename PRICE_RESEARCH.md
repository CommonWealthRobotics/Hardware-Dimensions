# Source and price audit

## Joystick controller addition

The new `microbit/joystickBitV2Kit` vitamin is **$32.40 USD**: one ELECFREAKS EF08231 kit without a board at $15.90 plus one SparkFun DEV-17287 micro:bit V2 at $16.50. Both component prices and the selected without-board variant were verified. The live updater now checks and sums both components, retaining the complete prior price if either fails verification.

Current coverage is **339 options**: 43 verified observations (40 live mappings and three dated manual observations), 283 estimates and 13 included-component costs. See [JOYSTICK_BIT_V2.md](JOYSTICK_BIT_V2.md), `assembly_prices.json`, and `controller_price_report.json`. Earlier audit passes below are retained as history.

## Servo pricing corrections

- MG92B is now **$11.95 USD per servo** from [Adafruit product 2307](https://www.adafruit.com/product/2307), using its live SKU-specific offer instead of the old $9.49 legacy estimate. The listing includes horns and hardware. TowerPro's manufacturer page also states that arms and screws are included.
- All **13 hobby-servo and LewanSoul horn options are $0.01 each**, following the user's included-component costing convention. They are separate from replacement-purchase estimates. The updater preserves this policy even if a replacement-horn quote is configured.
- Coverage after this correction pass: **42 verified observations** (39 live mappings and three dated manual observations), **283 estimates**, and **13 included-component costs**. The other prices were not revised in that pass.
- `price_servo_corrections.json` records the 14 corrected options; `price_audit.csv` contains the updated audit. Evidence is saved in `price_evidence/mg92b_adafruit2307.html.gz` and `price_evidence/mg92b_current.html.gz`.

The earlier completion report below is historical. Its $2/$4 replacement-horn allowances and $9.49 MG92B estimate were incorrect for the intended assembly-cost model and are superseded above. An intentional one-penny included-part cost is valid.

## Earlier complete-coverage pass (historical)

Completed 2027-01-02T02:42:29.234410+00:00 (UTC), following permission to use labeled budget estimates.

- **All 338 options across 52 JSON files now have a supplier URL and positive price.** There are no Commonwealth Robotics placeholder URLs, missing prices, or `$0.01` placeholders.
- **181 options use McMaster-Carr URLs.** Its product/category links are preferred for unresolved mechanical hardware. Verified supplier listings were retained where they establish a better match than an unverified McMaster alternative.
- **41 price observations are verified:** 38 live supplier mappings and three dated manual observations. **297 prices are explicitly labeled estimates**, not current supplier quotes.
- This completion pass changed **274 options**: **245 source fields** and **259 price fields**. Some existing nonplaceholder prices were retained as labeled legacy budgets instead of being represented as freshly verified.
- All CAD dimensions, mass, performance parameters and metadata are unchanged.
- The estimate links include **34 particular product URLs, 220 category URLs, 23 searches and 20 references**. A particular product URL is not a guarantee that the CAD geometry matches it; conflicts remain documented.

### Current deliverables

- `price_audit.csv`: all options, source type, previous/result values, estimate/verification status, unit, price basis and assumptions.
- `price_budget_report.json`: the applied completion pass, including detailed research and budget records.
- `budget_mechanical.json`, `budget_electronics.json`, `budget_vex.json`: explicit planning records for the 297 estimated options.
- `update_prices.py --include-estimates`: opt-in application of those records; verified history and live-mapped products take precedence.

### Estimate limitations

McMaster's JavaScript catalog responses did not expose current prices. Its estimates are planning allowances or explicitly identified legacy budgets, never asserted as McMaster quotes. Most allowances are per individual component; minimum package cost, tax, shipping, machining, tooling and waste can increase the actual purchase cost.

Belt estimates assume one metre of open length, generally 10 mm wide (25 mm for T20, AT20 and XH). Ball chain assumes one metre. Cut channel/sheet costs are stock-material allocations; a whole stock piece can cost more. Motor shafts, horns and kit parts have separate allowances, with notes to avoid counting components already included in an assembly twice. Source category and search links require final size, material and SKU selection.

**Budget labels and units are in the sidecar records and reports.** The application-facing hardware JSON preserves its existing numeric `price` / URL `source` schema. These are useful budgeting defaults, not procurement-ready quotations.

The initial audit below preserves the earlier observations and geometric conflicts. Its historical incomplete-coverage counts are superseded by the completion summary above.

## Initial verified-only audit (historical)

Observed through 2027-01-02T02:21:44.234965+00:00 (UTC).

### Initial results

- Reviewed all **338 options in 52 JSON files**, including sibling source references. Existing non-placeholder source URLs were requested; bearing alternatives were searched by model and dimensions. This is a completed inventory with partial supplier verification, rather than a claim that every product was found.
- Applied changes to **48 options in 8 hardware JSON files**: **46 source fields** and **40 price fields**.
- Verified **41 prices**: 38 using live supplier mappings and three manually from Amazon. The RF-500TB motor price was already correct, so only 40 prices changed.
- In this initial pass, **297 prices were left unverified and unchanged**. The subsequent authorized estimate pass below supersedes that incomplete coverage.
- Seven source corrections use explicit McMaster part numbers already present in the data. One fixes a duplicated URL scheme. These eight corrections are not independent confirmations of the live listings.
- Preserved every dimension, mass, performance parameter and `meta` value; checked against the original repository data.
- No dependencies were installed and no commits were made. All deliverables are in Hardware-Dimensions.

## Examples

| Option | Previous USD/item | Verified USD/item | Basis |
| --- | ---: | ---: | --- |
| Micro motor 298_to_one_3079 | 18.95 | 27.45 | Pololu 3079, one motor |
| FS90R servo | 7.50 | 9.82 | Pololu 2820, model match; geometry caveat below |
| Pololu35x26 stepper | 12.95 | 30.32 | Pololu 1207, one motor |
| 673ZZ bearing | 0.01 | 0.799 | Existing Amazon listing, $7.99 / 10 |
| 6810-2RS bearing | 4.75 | 4.945 | Existing Amazon listing, $9.89 / 2 |
| LM8UU linear bearing | Missing | 7.77 | VXB, one bearing |
| LME8UU linear bearing | Missing | 4.9975 | VXB, $19.99 / 4 |

## Unresolved issues

- **McMaster-Carr:** direct requests return a JavaScript-only catalog shell. HTTP 200 alone is not evidence of a product or price. Existing known SKUs were retained; prices were not scraped from unrelated page content.
- **VEX:** official product and family pages returned HTTP 403. Reseller attempts were blocked, unrelated, or unavailable. The V5 11W motor URL had `https://https://`; it is repaired, but its price is unverified.
- **Other suppliers:** AliExpress returned redirect loops, several Shopify stores returned HTTP 429, Mouser served an access-denied page, Alibaba pages lacked readable product details, and the iFlight link failed certificate verification.
- **Generic hardware:** many screws, nuts, sockets, belt profiles, horns and kit components lack enough supplier identity to assign an exact SKU or price. Belt profiles lack width and purchased length. A kit or complete motor price cannot be used for a component.
- **O-ring:** the existing Amazon 50-pack listing is currently unavailable. Visible recommended-product prices were excluded.

## Data conflicts requiring review

- `linearBallBearing/LM6UU`: JSON length is 20 mm; supplier LM6UU is 19 mm. An exact price was withheld in the initial pass; the current dataset uses a qualified category link and estimate.
- `stepperMotor/GenericNEMA11`: source Pololu 1205 is 28 x 32 mm; JSON is 35.2 x 26 mm. The current dataset retains a labeled allowance, not a confirmed price for the conflicting geometry.
- `microMetalMotor/298_to_one_3056_encoder`: linked Pololu 3056 is encoder-compatible but does not include the encoder represented in the option. No bare-motor price assigned.
- `hobbyServo/fs90r`: model match is confirmed, but the currently listed FS90R version has different nominal measurements and mass from the legacy JSON. Source and price identify that model; geometry needs review before manufacturing.
- `stepperMotor/Pololu35x26`: nominal body and shaft dimensions match, but supplier holding torque differs from the existing performance field. Only source and price changed.
- `microMetalMotor/298_to_one_3079`: option name and supplier specify approximately 298:1; existing `GearRatio` is 660. Performance data was left unchanged.
- `compressionSpring`: GhostSpring and Compression_12.03kg share explicit part number 9434K134 but disagree on bore and lengths. Source URLs now expose that existing shared identifier; dimensions and prices need verification.
- `washer`: M3 and M5 both use a 5.3 mm hole. `heatedThreadedInsert`: M5 and M8 share source 94180a361. `chamferedScrew`: M3x16 and M3x25 share 91294A134. These require dimensional/SKU review.
- Several M5 cap-screw option names disagree with their recorded length. R8 bearing dimensions differ from nominal standard sizes. Exact prices were withheld.

## Coverage by file

“Price verified” includes the manually observed prices. “Source approved” includes identifier-derived and syntax-only corrections. A supplier match is not certification of every CAD or performance field. See each record’s notes.

| File | Options reviewed | Source approved | Price verified |
| --- | ---: | ---: | ---: |
| BatteryBox.json | 2 | 0 | 0 |
| ElecFreakPin.json | 1 | 0 | 0 |
| ElecFreakShaft.json | 1 | 0 | 0 |
| LewanSoulHorn.json | 3 | 0 | 0 |
| LewanSoulMotor.json | 1 | 0 | 0 |
| PhillipsRoundedHeadThreadFormingScrews.json | 2 | 0 | 0 |
| VexBattery.json | 1 | 0 | 0 |
| VexBrain.json | 1 | 0 | 0 |
| VexWireless.json | 1 | 0 | 0 |
| ballBearing.json | 33 | 31 | 30 |
| ballChain.json | 1 | 0 | 0 |
| brushlessBoltOnShaft.json | 3 | 0 | 0 |
| brushlessMotor.json | 4 | 0 | 0 |
| brushlessMotorShaft.json | 2 | 0 | 0 |
| capScrew.json | 42 | 0 | 0 |
| chamferedScrew.json | 6 | 0 | 0 |
| compressionSpring.json | 3 | 2 | 0 |
| conePointSetScrew.json | 1 | 0 | 0 |
| dShaft.json | 5 | 0 | 0 |
| domeHeadScrew.json | 1 | 0 | 0 |
| encoder.json | 1 | 0 | 0 |
| heatedThreadedInsert.json | 6 | 0 | 0 |
| hobbyServo.json | 10 | 1 | 1 |
| hobbyServoHorn.json | 10 | 0 | 0 |
| joystickCovers.json | 1 | 0 | 0 |
| linearBallBearing.json | 8 | 7 | 7 |
| lockNut.json | 13 | 0 | 0 |
| microMetalMotor.json | 2 | 1 | 1 |
| microbit.json | 1 | 0 | 0 |
| nut.json | 20 | 0 | 0 |
| oRing.json | 1 | 0 | 0 |
| omniWheelRoller.json | 1 | 0 | 0 |
| roundMotor.json | 2 | 1 | 1 |
| smallKatElectronics.json | 3 | 0 | 0 |
| socket.json | 34 | 0 | 0 |
| squareNut.json | 1 | 0 | 0 |
| steelPin.json | 1 | 0 | 0 |
| stepperMotor.json | 4 | 1 | 1 |
| teeNutWithProngs.json | 1 | 0 | 0 |
| timingBelt.json | 11 | 0 | 0 |
| torsionSpring.json | 5 | 4 | 0 |
| vexCchannel.json | 19 | 0 | 0 |
| vexFlatSheet.json | 13 | 0 | 0 |
| vexGear.json | 10 | 0 | 0 |
| vexLchannel.json | 11 | 0 | 0 |
| vexMotor.json | 3 | 1 | 0 |
| vexShaft.json | 4 | 0 | 0 |
| vexSpacer.json | 5 | 0 | 0 |
| vexStandoff.json | 11 | 0 | 0 |
| vexWheels.json | 6 | 0 | 0 |
| vex_Hex_Nut_Retainer.json | 4 | 0 | 0 |
| washer.json | 2 | 0 | 0 |

## Files

- `update_prices.py`: default dry-run; `--apply` writes reviewed changes.
- `price_sources.json`: 39 reviewed live product mappings for repeat refreshes.
- `research_*.json`: one dated research record for each of the 338 options.
- `price_report.json`: initial applied changes, previous values, evidence and errors.
- `price_audit.csv`: spreadsheet-friendly snapshot of the latest completed coverage pass.
- `price_evidence/`: downloaded supplier evidence, compressed page snapshots and request logs.
- `tests/`: offline parser, budget, report and catalog-coverage tests.

See [PRICE_UPDATES.md](PRICE_UPDATES.md) for commands and instructions for adding verified supplier mappings.
