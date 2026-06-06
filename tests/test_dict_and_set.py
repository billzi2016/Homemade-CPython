data = {"a": 1, "b": 2}
data["c"] = 3
data["a"] += 4

keys = set(data.keys())
values = set(data.values())

assert data["a"] == 5
assert keys == {"a", "b", "c"}
assert values == {2, 3, 5}
