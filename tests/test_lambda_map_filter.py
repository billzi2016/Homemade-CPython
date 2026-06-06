nums = [1, 2, 3, 4, 5]
doubled = list(map(lambda x: x * 2, nums))
odds = list(filter(lambda x: x % 2 == 1, nums))

assert doubled == [2, 4, 6, 8, 10]
assert odds == [1, 3, 5]
