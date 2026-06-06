def subsets(nums):
    result = [[]]
    for value in nums:
        result += [item + [value] for item in result]
    return result


answer = subsets([1, 2, 3])
normalized = sorted(sorted(item) for item in answer)
assert normalized == [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]
