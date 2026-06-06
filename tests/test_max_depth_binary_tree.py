class Node:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


def max_depth(root):
    if root is None:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))


tree = Node(3, Node(9), Node(20, Node(15), Node(7)))
assert max_depth(tree) == 3
