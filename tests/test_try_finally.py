def run_order():
    result = []
    try:
        result.append("try")
        return result
    finally:
        result.append("finally")


assert run_order() == ["try", "finally"]
