state = []


def left():
    state.append("left")
    return False


def right():
    state.append("right")
    return True


value = left() and right()
assert value is False
assert state == ["left"]
