class Node:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


def is_balanced(root):
    def height(node):
        if node is None:
            return 0
        left = height(node.left)
        right = height(node.right)
        if left == -1 or right == -1 or abs(left - right) > 1:
            return -1
        return 1 + max(left, right)

    return height(root) != -1


good = Node(3, Node(9), Node(20, Node(15), Node(7)))
bad = Node(1, Node(2, Node(3, Node(4))))
assert is_balanced(good) is True
assert is_balanced(bad) is False
