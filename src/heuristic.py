"""
启发式评估函数：基于棋型分析的棋盘估值（A* 中的 h(n)）。

扫描棋盘上所有行、列、对角线，对连续同色棋子段按"棋型"打分：
  五连 > 活四 > 冲四 > 活三 > 眠三 > 活二 > 眠二
"""
from __future__ import annotations
from typing import List
from board import Board, EMPTY

# ── 棋型分值 ──────────────────────────────────────────────────────────────────
SCORE_FIVE        = 10_000_000   # 五连（必胜）
SCORE_OPEN_FOUR   =    100_000   # 活四：_XXXX_
SCORE_RUSH_FOUR   =     10_000   # 冲四：BXXXX_ 或 _XXXXB
SCORE_OPEN_THREE  =      1_000   # 活三：_XXX_
SCORE_SLEEP_THREE =        100   # 眠三：单端开放
SCORE_OPEN_TWO    =         10   # 活二：_XX_
SCORE_SLEEP_TWO   =          1   # 眠二：单端开放


def evaluate(board: Board, player: int) -> float:
    """
    从 player 视角评估当前棋盘局面，返回得分（越高越好）。
    对手威胁乘以 1.1，略微偏向防守。
    """
    opponent = 3 - player
    return _score_board(board, player) - _score_board(board, opponent) * 1.1


def _score_board(board: Board, player: int) -> float:
    total = 0.0
    for line in _all_lines(board):
        total += _score_line(line, player)
    return total


def _all_lines(board: Board) -> List[List[int]]:
    """提取棋盘全部行、列、主/反对角线（长度 ≥ 5）。"""
    n = board.size
    g = board.grid
    lines: List[List[int]] = []

    # 行
    for r in range(n):
        lines.append(g[r].tolist())

    # 列
    for c in range(n):
        lines.append(g[:, c].tolist())

    # 主对角线（左上 → 右下）
    for offset in range(-(n - 5), n - 4):
        diag = []
        for r in range(n):
            c = r - offset
            if 0 <= c < n:
                diag.append(int(g[r][c]))
        if len(diag) >= 5:
            lines.append(diag)

    # 反对角线（右上 → 左下）
    for s in range(4, 2 * n - 4):
        diag = []
        for r in range(n):
            c = s - r
            if 0 <= c < n:
                diag.append(int(g[r][c]))
        if len(diag) >= 5:
            lines.append(diag)

    return lines


def _score_line(line: List[int], player: int) -> float:
    """
    扫描一条线，对每段连续的 player 棋子按棋型打分。
    每段只从其起始位置计一次，避免重复。
    """
    opponent = 3 - player
    score = 0.0
    n = len(line)
    i = 0
    while i < n:
        if line[i] != player:
            i += 1
            continue

        # 统计连续段长度
        j = i
        while j < n and line[j] == player:
            j += 1
        length = j - i

        # 两端开放性
        left_open  = (i > 0 and line[i - 1] == EMPTY)
        right_open = (j < n and line[j] == EMPTY)
        open_ends  = int(left_open) + int(right_open)

        if length >= 5:
            score += SCORE_FIVE
        elif length == 4:
            if open_ends == 2:
                score += SCORE_OPEN_FOUR
            elif open_ends == 1:
                score += SCORE_RUSH_FOUR
        elif length == 3:
            if open_ends == 2:
                score += SCORE_OPEN_THREE
            elif open_ends == 1:
                score += SCORE_SLEEP_THREE
        elif length == 2:
            if open_ends == 2:
                score += SCORE_OPEN_TWO
            elif open_ends == 1:
                score += SCORE_SLEEP_TWO

        i = j   # 跳过已评估的连续段

    return score
