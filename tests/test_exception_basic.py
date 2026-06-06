def safe_div(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        return None


assert safe_div(6, 2) == 3
assert safe_div(6, 0) is None
