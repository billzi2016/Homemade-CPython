def num_decodings(text):
    if not text or text[0] == "0":
        return 0
    prev2 = 1
    prev1 = 1
    for i in range(1, len(text)):
        current = 0
        if text[i] != "0":
            current += prev1
        if 10 <= int(text[i - 1:i + 1]) <= 26:
            current += prev2
        prev2, prev1 = prev1, current
    return prev1


assert num_decodings("12") == 2
assert num_decodings("226") == 3
assert num_decodings("06") == 0
