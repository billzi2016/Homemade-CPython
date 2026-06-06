def parse_positive(value):
    if value < 0:
        raise ValueError("negative")
    return value


try:
    parse_positive(-1)
    raised = False
except ValueError:
    raised = True

assert parse_positive(5) == 5
assert raised is True
