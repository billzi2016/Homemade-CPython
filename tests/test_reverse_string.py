def reverse_string(text):
    chars = list(text)
    left = 0
    right = len(chars) - 1
    while left < right:
        chars[left], chars[right] = chars[right], chars[left]
        left += 1
        right -= 1
    return "".join(chars)


assert reverse_string("abcd") == "dcba"
assert reverse_string("a") == "a"
