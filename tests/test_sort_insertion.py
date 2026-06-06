def insertion_sort(nums):
    items = nums[:]
    for i in range(1, len(items)):
        key = items[i]
        j = i - 1
        while j >= 0 and items[j] > key:
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = key
    return items


assert insertion_sort([4, 3, 2, 1]) == [1, 2, 3, 4]
assert insertion_sort([2, 2, 1]) == [1, 2, 2]
