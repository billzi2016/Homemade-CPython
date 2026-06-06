def gcd(a, b):
    while b != 0:
        a, b = b, a % b
    return a


assert gcd(48, 18) == 6
assert gcd(21, 14) == 7
assert gcd(17, 13) == 1
