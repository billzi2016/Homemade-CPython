def collect(a, b=2, *args, **kwargs):
    return a, b, args, kwargs


result = collect(1, 3, 4, 5, x=6, y=7)
assert result == (1, 3, (4, 5), {"x": 6, "y": 7})
