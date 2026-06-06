nums = [0, 1, 2, 3, 4, 5]

assert nums[:3] == [0, 1, 2]
assert nums[2:] == [2, 3, 4, 5]
assert nums[::2] == [0, 2, 4]
assert nums[::-1] == [5, 4, 3, 2, 1, 0]
