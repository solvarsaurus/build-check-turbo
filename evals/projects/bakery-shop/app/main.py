from app.admin import daily_sales_report
from app.checkout import checkout
from app.login import login_page

if __name__ == "__main__":
    print(login_page())
    print(checkout([("croissant", 2)], True, print))
    print(daily_sales_report([{"id": 1, "items": [("cake", 1)]}]))
