def fib_dp(n):
    if n <= 1:
        return n
    a = 0
    b = 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


assert fib_dp(0) == 0
assert fib_dp(1) == 1
assert fib_dp(10) == 55
assert fib_dp(15) == 610
