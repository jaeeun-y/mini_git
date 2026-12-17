"""Python 정렬 API를 쓰지 않고 구현한 정렬 알고리즘."""

from collections.abc import Callable, Sequence
from typing import TypeVar

T = TypeVar("T")


def merge_sort(items: Sequence[T], before: Callable[[T, T], bool]) -> list[T]:
    """안정 병합 정렬 결과를 새 목록으로 반환한다. 시간 O(n log n), 공간 O(n)."""
    if len(items) < 2:
        return list(items)
    middle = len(items) // 2
    left = merge_sort(items[:middle], before)
    right = merge_sort(items[middle:], before)
    merged: list[T] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if before(right[j], left[i]):
            merged.append(right[j])
            j += 1
        else:
            merged.append(left[i])
            i += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
