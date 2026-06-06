def daily_temperatures(temps):
    answer = [0] * len(temps)
    stack = []
    for index, value in enumerate(temps):
        while stack and temps[stack[-1]] < value:
            prev = stack.pop()
            answer[prev] = index - prev
        stack.append(index)
    return answer


assert daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
