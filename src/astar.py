"""
五子棋 AI 搜索核心（创新点 3：有限时间约束实时搜索）

算法说明（对应课程基础要求 A）
--------------------------------
五子棋属于双人零和博弈，标准做法是：
  Negamax（负极大值）搜索 + Alpha-Beta 剪枝 + 迭代加深

A* 框架在其中的体现：
  • g(n) = 当前搜索深度（落子步数）
  • h(n) = 启发式棋局评估分（棋型打分），用于"移动排序"，
           让 A* 优先展开 f(n) = g + h 最小的节点（对应最有价值的分支）
  • 迭代加深 (IDA*) = 从深度 1 逐步加深，可在任意时刻返回当前最优解

时间约束（创新 3）：
  每次 expand 前检查剩余时间，超时立即终止并返回当前最优落子。
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from board import Board
from heuristic import evaluate, SCORE_FIVE

DEFAULT_TIME_LIMIT = 2.0
MAX_DEPTH = 5
MAX_CANDIDATES = 20

INF = float('inf')


# ── 博弈树节点（供可视化使用） ────────────────────────────────────────────────

@dataclass
class SearchNode:
    move: Optional[Tuple[int, int]]
    depth: int
    score: float
    player: int
    children: List["SearchNode"] = field(default_factory=list)

    @property
    def f(self) -> float:
        return self.depth + max(-self.score, 0)


# ── 主类 ─────────────────────────────────────────────────────────────────────

class AStarPlayer:
    def __init__(self, player: int, time_limit: float = DEFAULT_TIME_LIMIT) -> None:
        self.player = player
        self.time_limit = time_limit
        self.search_tree: Optional[SearchNode] = None
        self._start_time: float = 0.0

    def best_move(self, board: Board) -> Tuple[int, int]:
        self._start_time = time.time()
        root = SearchNode(move=None, depth=0, score=0.0, player=self.player)
        self.search_tree = root

        immediate = self._immediate_threat(board)

        best_move: Optional[Tuple[int, int]] = None
        best_score = -INF
        best_children: list = []  # 保存上一个完整深度的树子节点

        for depth in range(1, MAX_DEPTH + 1):
            if self._timeout():
                break
            root.children.clear()
            move, score = self._negamax_root(board, depth, root)
            if move is not None:
                if score > best_score:
                    best_move = move
                    best_score = score
                # 若本轮跑完（未超时），保存完整子节点列表
                if not self._timeout():
                    best_children = list(root.children)
            if score >= SCORE_FIVE:
                break

        # 如果最后一轮超时导致 children 不完整，恢复上一轮的完整结果
        if best_children and len(root.children) < len(best_children):
            root.children[:] = best_children

        # immediate_threat 优先落子，但树已完整构建
        if immediate is not None:
            return immediate

        if best_move is None:
            cands = board.get_candidates()
            best_move = cands[0] if cands else (board.size // 2, board.size // 2)

        return best_move

    def _negamax_root(self, board, max_depth, root):
        candidates = self._sorted_candidates(board, self.player)[:MAX_CANDIDATES]
        if not candidates:
            return None, -INF

        best_move = None
        best_score = -INF
        alpha = -INF

        for move in candidates:
            if self._timeout():
                break
            r, c = move
            board.place(r, c, self.player)
            child_node = SearchNode(move=move, depth=1, score=0.0, player=self.player)
            root.children.append(child_node)
            score = -self._negamax(board, max_depth - 1, -INF, -alpha,
                                   3 - self.player, child_node)
            child_node.score = score
            board.undo()
            if score > best_score:
                best_score = score
                best_move = move
            if score > alpha:
                alpha = score

        return best_move, best_score

    def _negamax(self, board, depth, alpha, beta, current_player, parent_node):
        if self._timeout() or depth == 0:
            return evaluate(board, current_player)
        if board.last_move:
            lr, lc = board.last_move
            if board.check_win(lr, lc):
                return -SCORE_FIVE

        candidates = self._sorted_candidates(board, current_player)[:MAX_CANDIDATES]
        if not candidates:
            return evaluate(board, current_player)

        best = -INF
        for move in candidates:
            if self._timeout():
                break
            r, c = move
            board.place(r, c, current_player)
            child_node = SearchNode(move=move, depth=parent_node.depth + 1,
                                    score=0.0, player=current_player)
            if parent_node.depth < 3:
                parent_node.children.append(child_node)
            score = -self._negamax(board, depth - 1, -beta, -alpha,
                                   3 - current_player, child_node)
            child_node.score = score
            board.undo()
            if score > best:
                best = score
            if score > alpha:
                alpha = score
            if alpha >= beta:
                break
        return best

    def _immediate_threat(self, board):
        opponent = 3 - self.player
        candidates = board.get_candidates()

        # 1. 一步五连
        for p in (self.player, opponent):
            for move in candidates:
                r, c = move
                board.place(r, c, p)
                win = board.check_win(r, c)
                board.undo()
                if win:
                    return move

        # 2. 活四 / 冲四：优先处理一步可形成四连威胁的点
        for p in (self.player, opponent):
            for move in candidates:
                r, c = move
                board.place(r, c, p)
                is_four_threat = self._creates_four_threat(board, r, c, p)
                board.undo()
                if is_four_threat:
                    return move

        # 3. 活三（仅对对手）：必须是与该落点直接相关的活三，避免整盘分误判
        for move in candidates:
            r, c = move
            board.place(r, c, opponent)
            is_open_three = self._creates_open_three(board, r, c, opponent)
            board.undo()
            if is_open_three:
                return move
        return None

    @staticmethod
    def _line_stats(board: Board, row: int, col: int, player: int,
                    dr: int, dc: int) -> Tuple[int, int]:
        """统计经过 (row,col) 的连续长度与开放端数。"""
        length = 1

        r, c = row + dr, col + dc
        while board.is_valid(r, c) and board.grid[r][c] == player:
            length += 1
            r += dr
            c += dc
        right_open = board.is_valid(r, c) and board.grid[r][c] == 0

        r, c = row - dr, col - dc
        while board.is_valid(r, c) and board.grid[r][c] == player:
            length += 1
            r -= dr
            c -= dc
        left_open = board.is_valid(r, c) and board.grid[r][c] == 0

        open_ends = int(left_open) + int(right_open)
        return length, open_ends

    def _creates_four_threat(self, board: Board, row: int, col: int, player: int) -> bool:
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            length, open_ends = self._line_stats(board, row, col, player, dr, dc)
            if length >= 4 and open_ends >= 1:
                return True
        return False

    def _creates_open_three(self, board: Board, row: int, col: int, player: int) -> bool:
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            length, open_ends = self._line_stats(board, row, col, player, dr, dc)
            if length == 3 and open_ends == 2:
                return True
        return False

    def _sorted_candidates(self, board, player):
        opponent = 3 - player
        moves = board.get_candidates()
        scored = []
        for r, c in moves:
            board.place(r, c, player)
            atk = evaluate(board, player)
            board.undo()
            board.place(r, c, opponent)
            def_val = evaluate(board, opponent) * 1.5   # 防守权重提高到 1.5
            board.undo()
            scored.append((max(atk, def_val), (r, c)))
        scored.sort(key=lambda x: -x[0])
        return [m for _, m in scored]

    def _timeout(self):
        return time.time() - self._start_time >= self.time_limit
