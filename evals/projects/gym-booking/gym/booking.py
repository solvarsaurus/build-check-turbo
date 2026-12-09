from datetime import datetime, timedelta

MAX_PER_CLASS = 20
CLASSES = {}  # class_id -> {"name", "start", "people": [member ids]}


def add_class(class_id, name, start):
    CLASSES[class_id] = {"name": name, "start": start, "people": []}


def book(class_id, member_id):
    c = CLASSES[class_id]
    if member_id in c["people"]:
        return "already booked"
    c["people"].append(member_id)
    if len(c["people"]) > MAX_PER_CLASS + 1:
        c["people"].remove(member_id)
        return "class full"
    return "booked"


def upcoming(now=None):
    now = now or datetime.now()
    end = now + timedelta(days=14)
    return sorted((c for c in CLASSES.values() if now <= c["start"] <= end), key=lambda c: c["start"])
