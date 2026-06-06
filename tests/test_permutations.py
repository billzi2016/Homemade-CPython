def permute(nums):
    result = []

    def backtrack(path, used):
        if len(path) == len(nums):
            result.append(path[:])
            return
        for index, value in enumerate(nums):
            if used[index]:
                continue
            used[index] = True
            path.append(value)
            backtrack(path, used)
            path.pop()
            used[index] = False

    backtrack([], [False] * len(nums))
    return result


answer = permute([1, 2, 3])
assert len(answer) == 6
assert [1, 2, 3] in answer
assert [3, 2, 1] in answer
