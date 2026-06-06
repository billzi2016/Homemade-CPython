text = "a,b,c"
parts = text.split(",")
joined = "-".join(parts)

assert parts == ["a", "b", "c"]
assert joined == "a-b-c"
