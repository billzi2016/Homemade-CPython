def is_valid_anagram(a, b):
    if len(a) != len(b):
        return False
    counter = {}
    for ch in a:
        counter[ch] = counter.get(ch, 0) + 1
    for ch in b:
        if ch not in counter:
            return False
        counter[ch] -= 1
        if counter[ch] < 0:
            return False
    return True


assert is_valid_anagram("listen", "silent") is True
assert is_valid_anagram("hello", "bello") is False
