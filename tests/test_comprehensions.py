squares = [x * x for x in range(6)]
evens = {x for x in range(10) if x % 2 == 0}
mapping = {x: x * x for x in range(4)}

assert squares == [0, 1, 4, 9, 16, 25]
assert evens == {0, 2, 4, 6, 8}
assert mapping == {0: 0, 1: 1, 2: 4, 3: 9}
