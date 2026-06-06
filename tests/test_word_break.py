def word_break(text, words):
    word_set = set(words)
    dp = [False] * (len(text) + 1)
    dp[0] = True
    for end in range(1, len(text) + 1):
        for start in range(end):
            if dp[start] and text[start:end] in word_set:
                dp[end] = True
                break
    return dp[-1]


assert word_break("leetcode", ["leet", "code"]) is True
assert word_break("catsandog", ["cats", "dog", "sand", "and", "cat"]) is False
