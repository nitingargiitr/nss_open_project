"""Map config district names to spellings used in government datasets."""

DISTRICT_ALIASES: dict[str, list[str]] = {
    "Puri": ["puri"],
    "Kendrapara": ["kendrapara"],
    "Balasore": ["balasore", "baleshwar", "baleswar"],
    "Jagatsinghpur": ["jagatsinghpur", "jagatsinghapur"],
    "Bhadrak": ["bhadrak"],
}


def district_mentioned(districts_field: str | float, canonical_name: str) -> bool:
    if not isinstance(districts_field, str) or not districts_field.strip():
        return False
    low = districts_field.lower()
    return any(alias in low for alias in DISTRICT_ALIASES[canonical_name])
