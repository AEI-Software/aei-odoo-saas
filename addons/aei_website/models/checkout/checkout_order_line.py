"""Order line of the checkout: the catalogue price, the months bought and the discount (HU-12)."""
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def order_line_values(monthly_price, months, total_amount):
    """Return ``(quantity, price_unit, discount)`` so that quantity x price x (1 - discount%) = total.

    The line keeps the catalogue monthly price and carries the savings as a discount, so the
    catalogue is never distorted and the subscription knows how many months were paid.
    A free trial (total 0) is a single month at no cost.
    """
    total = Decimal(str(total_amount))
    if total <= 0:
        return 1.0, 0.0, 0.0
    gross = Decimal(str(monthly_price)) * months
    discount = ((1 - total / gross) * 100).quantize(CENT, rounding=ROUND_HALF_UP) if gross else Decimal(0)
    return float(months), float(monthly_price), float(max(discount, Decimal(0)))
