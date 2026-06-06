class ListNode:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


def reverse_list(head):
    prev = None
    current = head
    while current is not None:
        next_node = current.next
        current.next = prev
        prev = current
        current = next_node
    return prev


def to_list(head):
    result = []
    while head is not None:
        result.append(head.value)
        head = head.next
    return result


head = ListNode(1, ListNode(2, ListNode(3)))
assert to_list(reverse_list(head)) == [3, 2, 1]
