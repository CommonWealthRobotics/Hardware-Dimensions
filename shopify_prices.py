"""Exact product and variant prices from Shopify product and catalog endpoints."""

from urllib.parse import urlsplit

from price_validation import EvidenceError, amount, loads, valid_url


def shopify_price(mapping, cache):
    url = valid_url(mapping.get("url"))
    catalog = mapping.get("provider") == "shopify_catalog"
    if not catalog and not urlsplit(url).path.endswith(".js"):
        raise EvidenceError("Shopify URL must be an exact product .js endpoint")
    for field in ("product_id", "variant_id"):
        if isinstance(mapping.get(field), bool) or not str(mapping.get(field, "")).isdigit():
            raise EvidenceError(f"Shopify requires exact {field}")
    document = loads(cache.get(url))
    if catalog:
        products = document.get("products") if isinstance(document, dict) else None
        if not isinstance(products, list):
            raise EvidenceError("Shopify catalog requires a products list")
        matches = [p for p in products if isinstance(p, dict) and str(p.get("id")) == str(mapping["product_id"])]
        if len(matches) != 1:
            raise EvidenceError("expected exactly one matching Shopify product")
        product = matches[0]
    else:
        product = document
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
    if catalog and "currency" in document and document["currency"] != currency:
        raise EvidenceError("Shopify catalog currency mismatch")
    variants = product.get("variants", [])
    if not isinstance(variants, list):
        raise EvidenceError("invalid Shopify variants")
    matches = [v for v in variants if isinstance(v, dict) and str(v.get("id")) == str(mapping["variant_id"])]
    if len(matches) != 1:
        raise EvidenceError("expected exactly one matching Shopify variant")
    variant = matches[0]
    for field in ("sku", "variant_title"):
        if field in mapping:
            expected = mapping[field]
            actual = variant.get("title" if field == "variant_title" else field)
            if not isinstance(expected, str) or not expected or actual != expected:
                raise EvidenceError(f"Shopify variant {field} mismatch")
    cents = variant.get("price")
    if type(cents) is not int:
        raise EvidenceError("Shopify variant price must be integer cents")
    return amount(cents) / 100
