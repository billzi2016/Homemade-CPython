def bubble_sort(nums):
    items = nums[:]
    n = len(items)
    for i in range(n):
        for j in range(0, n - i - 1):
            if items[j] > items[j + 1]:
                items[j], items[j + 1] = items[j + 1], items[j]
    return items


assert bubble_sort([]) == []
assert bubble_sort([3]) == [3]
assert bubble_sort([3, 1, 2]) == [1, 2, 3]
assert bubble_sort([5, 1, 4, 2, 8]) == [1, 2, 4, 5, 8]
