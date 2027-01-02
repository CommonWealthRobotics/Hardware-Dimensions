#!/usr/bin/env python3
"""Audit hardware prices; optionally fill unresolved options with labeled budget estimates."""

import argparse
import copy
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.cookiejar import CookieJar
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener

from price_validation import EvidenceError, amount, loads, read_records, valid_url
from budget_estimates import budget_candidate, load_budgets
from price_reports import write_csv_report


class JsonLdParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.documents = []
        self.in_script = False
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.in_script = dict(attrs).get("type", "").lower() == "application/ld+json"
            self.chunks = []

    def handle_data(self, data):
        if self.in_script:
            self.chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            self.documents.append(loads("".join(self.chunks)))
            self.in_script = False


def entities(value):
    # Only document roots and @graph entities; never related/recommended products
    if isinstance(value, list):
        for item in value:
            yield from entities(item)
    elif isinstance(value, dict):
        yield value
        if "@graph" in value:
            yield from entities(value["@graph"])


def has_type(entity, name):
    types = entity.get("@type", [])
    if isinstance(types, str):
        types = [types]
    return isinstance(types, list) and any(t in (name, "https://schema.org/" + name, "http://schema.org/" + name) for t in types)


def jsonld_price(text, identifier):
    if not isinstance(identifier, dict) or identifier.get("field") not in ("sku", "productID", "mpn", "@id", "url"):
        raise EvidenceError("JSON-LD requires an explicit supported product identifier")
    target = identifier.get("value")
    if isinstance(target, bool) or not isinstance(target, (str, int)) or not str(target):
        raise EvidenceError("product identifier must be nonempty")
    parser = JsonLdParser()
    parser.feed(text)
    products = [e for doc in parser.documents for e in entities(doc)
                if has_type(e, "Product") and str(e.get(identifier["field"], "")) == str(target)]
    if len(products) != 1:
        raise EvidenceError("expected exactly one matching Product")
    if "hasVariant" in products[0]:
        raise EvidenceError("product has variants; an exact variant Product is required")
    offers = products[0].get("offers", [])
    if isinstance(offers, dict):
        offers = [offers]
    if not isinstance(offers, list) or len(offers) != 1 or not isinstance(offers[0], dict):
        raise EvidenceError("ambiguous or missing product offers")
    offer = offers[0]
    if not has_type(offer, "Offer") or has_type(offer, "AggregateOffer") or any(k in offer for k in ("lowPrice", "highPrice", "priceSpecification", "eligibleQuantity")):
        raise EvidenceError("aggregate, range, tier, or qualified offer is not supported")
    if offer.get("priceCurrency") != "USD":
        raise EvidenceError("offer currency is not explicit USD")
    if "itemOffered" in offer:
        item = offer["itemOffered"]
        if not isinstance(item, dict) or str(item.get(identifier["field"], "")) != str(target):
            raise EvidenceError("offer identifies a different or ambiguous product")
    return amount(offer.get("price"))


class FetchCache:
    def __init__(self, fetch=None):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        self.fetch = fetch or self.download
        self.cache = {}

    def download(self, url):
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (Hardware-Dimensions price audit)"})
        with self.opener.open(request) as response:
            final_url = valid_url(response.geturl())
            if urlsplit(final_url).netloc != urlsplit(url).netloc:
                raise EvidenceError("cross-host redirect requires a reviewed mapping")
            return response.read().decode("utf-8")

    def get(self, url):
        valid_url(url)
        if url not in self.cache:
            try:
                self.cache[url] = (True, self.fetch(url))
            except Exception as exc:
                self.cache[url] = (False, str(exc))
        success, result = self.cache[url]
        if not success:
            raise EvidenceError(f"fetch failed: {result}")
        return result


def live_price(mapping, cache):
    url = valid_url(mapping.get("url"))
    quantity = mapping.get("pack_quantity")
    if type(quantity) is not int or quantity <= 0:
        raise EvidenceError("pack_quantity must be an explicit positive integer")
    if mapping.get("currency") != "USD":
        raise EvidenceError("mapping currency must be USD")
    provider = mapping.get("provider")
    if provider == "shopify":
        if not urlsplit(url).path.endswith(".js"):
            raise EvidenceError("Shopify URL must be an exact product .js endpoint")
        for field in ("product_id", "variant_id"):
            if isinstance(mapping.get(field), bool) or not str(mapping.get(field, "")).isdigit():
                raise EvidenceError(f"Shopify requires exact {field}")
        product = loads(cache.get(url))
        if not isinstance(product, dict) or str(product.get("id")) != str(mapping["product_id"]):
            raise EvidenceError("Shopify product ID mismatch")
        currency = product.get("currency")
        if currency is None:
            parts = urlsplit(url)
            cart = loads(cache.get(f"{parts.scheme}://{parts.netloc}/cart.js"))
            if not isinstance(cart, dict):
                raise EvidenceError("invalid Shopify currency response")
            currency = cart.get("currency")
        if currency != "USD":
            raise EvidenceError("Shopify response currency mismatch")
        variants = product.get("variants", [])
        if not isinstance(variants, list):
            raise EvidenceError("invalid Shopify variants")
        matches = [v for v in variants if isinstance(v, dict) and str(v.get("id")) == str(mapping["variant_id"])]
        if len(matches) != 1:
            raise EvidenceError("expected exactly one matching Shopify variant")
        cents = matches[0].get("price")
        if type(cents) is not int:
            raise EvidenceError("Shopify variant price must be integer cents")
        price = amount(cents) / 100
    elif provider == "jsonld":
        price = jsonld_price(cache.get(url), mapping.get("identifier"))
    elif provider == "pololu":
        product_id = str(mapping.get("product_id", ""))
        parts = urlsplit(url)
        if not product_id.isdigit() or parts.hostname not in ("pololu.com", "www.pololu.com") or parts.path.rstrip("/") != f"/product/{product_id}" or parts.query:
            raise EvidenceError("Pololu URL must match its exact product_id")
        price = jsonld_price(cache.get(url), {"field": "sku", "value": product_id})
    else:
        raise EvidenceError("unsupported provider")
    return float(price / quantity)


def research_candidates(record, use_research):
    proposed = {}
    errors = []
    for field in ("source", "price"):
        if record.get(field + "_verified") is not True or (field == "price" and not use_research):
            continue
        try:
            if not isinstance(record.get("status"), str) or not record["status"] or not isinstance(record.get("notes"), str):
                raise EvidenceError("approved research requires status and notes")
            valid_url(record.get("evidence_url"))
            checked = record.get("checked_at")
            if not isinstance(checked, str):
                raise EvidenceError("approved research requires checked_at")
            datetime.fromisoformat(checked.replace("Z", "+00:00"))
            proposed[field] = valid_url(record.get(field)) if field == "source" else float(amount(record.get(field)))
        except (ValueError, TypeError) as exc:
            errors.append(f"{field}: {exc}")
    return proposed, errors


def audit(root, apply=False, use_research=False, fetch=None, include_estimates=False):
    root = Path(root)
    report = {"mode": "apply" if apply else "dry-run", "checked_at": datetime.now(timezone.utc).isoformat(),
              "use_research_prices": use_research, "include_estimates": include_estimates, "errors": [], "options": []}
    research = {}
    mappings = {}
    budgets = load_budgets(root, report["errors"])
    for path in sorted(root.glob("research_*.json")):
        for record, origin in read_records(path, report["errors"]):
            research.setdefault((record["file"], record["option"]), []).append((record, origin))
    mapping_path = root / "price_sources.json"
    if mapping_path.exists():
        for record, origin in read_records(mapping_path, report["errors"]):
            mappings.setdefault((record["file"], record["option"]), []).append((record, origin))
    else:
        report["errors"].append("price_sources.json: missing; no live price sources configured")
    cache = FetchCache(fetch)
    seen = set()
    hardware_paths = sorted((root / "json").glob("*.json"))
    if not hardware_paths:
        report["errors"].append("json/: no hardware JSON files found")
    for path in hardware_paths:
        try:
            original = loads(path.read_text(encoding="utf-8"))
            if not isinstance(original, dict):
                raise EvidenceError("hardware file must contain an object")
        except (OSError, ValueError) as exc:
            report["errors"].append(f"{path.name}: {exc}")
            continue
        updated = copy.deepcopy(original)
        for option, data in original.items():
            if option == "meta":
                continue
            key = (path.name, option)
            seen.add(key)
            entry = {"file": path.name, "option": option, "status": "unchanged", "current": {},
                     "changes": {}, "research": [], "live": [], "errors": [], "price_status": "unverified",
                     "budget_status": "absent", "source_kind": "unclassified"}
            report["options"].append(entry)
            if not isinstance(data, dict):
                entry["errors"].append("hardware option is not an object")
                entry["status"] = "error"
                continue
            entry["current"] = {k: data[k] for k in ("source", "price") if k in data}
            candidates = {"source": [], "price": []}
            invalid = set()
            included_component = any(r.get("price_kind") == "included_component" for r, _ in budgets.get(key, []))
            for record, origin in research.get(key, []):
                entry["research"].append({"record": origin, **record})
                proposed, errors = research_candidates(record, use_research and not included_component)
                entry["errors"].extend(f"{origin}: {e}" for e in errors)
                invalid.update(e.split(":", 1)[0] for e in errors)
                for field, value in proposed.items():
                    candidates[field].append(value)
                    if field == "price":
                        entry["price_status"] = "historical_research"
            configured = mappings.get(key, [])
            if included_component:
                entry["live_status"] = "included with parent; replacement prices do not apply"
            elif len(configured) > 1:
                entry["errors"].append("conflicting duplicate live source mappings")
                invalid.add("price")
            elif configured:
                mapping, origin = configured[0]
                entry["live"].append({"record": origin, **mapping})
                try:
                    observed = live_price(mapping, cache)
                    candidates["price"].append(observed)
                    entry["live"][-1]["observed_unit_price"] = observed
                    entry["price_status"] = "live_verified"
                except (ValueError, TypeError, KeyError) as exc:
                    entry["errors"].append(f"{origin}: {exc}")
            else:
                entry["live_status"] = "no configured live price source"
            for field, values in candidates.items():
                if len(set(values)) > 1:
                    entry["errors"].append(f"conflicting approved {field} values; retained original")
                    invalid.add(field)
                if values and field not in invalid and (field not in data or data[field] != values[0]):
                    entry["changes"][field] = values[0]
                    updated[option][field] = values[0]
            if "price" in invalid:
                entry["price_status"] = "conflict_or_invalid"
            if key in budgets:
                try:
                    budget = budget_candidate(budgets[key])
                    entry["budget"] = budget
                    has_verified_history = any(r.get("price_verified") is True for r, _ in research.get(key, []))
                    if (configured or has_verified_history) and not included_component:
                        entry["budget_status"] = "not_applicable_verified_product"
                    elif entry["errors"]:
                        entry["budget_status"] = "blocked_by_errors"
                    elif candidates["source"] and any(s != budget["source"] for s in candidates["source"]):
                        raise EvidenceError("budget source conflicts with an approved source; review the budget record")
                    elif include_estimates or included_component:
                        for field in ("source", "price"):
                            if data.get(field) != budget[field]:
                                entry["changes"][field] = budget[field]
                                updated[option][field] = budget[field]
                        entry["budget_status"] = "applied" if apply else "would_apply"
                        entry["price_status"] = budget["price_kind"]
                        entry["source_kind"] = budget["source_kind"]
                    elif all(data.get(field) == budget[field] for field in ("source", "price")):
                        entry["budget_status"] = "retained_estimate"
                        entry["price_status"] = budget["price_kind"]
                        entry["source_kind"] = budget["source_kind"]
                    else:
                        entry["budget_status"] = "requires_opt_in"
                except (ValueError, TypeError) as exc:
                    entry["budget_status"] = "invalid"
                    entry["errors"].append(f"budget: {exc}")
            entry["result"] = {**entry["current"], **entry["changes"]}
            if entry["changes"]:
                entry["status"] = "updated" if apply else "would-update"
            elif entry["errors"]:
                entry["status"] = "error"
        if apply and updated != original:
            path.write_text(json.dumps(updated, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    for key in sorted((research.keys() | mappings.keys() | budgets.keys()) - seen):
        report["errors"].append(f"unknown hardware option: {key[0]}/{key[1]}")
    report["summary"] = {"options": len(report["options"]),
                         "changed_options": sum(bool(e["changes"]) for e in report["options"]),
                         "options_with_errors": sum(bool(e["errors"]) for e in report["options"]),
                         "live_verified_prices": sum(e["price_status"] == "live_verified" for e in report["options"]),
                         "historical_research_prices": sum(e["price_status"] == "historical_research" for e in report["options"]),
                         "estimated_prices": sum(e["price_status"] == "estimate" for e in report["options"]),
                         "included_components": sum(e["price_status"] == "included_component" for e in report["options"]),
                         "unverified_prices": sum(e["price_status"] not in ("live_verified", "historical_research") for e in report["options"]),
                         "unclassified_prices": sum(e["price_status"] in ("unverified", "conflict_or_invalid") for e in report["options"]),
                         "global_errors": len(report["errors"]), "fetched_urls": len(cache.cache)}
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write approved source/price changes; default is dry-run")
    parser.add_argument("--use-research", action="store_true", help="allow explicitly verified historical research prices")
    parser.add_argument("--include-estimates", action="store_true", help="fill unresolved options from explicit labeled budget records")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent, help="hardware repository root")
    parser.add_argument("--report", type=Path, help="write full JSON audit report here instead of stdout")
    parser.add_argument("--csv-report", type=Path, help="also export a spreadsheet audit with units and estimate labels")
    args = parser.parse_args(argv)
    targets = [p.resolve() for p in (args.report, args.csv_report) if p is not None]
    protected = {p.resolve() for p in (args.root / "json").glob("*.json")}
    protected.update(p.resolve() for p in args.root.glob("research_*.json"))
    protected.update(p.resolve() for p in args.root.glob("budget_*.json"))
    protected.add((args.root / "price_sources.json").resolve())
    if len(targets) != len(set(targets)):
        parser.error("JSON and CSV reports require different output paths")
    for target in targets:
        if target.suffix == ".json" and (
            target.parent == (args.root / "json").resolve()
            or (target.parent == args.root.resolve() and target.name.startswith(("research_", "budget_")))
        ):
            parser.error("report path uses a reserved hardware or evidence input filename")
        if target in protected:
            parser.error("report path must not overwrite hardware, research, budgets, or live mappings")
    report = audit(args.root, args.apply, args.use_research, include_estimates=args.include_estimates)
    if args.csv_report:
        write_csv_report(report, args.csv_report)
    text = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.report:
        args.report.write_text(text, encoding="utf-8")
        summary = report["summary"]
        print(f"{report['mode']}: {summary['options']} options; "
              f"{summary['changed_options']} changed; "
              f"{summary['live_verified_prices']} live prices verified; "
              f"{summary['historical_research_prices']} dated observations; "
              f"{summary['estimated_prices']} estimates; "
              f"{summary['included_components']} included components; "
              f"{summary['unclassified_prices']} prices unclassified. Report: {args.report}")
    else:
        print(text, end="")
    return 1 if report["errors"] or report["summary"]["options_with_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
