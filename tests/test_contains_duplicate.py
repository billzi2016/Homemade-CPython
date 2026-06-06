def contains_duplicate(nums):
    return len(nums) != len(set(nums))


assert contains_duplicate([1, 2, 3, 1]) is True
assert contains_duplicate([1, 2, 3, 4]) is False
