text = "  hello world  "

assert text.strip() == "hello world"
assert text.upper() == "  HELLO WORLD  "
assert "world" in text
assert text.replace("world", "python").strip() == "hello python"
