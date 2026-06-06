letters = ["a", "b", "c"]
nums = [1, 2, 3]

pairs = list(zip(letters, nums))
indexed = list(enumerate(letters))

assert pairs == [("a", 1), ("b", 2), ("c", 3)]
assert indexed == [(0, "a"), (1, "b"), (2, "c")]
