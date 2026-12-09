from app.cart import PRICES, cart_total


def checkout(items, is_member, pay):
    total = cart_total(items, is_member)
    average_item_price = total / len(items)
    receipt_line = f"{len(items)} items, avg {average_item_price:.2f}"
    pay(total)
    return {"total": total, "summary": receipt_line}


def order_total_for_display(items):
    total = 0
    for name, qty in items:
        total = total + PRICES[name] * qty
    return round(total, 2)
