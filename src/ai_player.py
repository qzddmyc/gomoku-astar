"""
AI 玩家封装模块。
将 AStarPlayer 包装为统一接口，并统计每步思考耗时与节点展开数，
便于 main.py / game.py 调用。
"""
from __future__ import annotations

import threading
import time
from typing import Optional, Tuple

from board import Board
from astar import AStarPlayer, SearchNode

# 可选的时间档位（秒），供 GUI 菜单选择
TIME_PRESETS = [0.5, 1.0, 2.0, 5.0]


class AIPlayer:
    """
    封装 AStarPlayer，提供同步和异步两种调用方式。

    同步调用：ai.think(board) → (row, col)
    异步调用：ai.think_async(board, callback)  在后台线程计算完成后调用 callback(move)
    """

    def __init__(self, player: int, time_limit: float = 2.0) -> None:
        self.player = player
        self.time_limit = time_limit
        self._engine = AStarPlayer(player, time_limit)

        # 统计信息（最近一次思考）
        self.last_elapsed: float = 0.0
        self.last_nodes: int = 0
        self.last_move: Optional[Tuple[int, int]] = None
        self.search_tree: Optional[SearchNode] = None

        self._thinking = False

    @property
    def is_thinking(self) -> bool:
        return self._thinking

    def think(self, board: Board) -> Tuple[int, int]:
        """同步计算最优落子，阻塞直到计算完成。"""
        self._thinking = True
        t0 = time.time()
        move = self._engine.best_move(board)
        self.last_elapsed = time.time() - t0
        self.search_tree = self._engine.search_tree
        # 粗略估算展开节点数（搜索树节点总数）
        self.last_nodes = _count_nodes(self.search_tree)
        self.last_move = move
        self._thinking = False
        return move

    def think_async(self, board: Board, callback) -> None:
        """
        异步计算（在后台线程运行），完成后在主线程外调用 callback(move)。
        GUI 中可据此刷新棋盘。
        """
        def _run():
            move = self.think(board)
            callback(move)

        self._thinking = True
        t = threading.Thread(target=_run, daemon=True)
        t.start()

    def set_time_limit(self, seconds: float) -> None:
        self.time_limit = seconds
        self._engine.time_limit = seconds


def _count_nodes(node: Optional[SearchNode]) -> int:
    if node is None:
        return 0
    total = 1
    for child in node.children:
        total += _count_nodes(child)
    return total
