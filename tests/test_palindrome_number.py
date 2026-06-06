def is_palindrome(x):
    if x < 0:
        return False
    text = str(x)
    return text == text[::-1]


assert is_palindrome(121) is True
assert is_palindrome(-121) is False
assert is_palindrome(10) is False
