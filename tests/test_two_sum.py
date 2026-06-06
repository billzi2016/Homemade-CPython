def two_sum(nums, target):
    seen = {}
    for index, value in enumerate(nums):
        remain = target - value
        if remain in seen:
            return [seen[remain], index]
        seen[value] = index
    return []


assert two_sum([2, 7, 11, 15], 9) == [0, 1]
assert two_sum([3, 2, 4], 6) == [1, 2]
