def generate_parentheses(n):
    result = []

    def backtrack(path, left, right):
        if len(path) == 2 * n:
            result.append("".join(path))
            return
        if left < n:
            path.append("(")
            backtrack(path, left + 1, right)
            path.pop()
        if right < left:
            path.append(")")
            backtrack(path, left, right + 1)
            path.pop()

    backtrack([], 0, 0)
    return result


assert sorted(generate_parentheses(1)) == ["()"]
assert sorted(generate_parentheses(3)) == ["((()))", "(()())", "(())()", "()(())", "()()()"]
