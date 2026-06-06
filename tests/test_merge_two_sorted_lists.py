class ListNode:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


def merge_two_lists(a, b):
    dummy = ListNode(0)
    tail = dummy
    while a is not None and b is not None:
        if a.value <= b.value:
            tail.next = a
            a = a.next
        else:
            tail.next = b
            b = b.next
        tail = tail.next
    tail.next = a if a is not None else b
    return dummy.next


def to_list(head):
    result = []
    while head is not None:
        result.append(head.value)
        head = head.next
    return result


left = ListNode(1, ListNode(2, ListNode(4)))
right = ListNode(1, ListNode(3, ListNode(4)))
assert to_list(merge_two_lists(left, right)) == [1, 1, 2, 3, 4, 4]
