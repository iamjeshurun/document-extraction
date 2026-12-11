"""Normalize supported printed amounts to integer hundredths."""
import re

CURRENCY = r"(?:Rp\.?|IDR|USD|EUR|GBP|JPY|INR|[$€£¥₹])"
NUMBER = r"[0-9](?:[0-9.,\u00a0\u202f '’]*[0-9])?"
AMOUNT_TOKEN = rf"(?:{CURRENCY}[ \t\u00a0\u202f]*)?{NUMBER}(?:[ \t\u00a0\u202f]*{CURRENCY})?"
TOKEN = re.compile(rf"(?P<prefix>{CURRENCY})?[ \t]*(?P<number>{NUMBER})[ \t]*(?P<suffix>{CURRENCY})?", re.IGNORECASE)


def parse_amount_cents(raw: str) -> int | None:
    """Treat a single 3-digit suffix as grouping and 1–2 digits as decimals.

    Grouped integers need a consistent separator. Currency markers are accepted
    as print syntax only. No conversion or currency-specific scale is applied.
    """
    normalized = raw.translate(str.maketrans({"\u00a0": " ", "\u202f": " ", "’": "'"})).strip()
    match = TOKEN.fullmatch(normalized)
    if not match or (match["prefix"] and match["suffix"]):
        return None

    number = match["number"]
    decimal = re.search(r"([.,])([0-9]{1,2})$", number)
    whole = number[:decimal.start()] if decimal else number
    fractional = decimal[2].ljust(2, "0") if decimal else "00"
    if re.fullmatch(r"[0-9]+", whole):
        digits = whole
    else:
        group = re.fullmatch(r"[0-9]{1,3}([., '])[0-9]{3}(?:\1[0-9]{3})*", whole)
        if not group or (decimal and group[1] == decimal[1]):
            return None
        digits = whole.replace(group[1], "")
    return int(digits + fractional) if len(digits) <= 18 else None
