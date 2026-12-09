def class_price(kind, day, member, hour):
    if kind == "yoga":
        if day in ("sat", "sun"):
            if member:
                if hour < 12:
                    return 8
                else:
                    return 9
            else:
                if hour < 12:
                    return 14
                else:
                    return 15
        else:
            if member:
                if hour < 12:
                    return 7
                else:
                    return 8
            else:
                if hour < 12:
                    return 12
                else:
                    return 13
    elif kind == "spin":
        if day in ("sat", "sun"):
            if member:
                if hour < 12:
                    return 9
                else:
                    return 10
            else:
                if hour < 12:
                    return 15
                else:
                    return 16
        else:
            if member:
                if hour < 12:
                    return 8
                else:
                    return 9
            else:
                if hour < 12:
                    return 13
                else:
                    return 14
    elif kind == "boxing":
        if day in ("sat", "sun"):
            if member:
                return 11
            else:
                return 17
        else:
            if member:
                return 10
            else:
                return 16
    return None
