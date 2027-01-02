# Hardware source and price updates

Run these commands from the top level of Hardware-Dimensions. Python 3.10 or newer is required. No third-party packages are needed.

## Refresh prices

Preview changes without editing the hardware JSON files:

```sh
python3 update_prices.py --report price_preview.json
```

Apply the verified source corrections and current prices from configured suppliers:

```sh
python3 update_prices.py --apply --report price_report.json
```

The report includes every non-`meta` option, including options without a source or price. It distinguishes a fresh supplier price from historical research and an unverified price. An unchanged price is not necessarily a verified price.

The initial update also used three manually checked Amazon prices. To explicitly allow the dated observations in `research_*.json`:

```sh
python3 update_prices.py --apply --use-research --report price_report.json
```

Use `--use-research` to reproduce the research snapshot, rather than for routine current-price refreshes. It permits historical prices when a live fetch is unavailable. If a historical price and a live price disagree, the updater reports a conflict and keeps the existing price. Run without `--use-research` to use the live observation alone.

Without `--report`, the complete report is printed to standard output. `--root PATH` selects another hardware repository. The default root is the directory containing the script, regardless of the shell's current directory.

## Price basis

- Prices are USD per individual item, excluding shipping and tax.
- A package price is divided by its explicitly reviewed package quantity. The result can have more than two decimal places, such as `$0.799` per bearing from a ten-pack costing `$7.99`.
- These are prices from matched supplier listings, not a comparison of the cheapest suppliers.
- The updater changes only `source` and `price` values. Dimensions, mass, performance parameters and `meta` are preserved. Changed JSON files are formatted with two-space indentation; equivalent numeric notation may change.
- Missing, blocked, ambiguous or mismatched prices stay unchanged. Existing `$0.01` placeholders remain unverified until a supplier match is established.

## Live supplier mappings

`price_sources.json` contains reviewed mappings for 38 options. It is separate from the hardware dimensions and records product identity, currency and package quantity.

Supported providers:

| Provider | Required identification | Price source |
| --- | --- | --- |
| `pololu` | `product_id`, matching product URL | Matching Product SKU and single USD Offer in JSON-LD |
| `shopify` | `product_id`, `variant_id`, product `.js` URL | Selected variant's integer-cent price; USD confirmed from product data or the same store's `/cart.js` |
| `jsonld` | `identifier` with an exact product field and value | One matching Product and one unambiguous USD Offer |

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

The three `research_*.json` files contain one record per option, 338 records in total. Records include status, notes, observation time, evidence URL where available, and explicit approval flags:

- `source_verified: true` approves the recorded source correction.
- `price_verified: true` approves the observed per-item USD price, only with `--use-research`.
- `source_from_explicit_part_number` means a URL was constructed from a part number already in the hardware data. This is distinct from independently confirming the supplier's dimensions or price.
- `url_syntax_corrected` means an existing URL was repaired without independently confirming its listing.

`price_report.json` records the initial applied update. `PRICE_RESEARCH.md` summarizes results and known data conflicts. Downloaded evidence and request logs are in `price_evidence/`; HTML and text snapshots are gzip-compressed. These snapshots are dated evidence, not a future price feed.

Exit status is `1` for malformed input, conflicting evidence or a failed configured live fetch. Unmapped options are reported as unverified and do not by themselves produce an error exit status. Valid independent updates can still be applied when other options have errors, so inspect the report after a nonzero exit.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

Tests use local fixtures and simulated fetches. They cover product and variant matching, package conversion, currency checks, ambiguous offers, failed requests, historical-price opt-in, conflicting evidence, dry-run behavior and preservation of non-price fields.
