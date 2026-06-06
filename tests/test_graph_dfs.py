def dfs(graph, start):
    seen = set()
    order = []

    def visit(node):
        if node in seen:
            return
        seen.add(node)
        order.append(node)
        for neighbor in graph.get(node, []):
            visit(neighbor)

    visit(start)
    return order


graph = {
    1: [2, 3],
    2: [4],
    3: [],
    4: [],
}

assert dfs(graph, 1) == [1, 2, 4, 3]
