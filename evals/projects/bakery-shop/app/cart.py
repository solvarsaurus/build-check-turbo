MEMBER_DISCOUNT = 0.15  # members get a discount on every order

PRICES = {"croissant": 3.5, "baguette": 4.0, "sourdough": 7.25, "cake": 32.0}


def cart_total(items, is_member):
    total = 0
    for name, qty in items:
        total = total + PRICES[name] * qty
    if is_member:
        total = total - total * MEMBER_DISCOUNT
    return round(total, 2)
