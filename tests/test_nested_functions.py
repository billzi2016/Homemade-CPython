def make_adder(base):
    def add(x):
        return base + x

    return add


add_five = make_adder(5)
assert add_five(3) == 8
assert make_adder(10)(7) == 17
