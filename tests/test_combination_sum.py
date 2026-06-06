def combination_sum(candidates, target):
    result = []
    candidates = sorted(candidates)

    def backtrack(start, remain, path):
        if remain == 0:
            result.append(path[:])
            return
        for index in range(start, len(candidates)):
            value = candidates[index]
            if value > remain:
                break
            path.append(value)
            backtrack(index, remain - value, path)
            path.pop()

    backtrack(0, target, [])
    return result


answer = sorted(sorted(item) for item in combination_sum([2, 3, 6, 7], 7))
assert answer == [[2, 2, 3], [7]]
