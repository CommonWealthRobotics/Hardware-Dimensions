# Hardware source and price updates

Run these commands from the top level of Hardware-Dimensions. Python 3.10 or newer is required. No third-party packages are needed.

All 339 options have a supplier URL and positive price. **283 prices are budget estimates**, 43 have verified observations (40 live mappings and three dated manual observations), and **13 servo horns have a user-requested $0.01 included-component cost**. McMaster-Carr is the source for 181 options. Category, search and reference URLs are identified in the costing records.

The MG92B uses the current USD single-servo offer from [Adafruit product 2307](https://www.adafruit.com/product/2307), which includes horns and hardware. Its former $9.49 legacy estimate has been removed from the budget manifest.

The hardware JSON schema still contains a numeric `price` and a `source` URL. **Estimate labels, units and assumptions live in `budget_*.json` and the audit reports**, rather than in new CAD fields. Read those records before using prices for purchasing or a bill of materials.

## Refresh prices

Preview changes without editing the hardware JSON files:

```sh
python3 update_prices.py --report price_preview.json --csv-report price_preview.csv
```

Apply the verified source corrections and current prices from configured suppliers:

```sh
python3 update_prices.py --apply --report price_report.json --csv-report price_audit.csv
```

The report includes every non-`meta` option, including options without a source or price. It distinguishes a fresh supplier price from historical research and an unverified price. An unchanged price is not necessarily a verified price.

Routine refreshes preserve existing estimates and their labels when they still match the budget manifest. They do not automatically recompute or reapply budget allowances. To preview or apply all explicitly reviewed allowances for unresolved options:

```sh
python3 update_prices.py --include-estimates --report price_budget_preview.json
python3 update_prices.py --apply --include-estimates --report price_budget_report.json --csv-report price_audit.csv
```

`--include-estimates` applies the reviewed source and price together. It cannot override an option with a configured live supplier mapping or verified price history, including when a live fetch fails. It also reports conflicts with an approved source instead of replacing it with an estimate's category URL.

Included-component records are a separate assembly-cost policy. The 13 entries in `hobbyServoHorn.json` and `LewanSoulHorn.json` cost **$0.01 each because the matching servo purchase already includes the horn**. Their `price_kind` is `included_component`, with an `included_with` parent description. Regular `--apply` honors this policy without `--include-estimates`; standalone replacement-horn quotes and historical replacement prices cannot override it. The penny is an intentional bookkeeping amount, not a missing-price placeholder or a market quote.

The initial update also used three manually checked Amazon prices. To explicitly allow the dated observations in `research_*.json`:

```sh
python3 update_prices.py --apply --use-research --report price_report.json
```

Use `--use-research` to reproduce the research snapshot, rather than for routine current-price refreshes. It permits historical prices when a live fetch is unavailable. If a historical price and a live price disagree, the updater reports a conflict and keeps the existing price. Run without `--use-research` to use the live observation alone.

Without `--report`, the complete report is printed to standard output. `--root PATH` selects another hardware repository. The default root is the directory containing the script, regardless of the shell's current directory.

Use `--csv-report PATH` for a spreadsheet with price status, previous/result values, source type, units, basis and assumptions. Output files must stay outside `json/` and must not use the reserved top-level `budget_*.json` or `research_*.json` input names.

## Price basis

- Prices are USD per individual item, excluding shipping and tax.
- A package price is divided by its explicitly reviewed package quantity. The result can have more than two decimal places, such as `$0.799` per bearing from a ten-pack costing `$7.99`.
- Verified prices come from matched supplier listings. Estimates are either rounded planning allowances, explicit component/stock allocations, or legacy prices retained with an unverified label. This is not a lowest-price comparison.
- The updater changes only `source` and `price` values. Dimensions, mass, performance parameters and `meta` are preserved. Changed JSON files are formatted with two-space indentation; equivalent numeric notation may change.
- Without `--include-estimates`, missing, blocked, ambiguous or mismatched supplier prices stay unchanged. With it, reviewed allowances can fill unresolved options. Explicit included-component policies apply separately; `$0.01` is valid when requested for a supplied component.

Most estimates are per individual item. Belt profiles use **one metre of open length**, with 10 mm assumed width except T20, AT20 and XH at 25 mm. Ball chain uses one metre. VEX cut-channel and sheet costs are allocations from assumed stock lengths or areas. Shafts and kit components have individual allowances, rather than the price of a complete assembly; servo horns use the included-component policy above. Minimum-package purchases, waste, shipping, tax and custom tooling may cost more; each record states its assumptions.

McMaster category links guide product selection. An HTTP 200 JavaScript catalog shell does not confirm fit, stock availability or price. Existing explicit SKUs with dimension conflicts remain qualified in the assumptions.

## Live supplier mappings

`price_sources.json` contains reviewed mappings for 40 options. It is separate from the hardware dimensions and records product identity, currency and package quantity.

Supported providers:

| Provider | Required identification | Price source |
| --- | --- | --- |
| `pololu` | `product_id`, matching product URL | Matching Product SKU and single USD Offer in JSON-LD |
| `shopify` | `product_id`, `variant_id`, product `.js` URL | Selected variant's integer-cent price; USD confirmed from product data or the same store's `/cart.js` |
| `jsonld` | `identifier` with an exact product field and value | One matching Product and one unambiguous USD Offer |
| `shopify_catalog` | Exact `product_id` and `variant_id` in a public catalog's `products` list; optional reviewed `sku` and `variant_title` | Selected variant only, with explicit USD confirmation |
| `assembly` | Named `components`, each with positive integer `quantity` and a supported supplier mapping | Sum of all verified component prices, normalized by the assembly's explicit `pack_quantity` |

The `microbit/joystickBitV2Kit` mapping sums one EF08231 controller kit without a board ($15.90) and one SparkFun DEV-17287 micro:bit V2 ($16.50): **$32.40 USD**. It does not combine a with-board kit with a second board. If any assembly component fails verification, no partial sum or historical fallback is applied; the existing complete price stays unchanged. See [JOYSTICK_BIT_V2.md](JOYSTICK_BIT_V2.md), `assembly_prices.json` and `controller_reference/` for the initial component observations.

Example mapping:

```json
{
  "file": "microMetalMotor.json",
  "option": "298_to_one_3079",
  "provider": "pololu",
  "url": "https://www.pololu.com/product/3079",
  "product_id": "3079",
  "currency": "USD",
  "pack_quantity": 1
}
```

For JSON-LD, `identifier` is an object such as `{"field": "sku", "value": "3079"}`. Supported fields are `sku`, `productID`, `mpn`, `@id` and `url`.

Before adding a mapping, verify the model, dimensions, material or seal type, package quantity and currency. A sibling size is useful for finding the product family, but its SKU and price cannot be reused for another size. Review the mapping if dimensions or supplier packaging change. Supplier product IDs do not independently prove that the hardware geometry still matches.

The script rejects price ranges, aggregate offers, multiple matching products or offers, wrong currencies, malformed URLs and conflicting mappings. It does not select a price from recommendations, a whole motor for its shaft, or a kit price for an individual component. It caches requests within a run and uses no cross-run price cache. Supplier access failures appear in the report; it does not bypass access controls.

## Research records

The three `research_*.json` files contain one record per option, 339 records in total. Records include status, notes, observation time, evidence URL where available, and explicit approval flags:

- `source_verified: true` approves the recorded source correction.
- `price_verified: true` approves the observed per-item USD price, only with `--use-research`.
- `source_from_explicit_part_number` means a URL was constructed from a part number already in the hardware data. This is distinct from independently confirming the supplier's dimensions or price.
- `url_syntax_corrected` means an existing URL was repaired without independently confirming its listing.

The three `budget_*.json` files cover 283 estimates and 13 included-component policies. Each record specifies `price_kind` (`estimate` or `included_component`), `source_kind` (`exact_product`, `category`, `search` or `reference`), `price`, `currency: "USD"`, `unit`, `basis`, `assumptions` and a dated `checked_at`. Included-component records also require `included_with`. An `exact_product` URL identifies a particular listing; the assumptions can still flag a mismatch with the CAD data. The manifest is explicit per option; the updater does not infer new SKUs or guess prices for new options.

`price_servo_corrections.json` records the MG92B and horn corrections; `price_audit.csv` is the updated spreadsheet view. `price_budget_report.json` preserves the earlier coverage pass, including its superseded servo prices. `PRICE_RESEARCH.md` summarizes results and known data conflicts. Downloaded evidence and request logs are in `price_evidence/`; HTML and text snapshots are gzip-compressed. These snapshots are dated evidence, not a future price feed.

Report `price_status` is `live_verified`, `historical_research`, `estimate`, `included_component`, `unverified` or `conflict_or_invalid`. Summary `unverified_prices` includes estimates and bookkeeping costs because neither is a verified market quote; `included_components` counts the latter separately. `unclassified_prices` counts prices with neither accepted evidence nor an applicable costing record. A routine run does not count the three manually observed historical prices as freshly verified unless explicitly enabled with `--use-research`.

Exit status is `1` for malformed input, conflicting evidence or a failed configured live fetch. Unmapped options are reported as unverified and do not by themselves produce an error exit status. Valid independent updates can still be applied when other options have errors, so inspect the report after a nonzero exit.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

Tests use local fixtures and simulated fetches. They cover product and variant matching, package conversion, currency checks, ambiguous offers, failed requests, historical-price and estimate opt-in, conflicting evidence, dry-run behavior, CSV export, reserved report filenames and preservation of non-price fields.

The estimate implementation is isolated in `budget_estimates.py`; shared input validation is in `price_validation.py`, spreadsheet output in `price_reports.py`, Shopify selection in `shopify_prices.py`, and assembly sums in `assembly_pricing.py`. Keep these modules alongside `update_prices.py` when copying the updater.
