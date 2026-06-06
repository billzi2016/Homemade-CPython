def min_cost_climbing_stairs(cost):
    prev2 = 0
    prev1 = 0
    for value in reversed(cost):
        prev2, prev1 = prev1, min(prev1, prev2) + value
    return min(prev1, prev2)


assert min_cost_climbing_stairs([10, 15, 20]) == 15
assert min_cost_climbing_stairs([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]) == 6
