from app.cart import PRICES


def daily_sales_report(orders):
    lines = []
    grand = 0
    for order in orders:
        total = 0
        for name, qty in order["items"]:
            total = total + PRICES[name] * qty
        total = round(total, 2)
        grand += total
        lines.append(f"{order['id']}: {total:.2f}")
    lines.append(f"TOTAL: {grand:.2f}")
    return "\n".join(lines)
