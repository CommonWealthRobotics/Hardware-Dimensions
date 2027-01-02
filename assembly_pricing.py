"""All-or-nothing pricing for explicitly reviewed component assemblies."""

from decimal import Decimal

from price_validation import EvidenceError, amount


def assembly_price(mapping, cache, component_price):
    components = mapping.get("components")
    if not isinstance(components, list) or not components:
        raise EvidenceError("assembly requires a nonempty components list")
    total = Decimal(0)
    for component in components:
        if not isinstance(component, dict):
            raise EvidenceError("assembly component must be an object")
        name = component.get("name")
        if not isinstance(name, str) or not name.strip():
            raise EvidenceError("assembly component requires a name")
        quantity = component.get("quantity")
        if type(quantity) is not int or quantity <= 0:
            raise EvidenceError(f"{name}: quantity must be an explicit positive integer")
        if component.get("provider") == "assembly":
            raise EvidenceError("nested assemblies are not supported; list explicit supplier components")
        try:
            total += amount(component_price(component, cache)) * quantity
        except (ValueError, TypeError, KeyError) as exc:
            raise EvidenceError(f"{name}: {exc}") from exc
    return amount(total)
