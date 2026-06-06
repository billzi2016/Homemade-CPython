def count_primes(n):
    count = 0
    for value in range(2, n + 1):
        is_prime = True
        divisor = 2
        while divisor * divisor <= value:
            if value % divisor == 0:
                is_prime = False
                break
            divisor += 1
        if is_prime:
            count += 1
    return count


assert count_primes(1) == 0
assert count_primes(10) == 4
assert count_primes(20) == 8
