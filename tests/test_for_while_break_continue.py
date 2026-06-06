def collect_values(limit):
    result = []
    number = 0
    while number < limit:
        number += 1
        if number % 2 == 0:
            continue
        result.append(number)
        if len(result) == 3:
            break
    return result


assert collect_values(10) == [1, 3, 5]
