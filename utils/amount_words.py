_ones = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _below_thousand(n: int) -> str:
    if n == 0:
        return ""
    elif n < 20:
        return _ones[n]
    elif n < 100:
        rest = _ones[n % 10]
        return _tens[n // 10] + (" " + rest if rest else "")
    else:
        rest = _below_thousand(n % 100)
        return _ones[n // 100] + " Hundred" + (" " + rest if rest else "")


def amount_to_words(amount: float) -> str:
    """Convert a numeric amount to Indian-system words e.g. 1700 → 'One Thousand Seven Hundred Only'"""
    n = int(round(amount))
    if n == 0:
        return "Zero Only"

    parts = []
    crore = n // 10_000_000
    n %= 10_000_000
    lakh = n // 100_000
    n %= 100_000
    thousand = n // 1_000
    n %= 1_000
    rest = n

    if crore:
        parts.append(_below_thousand(crore) + " Crore")
    if lakh:
        parts.append(_below_thousand(lakh) + " Lakh")
    if thousand:
        parts.append(_below_thousand(thousand) + " Thousand")
    if rest:
        parts.append(_below_thousand(rest))

    return " ".join(parts) + " Only"
