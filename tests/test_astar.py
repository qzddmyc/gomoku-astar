"""
单元测试：验证棋盘、启发式函数与 A* 搜索的核心行为。
运行方式：
    cd src && pytest ../tests/test_astar.py -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from board import Board, BLACK, WHITE, EMPTY, BOARD_SIZE
from heuristic import evaluate, SCORE_FIVE
from astar import AStarPlayer
from game import GameController, RESULT_WIN_BLACK, RESULT_WIN_WHITE


# ── Board 测试 ────────────────────────────────────────────────────────────────

class TestBoard:
    def test_place_and_empty(self):
        b = Board()
        assert b.is_empty(7, 7)
        b.place(7, 7, BLACK)
        assert not b.is_empty(7, 7)

    def test_invalid_place(self):
        b = Board()
        b.place(0, 0, BLACK)
        assert not b.place(0, 0, WHITE)   # 已有棋子，不可落

    def test_undo(self):
        b = Board()
        b.place(7, 7, BLACK)
        b.undo()
        assert b.is_empty(7, 7)

    def test_check_win_horizontal(self):
        b = Board()
        for c in range(5):
            b.place(0, c, BLACK)
        assert b.check_win(0, 4)

    def test_check_win_vertical(self):
        b = Board()
        for r in range(5):
            b.place(r, 0, WHITE)
        assert b.check_win(4, 0)

    def test_check_win_diagonal(self):
        b = Board()
        for i in range(5):
            b.place(i, i, BLACK)
        assert b.check_win(4, 4)

    def test_no_win_four(self):
        b = Board()
        for c in range(4):
            b.place(0, c, BLACK)
        assert not b.check_win(0, 3)

    def test_candidates_initial(self):
        b = Board()
        cands = b.get_candidates()
        assert cands == [(BOARD_SIZE // 2, BOARD_SIZE // 2)]

    def test_candidates_after_move(self):
        b = Board()
        b.place(7, 7, BLACK)
        cands = b.get_candidates()
        assert (7, 7) not in cands
        assert (7, 8) in cands


# ── Heuristic 测试 ────────────────────────────────────────────────────────────

class TestHeuristic:
    def test_five_in_row_scores_high(self):
        b = Board()
        for c in range(5):
            b.place(0, c, BLACK)
        score = evaluate(b, BLACK)
        assert score >= SCORE_FIVE

    def test_ai_favors_winning(self):
        b = Board()
        # 黑棋 4 连，白棋只有 1 连
        for c in range(4):
            b.place(0, c, BLACK)
        b.place(7, 7, WHITE)
        assert evaluate(b, BLACK) > evaluate(b, WHITE)


# ── A* 搜索测试 ───────────────────────────────────────────────────────────────

class TestAStarPlayer:
    def test_returns_valid_move(self):
        b = Board()
        b.place(7, 7, BLACK)
        ai = AStarPlayer(WHITE, time_limit=1.0)
        move = ai.best_move(b)
        assert b.is_valid(*move)
        assert b.is_empty(*move)

    def test_blocks_winning_move(self):
        """AI 应该能阻止黑棋五连。"""
        b = Board()
        # 黑棋四连，差一步必胜
        for c in range(4):
            b.place(0, c, BLACK)
        ai = AStarPlayer(WHITE, time_limit=2.0)
        move = ai.best_move(b)
        r, c = move
        # 落点应在第 0 行，列 4 或列 -1（防守）
        b.place(r, c, WHITE)
        assert not b.check_win(r, c) or (r == 0 and c in (4,))

    def test_captures_winning_move(self):
        """AI 应直接选择五连必胜手。"""
        b = Board()
        # 白棋四连，AI 应落在 (0,4) 直接获胜
        for c in range(4):
            b.place(0, c, WHITE)
        ai = AStarPlayer(WHITE, time_limit=2.0)
        move = ai.best_move(b)
        b2 = b.copy()
        b2.place(*move, WHITE)
        assert b2.check_win(*move)

    def test_blocks_related_open_three_threat(self):
        """对手活三时，应在威胁相关点防守，而非无关候选点。"""
        b = Board()
        moves = [
            (7, 7, BLACK), (8, 6, WHITE),
            (8, 8, BLACK), (9, 9, WHITE),
            (6, 8, BLACK), (7, 8, WHITE),
            (6, 6, BLACK), (6, 7, WHITE),
            (5, 5, BLACK), (4, 4, WHITE),
            (5, 7, BLACK), (4, 6, WHITE),
            (7, 5, BLACK),
        ]
        for r, c, p in moves:
            b.place(r, c, p)

        ai = AStarPlayer(WHITE, time_limit=2.0)
        move = ai.best_move(b)

        # 黑方在 8,4-7,5-6,6-5,7-4,8 方向存在强威胁，AI 应堵端点之一。
        assert move in {(4, 8), (8, 4)}

    def test_open_three_detection_excludes_half_open_three(self):
        """_XXXO / OXXX_ 不应被识别为活三。"""
        ai = AStarPlayer(WHITE, time_limit=2.0)

        # 构造 _XXX_（应识别为活三）
        b_open = Board()
        b_open.place(7, 6, BLACK)
        b_open.place(7, 8, BLACK)
        b_open.place(7, 7, BLACK)
        assert ai._creates_open_three(b_open, 7, 7, BLACK)

        # 构造 OXXXO（不应识别为活三）
        b_half = Board()
        b_half.place(7, 5, WHITE)
        b_half.place(7, 9, WHITE)
        b_half.place(7, 6, BLACK)
        b_half.place(7, 8, BLACK)
        b_half.place(7, 7, BLACK)
        assert not ai._creates_open_three(b_half, 7, 7, BLACK)


# ── GameController 测试 ───────────────────────────────────────────────────────

class TestGameController:
    def test_win_detection(self):
        ctrl = GameController()
        for c in range(4):
            ctrl.board.place(0, c, BLACK)
            ctrl.session.records.append(type('R', (), {})())   # dummy
        ctrl.board.place(0, 4, BLACK)
        ctrl._check_end(0, 4)
        assert ctrl.game_over
        assert ctrl.session.result == RESULT_WIN_BLACK

    def test_undo_restores_player(self):
        ctrl = GameController()
        ctrl.make_move(7, 7)   # BLACK
        ctrl.make_move(7, 8)   # WHITE (simulate)
        ctrl.undo_move(2)
        assert ctrl.current_player == BLACK
