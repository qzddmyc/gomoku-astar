"""游戏逻辑控制：回合管理、胜负判断、对局记录。"""
from __future__ import annotations

import csv
import json
import os
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from board import Board, BLACK, WHITE, EMPTY

RESULT_WIN_BLACK = "BLACK_WIN"
RESULT_WIN_WHITE = "WHITE_WIN"
RESULT_DRAW      = "DRAW"
RESULT_ONGOING   = "ONGOING"


@dataclass
class MoveRecord:
    step: int
    player: int
    row: int
    col: int
    elapsed: float   # 本步思考时间（秒）
    nodes_expanded: int = 0   # AI 展开节点数


@dataclass
class GameSession:
    """一局完整对局数据。"""
    time_limit: float
    records: List[MoveRecord] = field(default_factory=list)
    result: str = RESULT_ONGOING
    start_time: float = field(default_factory=time.time)

    def add_move(self, player: int, row: int, col: int,
                 elapsed: float, nodes_expanded: int = 0) -> None:
        step = len(self.records) + 1
        self.records.append(MoveRecord(step, player, row, col, elapsed, nodes_expanded))

    def to_dict(self) -> dict:
        return {
            "time_limit": self.time_limit,
            "result": self.result,
            "total_moves": len(self.records),
            "moves": [
                {"step": r.step, "player": r.player,
                 "row": r.row, "col": r.col,
                 "elapsed_s": round(r.elapsed, 4),
                 "nodes_expanded": r.nodes_expanded}
                for r in self.records
            ],
        }


class GameController:
    """
    游戏主控制器。
    管理轮次交替、胜负检测、悔棋以及对局记录的保存。
    """

    RECORDS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "records")

    def __init__(self, time_limit: float = 2.0) -> None:
        self.board = Board()
        self.current_player: int = BLACK   # 黑棋先手
        self.winner: Optional[int] = None
        self.game_over: bool = False
        self.session = GameSession(time_limit=time_limit)
        self._move_start: float = time.time()

    # ── 落子 ──────────────────────────────────────────────────────────────────

    def make_move(self, row: int, col: int,
                  nodes_expanded: int = 0) -> bool:
        """
        执行一步落子。返回 True 表示成功。
        调用方负责先计算 elapsed 并在调用后检查 game_over。
        """
        if self.game_over:
            return False
        elapsed = time.time() - self._move_start
        ok = self.board.place(row, col, self.current_player)
        if not ok:
            return False
        self.session.add_move(self.current_player, row, col, elapsed, nodes_expanded)
        self._check_end(row, col)
        if not self.game_over:
            self.current_player = 3 - self.current_player
            self._move_start = time.time()
        return True

    def undo_move(self, steps: int = 2) -> bool:
        """悔棋 steps 步（通常悔 2 步，使轮次不变）。"""
        if self.game_over:
            return False
        for _ in range(steps):
            result = self.board.undo()
            if result is None:
                break
            if self.session.records:
                self.session.records.pop()
        self.current_player = BLACK if self.board.move_count % 2 == 0 else WHITE
        self._move_start = time.time()
        return True

    def reset(self) -> None:
        self.__init__(self.session.time_limit)

    # ── 内部检测 ──────────────────────────────────────────────────────────────

    def _check_end(self, row: int, col: int) -> None:
        if self.board.check_win(row, col):
            self.winner = self.current_player
            self.game_over = True
            self.session.result = (RESULT_WIN_BLACK
                                   if self.winner == BLACK else RESULT_WIN_WHITE)
        elif self.board.is_full():
            self.game_over = True
            self.session.result = RESULT_DRAW

    # ── 对局记录存储 ──────────────────────────────────────────────────────────

    def save_session(self) -> str:
        """将本局数据存为 JSON，返回文件路径。"""
        os.makedirs(self.RECORDS_DIR, exist_ok=True)
        ts = int(time.time())
        path = os.path.join(self.RECORDS_DIR, f"session_{ts}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.session.to_dict(), f, ensure_ascii=False, indent=2)
        return path

    def save_session_csv(self) -> str:
        """同时存储 CSV 版本，便于 Excel 分析。"""
        os.makedirs(self.RECORDS_DIR, exist_ok=True)
        ts = int(time.time())
        path = os.path.join(self.RECORDS_DIR, f"session_{ts}.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["step", "player", "row", "col",
                               "elapsed_s", "nodes_expanded"])
            writer.writeheader()
            for r in self.session.records:
                writer.writerow({
                    "step": r.step, "player": r.player,
                    "row": r.row, "col": r.col,
                    "elapsed_s": round(r.elapsed, 4),
                    "nodes_expanded": r.nodes_expanded,
                })
        return path
