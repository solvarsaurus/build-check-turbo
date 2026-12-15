"""Plant tracker: plants with a watering interval, and the ones that need water today."""

from datetime import date, timedelta

PLANTS = []


def add_plant(name, every_days, last_watered):
    PLANTS.append({"name": name, "every_days": every_days, "last_watered": last_watered})


def needs_water(today=None):
    today = today or date.today()
    return [p["name"] for p in PLANTS if today - p["last_watered"] > timedelta(days=p["every_days"])]
