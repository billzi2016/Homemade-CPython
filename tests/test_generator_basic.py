def countdown(n):
    while n > 0:
        yield n
        n -= 1


gen = countdown(3)
assert list(gen) == [3, 2, 1]
