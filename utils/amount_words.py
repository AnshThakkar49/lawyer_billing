from decimal import ROUND_HALF_UP, Decimal

_ones = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _whole(n: int) -> str:
    """Indian system: crore, lakh, thousand, hundred."""
    for size, name in ((10_000_000, "Crore"), (100_000, "Lakh"), (1_000, "Thousand"), (100, "Hundred")):
        if n >= size:
            head = f"{_whole(n // size)} {name}"
            return f"{head} {_whole(n % size)}".strip()
    if n < 20:
        return _ones[n]
    return f"{_tens[n // 10]} {_ones[n % 10]}".strip()


def amount_to_words(amount) -> str:
    """1700 -> 'One Thousand Seven Hundred Only', 10.5 -> 'Ten and Fifty Paise Only'"""
    total_paise = int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    rupees, paise = divmod(total_paise, 100)
    words = _whole(rupees) or "Zero"
    if paise:
        words += f" and {_whole(paise)} Paise"
    return words + " Only"
