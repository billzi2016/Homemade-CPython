def clone_list(values):
    return values[:]


original = [[1], [2], [3]]
copied = clone_list(original)
assert copied == [[1], [2], [3]]
assert copied is not original

copied.append([4])
assert original == [[1], [2], [3]]
