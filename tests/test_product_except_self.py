def product_except_self(nums):
    length = len(nums)
    answer = [1] * length
    prefix = 1
    for i in range(length):
        answer[i] = prefix
        prefix *= nums[i]
    suffix = 1
    for i in range(length - 1, -1, -1):
        answer[i] *= suffix
        suffix *= nums[i]
    return answer


assert product_except_self([1, 2, 3, 4]) == [24, 12, 8, 6]
