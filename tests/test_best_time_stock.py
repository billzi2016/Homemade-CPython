def max_profit(prices):
    best_buy = prices[0]
    best_profit = 0
    for price in prices[1:]:
        if price < best_buy:
            best_buy = price
        else:
            best_profit = max(best_profit, price - best_buy)
    return best_profit


assert max_profit([7, 1, 5, 3, 6, 4]) == 5
assert max_profit([7, 6, 4, 3, 1]) == 0
