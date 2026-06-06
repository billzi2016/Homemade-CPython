class Counter:
    def __init__(self, start=0):
        self.value = start

    def inc(self):
        self.value += 1
        return self.value


counter = Counter()
assert counter.inc() == 1
assert counter.inc() == 2
assert Counter(10).inc() == 11
