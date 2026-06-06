def is_anagram(a, b):
    return sorted(a) == sorted(b)


assert is_anagram("anagram", "nagaram") is True
assert is_anagram("rat", "car") is False
