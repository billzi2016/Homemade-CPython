class Node:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


def invert_tree(root):
    if root is None:
        return None
    root.left, root.right = invert_tree(root.right), invert_tree(root.left)
    return root


tree = Node(4, Node(2, Node(1), Node(3)), Node(7, Node(6), Node(9)))
inverted = invert_tree(tree)
assert inverted.left.value == 7
assert inverted.right.value == 2
assert inverted.left.left.value == 9
