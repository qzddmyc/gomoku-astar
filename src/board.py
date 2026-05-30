"""棋盘状态定义与操作模块"""
from __future__ import annotations
from typing import List, Optional, Tuple
import numpy as np

EMPTY = 0
BLACK = 1   # 黑棋（先手，通常是人类）
WHITE = 2   # 白棋（后手，通常是 AI）
BOARD_SIZE = 15


class Board:
    """
    五子棋棋盘。
    grid: numpy int8 数组，0=空，1=黑，2=白。
    """

    def __init__(self, size: int = BOARD_SIZE) -> None:
        self.size = size
        self.grid: np.ndarray = np.zeros((size, size), dtype=np.int8)
        self.last_move: Optional[Tuple[int, int]] = None
        self._history: List[Tuple[int, int, int]] = []   # (row, col, player)

    # ── 基本属性 ──────────────────────────────────────────────────────────────

    @property
    def move_count(self) -> int:
        return len(self._history)

    # ── 克隆 ──────────────────────────────────────────────────────────────────

    def copy(self) -> Board:
        b = Board(self.size)
        b.grid = self.grid.copy()
        b.last_move = self.last_move
        b._history = self._history.copy()
        return b

    # ── 落子 / 悔棋 ──────────────────────────────────────────────────────────

    def place(self, row: int, col: int, player: int) -> bool:
        """在 (row, col) 落子，成功返回 True。"""
        if not self.is_valid(row, col) or self.grid[row][col] != EMPTY:
            return False
        self.grid[row][col] = player
        self.last_move = (row, col)
        self._history.append((row, col, player))
        return True

    def undo(self) -> Optional[Tuple[int, int, int]]:
        """撤销最近一步，返回 (row, col, player) 或 None。"""
        if not self._history:
            return None
        row, col, player = self._history.pop()
        self.grid[row][col] = EMPTY
        self.last_move = self._history[-1][:2] if self._history else None
        return row, col, player

    # ── 查询 ──────────────────────────────────────────────────────────────────

    def is_valid(self, row: int, col: int) -> bool:
        return 0 <= row < self.size and 0 <= col < self.size

    def is_empty(self, row: int, col: int) -> bool:
        return self.grid[row][col] == EMPTY

    def is_full(self) -> bool:
        return self.move_count >= self.size * self.size

    def check_win(self, row: int, col: int) -> bool:
        """检查 (row, col) 处的棋子是否形成五连。"""
        player = self.grid[row][col]
        if player == EMPTY:
            return False
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            count = 1
            for sign in (1, -1):
                r, c = row + sign * dr, col + sign * dc
                while self.is_valid(r, c) and self.grid[r][c] == player:
                    count += 1
                    r += sign * dr
                    c += sign * dc
            if count >= 5:
                return True
        return False

    def get_candidates(self, radius: int = 2) -> List[Tuple[int, int]]:
        """返回已有棋子周边 radius 格内的所有空格（候选落点）。"""
        if self.move_count == 0:
            mid = self.size // 2
            return [(mid, mid)]
        candidates: set = set()
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] != EMPTY:
                    for dr in range(-radius, radius + 1):
                        for dc in range(-radius, radius + 1):
                            nr, nc = r + dr, c + dc
                            if self.is_valid(nr, nc) and self.is_empty(nr, nc):
                                candidates.add((nr, nc))
        return sorted(candidates)

    def to_tuple(self) -> tuple:
        """棋盘状态的哈希标识，用于置换表。"""
        return tuple(self.grid.flatten().tolist())

    # ── 调试输出 ──────────────────────────────────────────────────────────────

    def __str__(self) -> str:
        sym = {EMPTY: '.', BLACK: 'X', WHITE: 'O'}
        header = '   ' + ' '.join(f'{c:2d}' for c in range(self.size))
        rows = [f'{r:2d} ' + ' '.join(f' {sym[self.grid[r][c]]}' for c in range(self.size))
                for r in range(self.size)]
        return header + '\n' + '\n'.join(rows)
