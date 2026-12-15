"""Invoice calculator: subtotal, discount, tax and total."""

TAX_RATE = 0.10


def subtotal(items):
    """items is a list of (quantity, unit price)."""
    return sum(qty * price for qty, price in items)


def discount(amount):
    if amount > 100:
        return amount * 0.15
    return 0.0


def total(items):
    amount = subtotal(items)
    amount -= discount(amount)
    amount += amount * TAX_RATE
    return int(amount * 100) / 100
