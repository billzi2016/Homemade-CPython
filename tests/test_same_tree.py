class Node:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


def is_same_tree(a, b):
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return (
        a.value == b.value
        and is_same_tree(a.left, b.left)
        and is_same_tree(a.right, b.right)
    )


tree1 = Node(1, Node(2), Node(3))
tree2 = Node(1, Node(2), Node(3))
tree3 = Node(1, Node(2), Node(4))
assert is_same_tree(tree1, tree2) is True
assert is_same_tree(tree1, tree3) is False
