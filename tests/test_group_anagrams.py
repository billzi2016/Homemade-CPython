def group_anagrams(words):
    groups = {}
    for word in words:
        key = "".join(sorted(word))
        groups.setdefault(key, []).append(word)
    return list(groups.values())


result = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
normalized = sorted(sorted(group) for group in result)
assert normalized == [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
