"""Disjoint-set (union-find) over string ids, used to turn pairwise matches into clusters."""

from __future__ import annotations


def find(parent: dict[str, str], item: str) -> str:
    """Root of ``item``'s set, halving the path as it goes."""
    while parent[item] != item:
        parent[item] = parent[parent[item]]
        item = parent[item]
    return item


def union(parent: dict[str, str], left: str, right: str) -> None:
    """Merge the sets of ``left`` and ``right``; ``left``'s root survives."""
    left_root = find(parent, left)
    right_root = find(parent, right)
    if left_root != right_root:
        parent[right_root] = left_root
