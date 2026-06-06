def append_value(value, items=None):
    if items is None:
        items = []
    items.append(value)
    return items


assert append_value(1) == [1]
assert append_value(2) == [2]
assert append_value(3, [10]) == [10, 3]
