nums = [1, 2, 3, 4]
a, b, *rest = nums

pair = (5, 6)
x, y = pair

merged = [*nums, *pair]

assert a == 1
assert b == 2
assert rest == [3, 4]
assert (x, y) == (5, 6)
assert merged == [1, 2, 3, 4, 5, 6]
