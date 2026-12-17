"""Mini Git 모델의 저장소 상태와 동작."""

from datetime import datetime, timezone

from .graph import ancestors, shortest_path, topo_order
from .index import InvertedIndex
from .models import Commit
from .sorting import merge_sort


class Repository:
    """커밋, 브랜치 포인터, HEAD, 사용자, 그래프 연결, 색인을 관리한다."""

    def __init__(self) -> None:
        self.initialized = False
        self.user = ""
        self.branches: dict[str, str | None] = {}
        self.head: str | None = None
        self.commits: dict[str, Commit] = {}
        self.children: dict[str, list[str]] = {}
        self.creation_order: list[str] = []
        self.index = InvertedIndex()
        self._counter = 0

    def init(self, user: str) -> None:
        """상태를 초기화하고 비어 있는 main 브랜치를 만든다. 사용자 이름은 필수다."""
        if not user.strip():
            raise ValueError("Invalid args")
        self.__init__()
        self.initialized = True
        self.user = user.strip()
        self.branches["main"] = None
        self.head = "main"

    def require_initialized(self) -> None:
        """저장소가 초기화되지 않았고 명령 실행이 필요하면 사용자 오류를 낸다."""
        if not self.initialized:
            raise ValueError("Not initialized. Run INIT first.")

    def commit(self, message: str) -> Commit:
        """커밋을 만들고 HEAD의 브랜치만 이동시킨 뒤 색인을 갱신한다. O(M)."""
        self.require_initialized()
        if not message.strip():
            raise ValueError("Invalid args")
        assert self.head is not None
        parent = self.branches[self.head]
        self._counter += 1
        commit_hash = f"c{self._counter:06d}"
        item = Commit(commit_hash, message.strip(), self.user, datetime.now(timezone.utc), (parent,) if parent else ())
        self.commits[commit_hash] = item
        self.children[commit_hash] = []
        self.creation_order.append(commit_hash)
        if parent:
            self.children[parent].append(commit_hash)
        self.branches[self.head] = commit_hash
        self.index.add(item)
        return item

    def branch(self, name: str) -> None:
        """현재 브랜치 끝을 가리키는 새 브랜치를 만든다."""
        self.require_initialized()
        if not name or name in self.branches:
            raise ValueError("Invalid args" if not name else f"Branch already exists: {name}")
        assert self.head is not None
        self.branches[name] = self.branches[self.head]

    def switch(self, name: str) -> None:
        """HEAD를 기존 브랜치 이름으로 옮긴다."""
        self.require_initialized()
        if name not in self.branches:
            raise ValueError(f"Unknown branch: {name}")
        self.head = name

    def log(self, sort_by: str | None = None) -> list[Commit]:
        """모든 커밋을 부모 우선으로 반환하고, 준비된 노드는 요청한 기준으로 우선 선택한다."""
        self.require_initialized()
        ordered_ids = topo_order(self.commits, self.children, self.creation_order)
        if sort_by is None:
            return [self.commits[key] for key in ordered_ids]

        def before(a: Commit, b: Commit) -> bool:
            ka = (a.author.casefold(), a.timestamp, a.hash) if sort_by == "author" else (a.timestamp, a.hash)
            kb = (b.author.casefold(), b.timestamp, b.hash) if sort_by == "author" else (b.timestamp, b.hash)
            return ka < kb

        # 위상 제약을 지키기 위해 지금 출력할 수 있는 후보 안에서만 정렬 기준을 적용한다.
        indegree = {key: len(commit.parents) for key, commit in self.commits.items()}
        ready = [key for key in self.creation_order if indegree[key] == 0]
        result: list[Commit] = []
        while ready:
            candidates = [self.commits[key] for key in ready]
            chosen = merge_sort(candidates, before)[0]
            ready.remove(chosen.hash)
            result.append(chosen)
            for child in self.children[chosen.hash]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
        return result

    def ancestors(self, commit_hash: str) -> list[str]:
        """자기 자신을 제외한 조상을 시각과 hash 순으로 반환한다."""
        self.require_initialized()
        if commit_hash not in self.commits:
            raise ValueError(f"Unknown commit: {commit_hash}")
        found = ancestors(commit_hash, lambda key: self.commits[key].parents)
        return merge_sort(list(found), lambda a, b: (self.commits[a].timestamp, a) < (self.commits[b].timestamp, b))

    def path(self, start: str, end: str) -> list[str] | None:
        """무방향 부모·자식 그래프에서 최단 경로를 찾고, 동률이면 hash 경로 순으로 고른다."""
        self.require_initialized()
        for key in (start, end):
            if key not in self.commits:
                raise ValueError(f"Unknown commit: {key}")
        def neighbors(key: str) -> list[str]:
            result = list(self.commits[key].parents)
            for child in self.children[key]:
                if child not in result:
                    result.append(child)
            return result
        return shortest_path(start, end, neighbors)

    def search(self, query: str, author: bool = False) -> list[Commit]:
        """역색인에서 일치 항목을 찾아 커밋 생성 순서로 반환한다."""
        self.require_initialized()
        hashes = self.index.search_author(query) if author else self.index.search_word(query)
        return [self.commits[key] for key in hashes]
