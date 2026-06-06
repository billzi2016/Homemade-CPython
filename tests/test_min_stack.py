class MinStack:
    def __init__(self):
        self.stack = []
        self.min_stack = []

    def push(self, value):
        self.stack.append(value)
        if not self.min_stack or value <= self.min_stack[-1]:
            self.min_stack.append(value)

    def pop(self):
        value = self.stack.pop()
        if value == self.min_stack[-1]:
            self.min_stack.pop()
        return value

    def top(self):
        return self.stack[-1]

    def get_min(self):
        return self.min_stack[-1]


stack = MinStack()
stack.push(-2)
stack.push(0)
stack.push(-3)
assert stack.get_min() == -3
stack.pop()
assert stack.top() == 0
assert stack.get_min() == -2
