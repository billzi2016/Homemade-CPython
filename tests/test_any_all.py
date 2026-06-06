nums = [2, 4, 6]
mixed = [0, 1, 2]

assert all(x % 2 == 0 for x in nums) is True
assert any(x % 2 == 1 for x in nums) is False
assert any(mixed) is True
assert all(mixed) is False
