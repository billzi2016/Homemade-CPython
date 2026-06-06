words = ["pear", "apple", "fig", "banana"]
by_length = sorted(words, key=len)
by_last_char = sorted(words, key=lambda item: item[-1])

assert by_length == ["fig", "pear", "apple", "banana"]
assert by_last_char == ["banana", "apple", "fig", "pear"]
