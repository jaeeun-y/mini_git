"""키워드와 작성자 역색인."""

import re

from .models import Commit


class InvertedIndex:
    """정규화된 작성자와 메시지 단어를 커밋 hash 목록에 연결한다."""

    def __init__(self) -> None:
        self.authors: dict[str, list[str]] = {}
        self.words: dict[str, list[str]] = {}

    @staticmethod
    def tokens(text: str) -> set[str]:
        """색인과 검색에 같은 규칙을 적용해 유니코드 단어를 정규화한다."""
        return {token.casefold() for token in re.findall(r"[^\W_]+", text, flags=re.UNICODE)}

    def add(self, commit: Commit) -> None:
        """새 커밋을 작성자와 단어 색인에 한 번씩 추가한다."""
        self.authors.setdefault(commit.author.casefold(), []).append(commit.hash)
        for token in self.tokens(commit.message):
            self.words.setdefault(token, []).append(commit.hash)

    def search_author(self, author: str) -> list[str]:
        """대소문자를 구분하지 않는 정확한 작성자 검색 결과 hash를 반환한다."""
        return list(self.authors.get(author.casefold(), []))

    def search_word(self, word: str) -> list[str]:
        """정규화한 단어가 메시지에 포함된 커밋의 hash를 반환한다."""
        tokens = self.tokens(word)
        if len(tokens) != 1:
            return []
        return list(self.words.get(next(iter(tokens)), []))
