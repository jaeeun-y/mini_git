"""호출자가 제공한 인접 노드 함수로 동작하는 그래프 알고리즘."""

from collections import deque
from collections.abc import Callable, Iterable, Mapping
from typing import TypeVar

N = TypeVar("N")


def bfs(start: N, neighbors: Callable[[N], Iterable[N]]) -> dict[N, int]:
    """시작점에서 각 노드까지의 최단 거리(간선 수)를 반환한다. 시간·공간 O(V+E)."""
    distance = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for neighbor in neighbors(node):
            if neighbor not in distance:
                distance[neighbor] = distance[node] + 1
                queue.append(neighbor)
    return distance


def ancestors(start: N, parents: Callable[[N], Iterable[N]]) -> set[N]:
    """반복 탐색으로 자기 자신을 제외한 조상을 한 번씩 반환한다. O(V+E)."""
    visited: set[N] = set()
    stack = list(parents(start))
    while stack:
        node = stack.pop()
        if node not in visited:
            visited.add(node)
            stack.extend(parents(node))
    return visited


def shortest_path(start: N, end: N, neighbors: Callable[[N], Iterable[N]]) -> list[N] | None:
    """사전순으로 가장 앞선 최단 경로를 반환하며, 경로가 없으면 None을 반환한다. O(V+E)."""
    distances = bfs(end, neighbors)
    if start not in distances:
        return None
    path = [start]
    current = start
    while current != end:
        remaining = distances[current] - 1
        candidates = [node for node in neighbors(current) if distances.get(node) == remaining]
        # 내장 정렬을 쓰지 않고 다음 hash 후보 중 가장 작은 값을 고른다.
        if not candidates:
            return None
        chosen = candidates[0]
        for node in candidates[1:]:
            if node < chosen:
                chosen = node
        path.append(chosen)
        current = chosen
    return path


def topo_order(commits: Mapping[str, object], children: Mapping[str, list[str]], creation_order: list[str]) -> list[str]:
    """Kahn 알고리즘으로 부모 우선 순서를 반환한다. 사이클이 있으면 ValueError, 시간 O(V+E)."""
    indegree = {key: len(getattr(commit, "parents")) for key, commit in commits.items()}
    queue = deque(key for key in creation_order if key in indegree and indegree[key] == 0)
    ordered: list[str] = []
    while queue:
        key = queue.popleft()
        ordered.append(key)
        for child in children.get(key, []):
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    if len(ordered) != len(commits):
        raise ValueError("Cycle detected")
    return ordered
