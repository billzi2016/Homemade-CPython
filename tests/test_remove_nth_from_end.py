class ListNode:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


def remove_nth_from_end(head, n):
    dummy = ListNode(0, head)
    fast = dummy
    slow = dummy
    for _ in range(n + 1):
        fast = fast.next
    while fast is not None:
        fast = fast.next
        slow = slow.next
    slow.next = slow.next.next
    return dummy.next


def to_list(head):
    result = []
    while head is not None:
        result.append(head.value)
        head = head.next
    return result


head = ListNode(1, ListNode(2, ListNode(3, ListNode(4, ListNode(5)))))
assert to_list(remove_nth_from_end(head, 2)) == [1, 2, 3, 5]
