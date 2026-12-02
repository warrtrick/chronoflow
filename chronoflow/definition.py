from collections import defaultdict, deque
ALLOWED = {"http_request", "transform", "delay", "noop"}
def validate(definition):
    steps = definition.get("steps")
    if not isinstance(steps, list) or not steps: raise ValueError("steps must be a non-empty list")
    keys = [s.get("key") for s in steps]
    if any(not k for k in keys) or len(set(keys)) != len(keys): raise ValueError("step keys must be unique")
    known, graph, indegree = set(keys), defaultdict(list), {k: 0 for k in keys}
    for s in steps:
        if s.get("action") not in ALLOWED: raise ValueError(f"unsupported action: {s.get('action')}")
        for dep in s.get("depends_on", []):
            if dep not in known: raise ValueError(f"unknown dependency: {dep}")
            graph[dep].append(s["key"]); indegree[s["key"]] += 1
    q, seen = deque(k for k, n in indegree.items() if n == 0), 0
    while q:
        k = q.popleft(); seen += 1
        for child in graph[k]:
            indegree[child] -= 1
            if indegree[child] == 0: q.append(child)
    if seen != len(keys): raise ValueError("workflow contains a dependency cycle")
