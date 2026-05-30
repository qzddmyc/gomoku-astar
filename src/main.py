"""主程序入口：Pygame 五子棋人机对弈 GUI。"""
from __future__ import annotations

import os
import sys
from typing import List, Optional, Set, Tuple

import pygame

sys.path.insert(0, os.path.dirname(__file__))

from board import Board, BLACK, WHITE, EMPTY, BOARD_SIZE
from game import GameController
from ai_player import AIPlayer, TIME_PRESETS
from font_config import get_pygame_font
from visualizer import save_tree

# ── 颜色 ──────────────────────────────────────────────────────────────────────
C_BG          = (210, 170,  90)
C_LINE        = ( 40,  20,   5)
C_STAR        = ( 40,  20,   5)
C_BLACK_PIECE = ( 15,  15,  15)
C_WHITE_PIECE = (248, 248, 248)
C_PIECE_SHADE = (100, 100, 100)
C_LAST_MARK   = (220,  60,  60)   # 当前落子红点
C_WIN_RING    = (255, 215,   0)   # 胜利五子金色外环
C_PANEL       = ( 38,  42,  60)
C_PANEL_LIGHT = ( 55,  62,  85)
C_BTN_NORMAL  = ( 72,  96, 140)
C_BTN_HOVER   = (100, 134, 190)
C_BTN_ACTIVE  = (190, 148,  42)
C_BTN_DANGER  = (160,  55,  55)
C_BTN_DANGER_H= (200,  80,  80)
C_TEXT        = (240, 240, 240)
C_TEXT_DIM    = (160, 170, 190)
C_ACCENT      = (255, 215, 100)

# ── 尺寸 ──────────────────────────────────────────────────────────────────────
CELL        = 46
MARGIN      = 36
BOARD_PX    = MARGIN * 2 + CELL * (BOARD_SIZE - 1)
PANEL_W     = 280
WIN_W       = BOARD_PX + PANEL_W
WIN_H       = BOARD_PX
FPS         = 30
PIECE_R     = int(CELL * 0.43)


class Button:
    def __init__(self, rect: pygame.Rect, label: str,
                 active: bool = False, danger: bool = False,
                 text_y_offset: int = 0) -> None:
        self.rect = rect
        self.label = label
        self.active = active
        self.danger = danger
        self.text_y_offset = text_y_offset
        self.disabled = False   # 禁用状态

    def draw(self, surface: pygame.Surface, font: pygame.font.Font,
             hovered: bool = False) -> None:
        if self.disabled:
            color = (55, 55, 70)
            text_color = (100, 105, 120)
        elif self.active:
            color = C_BTN_ACTIVE
            text_color = C_TEXT
        elif self.danger:
            color = C_BTN_DANGER_H if hovered else C_BTN_DANGER
            text_color = C_TEXT
        else:
            color = C_BTN_HOVER if hovered else C_BTN_NORMAL
            text_color = C_TEXT
        pygame.draw.rect(surface, color, self.rect, border_radius=7)
        txt = font.render(self.label, True, text_color)
        txt_rect = txt.get_rect(center=self.rect.center)
        bbox = txt.get_bounding_rect()
        txt_rect.x += (txt.get_width() - bbox.width) // 2 - bbox.x
        txt_rect.y += (txt.get_height() - bbox.height) // 2 - bbox.y
        txt_rect.y += self.text_y_offset
        surface.blit(txt, txt_rect)

    def is_hit(self, pos: Tuple[int, int]) -> bool:
        return (not self.disabled) and self.rect.collidepoint(pos)


class GomokuApp:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("五子棋 —— A* 博弈系统")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()

        self.font_sm = self._load_font(15)
        self.font_md = self._load_font(19)
        self.font_lg = self._load_font(26)

        self._init_game(time_limit=2.0)
        self._build_buttons()

        self._status_msg = "黑方先手（你）"
        self._ai_thinking = False
        self._win_cells: Set[Tuple[int, int]] = set()
        self._update_button_states()

    # ── 初始化 ────────────────────────────────────────────────────────────────

    def _init_game(self, time_limit: float) -> None:
        self.ctrl = GameController(time_limit=time_limit)
        self.ai = AIPlayer(player=WHITE, time_limit=time_limit)
        self._win_cells = set()

    def _build_buttons(self) -> None:
        px = BOARD_PX + 14
        bw = PANEL_W - 28
        bh = 34
        half = (bw - 6) // 2

        self._panel_btn_x = px
        self._panel_btn_w = bw
        self._panel_btn_h = bh
        self._panel_btn_half = half
        self._action_row_gap = 44
        self._time_btn_gap = 8
        self._time_section_offset = 251
        self._section_label_gap = 8
        self._save_btn_text_offset_y = 2

        y0 = 240

        self.btn_undo  = Button(pygame.Rect(px,        y0,      half, bh), "悔棋")
        self.btn_reset = Button(pygame.Rect(px+half+6, y0,      half, bh), "重置")
        self.btn_json  = Button(pygame.Rect(px,        y0+self._action_row_gap,           bw,   bh), "保存对局 (JSON)", text_y_offset=self._save_btn_text_offset_y)
        self.btn_csv   = Button(pygame.Rect(px,        y0+self._action_row_gap * 2,       bw,   bh), "保存对局 (CSV)", text_y_offset=self._save_btn_text_offset_y)
        self.btn_tree  = Button(pygame.Rect(px,        y0+self._action_row_gap * 3,       bw,   bh), "保存搜索树图")
        self.btn_quit  = Button(pygame.Rect(px,        y0+self._action_row_gap * 4,       bw,   bh), "退出", danger=True)

        # 思考时间档位
        self.time_buttons: List[Button] = []
        ty = y0 + 251
        for i, t in enumerate(TIME_PRESETS):
            row, col = i // 2, i % 2
            bx = px + col * (half + 6)
            by = ty + row * (bh + 8)
            b = Button(pygame.Rect(bx, by, half, bh), f"{t}s")
            b.active = (t == self.ai.time_limit)
            self.time_buttons.append(b)

    def _layout_buttons(self, y0: int) -> None:
        px = self._panel_btn_x
        bw = self._panel_btn_w
        bh = self._panel_btn_h
        half = self._panel_btn_half

        self.btn_undo.rect = pygame.Rect(px,        y0,      half, bh)
        self.btn_reset.rect = pygame.Rect(px+half+6, y0,      half, bh)
        self.btn_json.rect  = pygame.Rect(px,        y0+self._action_row_gap,           bw,   bh)
        self.btn_csv.rect   = pygame.Rect(px,        y0+self._action_row_gap * 2,       bw,   bh)
        self.btn_tree.rect  = pygame.Rect(px,        y0+self._action_row_gap * 3,       bw,   bh)
        self.btn_quit.rect  = pygame.Rect(px,        y0+self._action_row_gap * 4,       bw,   bh)

        ty = y0 + self._time_section_offset
        for i, tb in enumerate(self.time_buttons):
            row, col = i // 2, i % 2
            bx = px + col * (half + 6)
            by = ty + row * (bh + self._time_btn_gap)
            tb.rect = pygame.Rect(bx, by, half, bh)

    def _update_button_states(self) -> None:
        self.btn_undo.disabled = (self.ctrl.board.move_count == 0) or self.ctrl.game_over

    @staticmethod
    def _load_font(size: int) -> pygame.font.Font:
        return get_pygame_font(size)

    # ── 主循环 ────────────────────────────────────────────────────────────────

    def run(self) -> None:
        while True:
            self._handle_events()
            self._draw()
            self.clock.tick(FPS)

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._on_click(event.pos)

            if event.type == pygame.USEREVENT + 1:
                move = event.move
                self.ctrl.make_move(*move, nodes_expanded=self.ai.last_nodes)
                if self.ctrl.game_over:
                    self._on_game_over()
                else:
                    self._status_msg = "黑方落子（你）"
                self._ai_thinking = False

    def _on_click(self, pos: Tuple[int, int]) -> None:
        # 棋盘区
        if pos[0] < BOARD_PX and not self._ai_thinking and not self.ctrl.game_over:
            cell = self._pixel_to_cell(pos)
            if cell:
                r, c = cell
                if self.ctrl.board.is_empty(r, c) and self.ctrl.current_player == BLACK:
                    self.ctrl.make_move(r, c)
                    if self.ctrl.game_over:
                        self._on_game_over()
                    else:
                        self._trigger_ai()

        mp = pos
        if self.btn_quit.is_hit(mp):
            pygame.quit(); sys.exit()
        elif self.btn_undo.is_hit(mp) and not self._ai_thinking and not self.ctrl.game_over:
            self.ctrl.undo_move(2)
            self._win_cells = set()
            self._status_msg = "悔棋完成，黑方落子"
        elif self.btn_reset.is_hit(mp):
            tl = self.ai.time_limit
            self._init_game(tl)
            self._build_buttons()
            self._status_msg = "新局开始，黑方先手"
            self._ai_thinking = False
        elif self.btn_json.is_hit(mp):
            p = self.ctrl.save_session()
            self._status_msg = f"JSON: {os.path.basename(p)}"
        elif self.btn_csv.is_hit(mp):
            p = self.ctrl.save_session_csv()
            self._status_msg = f"CSV: {os.path.basename(p)}"
        elif self.btn_tree.is_hit(mp):
            if self.ai.search_tree and self.ai.search_tree.children:
                path = save_tree(self.ai.search_tree)
                self._status_msg = f"树图: {os.path.basename(path)}"
            else:
                self._status_msg = "暂无搜索树（先让AI落子）"
        else:
            for i, tb in enumerate(self.time_buttons):
                if tb.is_hit(mp):
                    t = TIME_PRESETS[i]
                    self.ai.set_time_limit(t)
                    self.ctrl.session.time_limit = t
                    for b in self.time_buttons: b.active = False
                    tb.active = True
                    self._status_msg = f"AI 思考时间 → {t}s"

    def _on_game_over(self) -> None:
        winner = self.ctrl.winner
        if winner:
            self._win_cells = self._find_win_cells(winner)
            self._status_msg = ("黑棋（你）获胜！" if winner == BLACK
                                else "白棋（AI）获胜！")
        else:
            self._status_msg = "平局！"
        self.btn_undo.disabled = True   # 对局结束后禁用悔棋

    def _trigger_ai(self) -> None:
        self._ai_thinking = True
        self._status_msg = "AI 正在思考…"
        board_copy = self.ctrl.board.copy()

        def _done(move):
            pygame.event.post(pygame.event.Event(pygame.USEREVENT + 1, move=move))

        self.ai.think_async(board_copy, _done)

    # ── 胜利五子检测 ──────────────────────────────────────────────────────────

    def _find_win_cells(self, player: int) -> Set[Tuple[int, int]]:
        board = self.ctrl.board
        for r in range(board.size):
            for c in range(board.size):
                if board.grid[r][c] != player:
                    continue
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    cells = []
                    for i in range(5):
                        nr, nc = r + dr * i, c + dc * i
                        if not board.is_valid(nr, nc) or board.grid[nr][nc] != player:
                            break
                        cells.append((nr, nc))
                    if len(cells) == 5:
                        return set(cells)
        return set()

    # ── 绘制 ──────────────────────────────────────────────────────────────────

    def _draw(self) -> None:
        self.screen.fill(C_BG)
        self._draw_board()
        self._draw_pieces()
        self._draw_panel()
        pygame.display.flip()

    def _draw_board(self) -> None:
        for i in range(BOARD_SIZE):
            x = MARGIN + i * CELL
            y = MARGIN + i * CELL
            pygame.draw.line(self.screen, C_LINE,
                             (x, MARGIN), (x, MARGIN + CELL*(BOARD_SIZE-1)), 1)
            pygame.draw.line(self.screen, C_LINE,
                             (MARGIN, y), (MARGIN + CELL*(BOARD_SIZE-1), y), 1)
        for sr, sc in [(3,3),(3,11),(7,7),(11,3),(11,11)]:
            pygame.draw.circle(self.screen, C_STAR,
                               (MARGIN + sc*CELL, MARGIN + sr*CELL), 5)

    def _draw_pieces(self) -> None:
        board = self.ctrl.board
        last = board.last_move
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                v = board.grid[r][c]
                if v == EMPTY:
                    continue
                cx = MARGIN + c * CELL
                cy = MARGIN + r * CELL

                # 胜利棋子：金色外环
                if (r, c) in self._win_cells:
                    pygame.draw.circle(self.screen, C_WIN_RING, (cx, cy), PIECE_R + 4)

                # 棋子本体（轻微渐变用两圆模拟）
                color = C_BLACK_PIECE if v == BLACK else C_WHITE_PIECE
                pygame.draw.circle(self.screen, color, (cx, cy), PIECE_R)

                # 高光
                if v == BLACK:
                    pygame.draw.circle(self.screen, (80, 80, 80),
                                       (cx - PIECE_R//4, cy - PIECE_R//4),
                                       PIECE_R // 3)
                else:
                    pygame.draw.circle(self.screen, (255, 255, 255),
                                       (cx - PIECE_R//4, cy - PIECE_R//4),
                                       PIECE_R // 3)

                # 当前落子：红色小圆点
                if last and (r, c) == last:
                    pygame.draw.circle(self.screen, C_LAST_MARK, (cx, cy), PIECE_R // 3)

    def _draw_panel(self) -> None:
        pygame.draw.rect(self.screen, C_PANEL,
                         pygame.Rect(BOARD_PX, 0, PANEL_W, WIN_H))
        self._update_button_states()

        x = BOARD_PX + 14
        y = 14

        def txt(msg, font=None, color=C_TEXT):
            nonlocal y
            f = font or self.font_sm
            s = f.render(msg, True, color)
            self.screen.blit(s, (x, y))
            y += s.get_height() + 5

        def sep():
            nonlocal y
            y += 3
            pygame.draw.line(self.screen, (80, 90, 120),
                             (x, y), (x + PANEL_W - 28, y), 1)
            y += 6

        txt("五子棋 A* 博弈", self.font_lg, C_ACCENT)
        sep()

        player_str = ("黑方（你）" if self.ctrl.current_player == BLACK
                      else "白方（AI）")
        if self.ctrl.game_over:
            player_str = "对局结束"
        txt(f"当前回合:  {player_str}", self.font_md)
        txt(f"总步数:    {self.ctrl.board.move_count}")
        txt(f"AI 耗时:   {self.ai.last_elapsed:.3f} s")
        txt(f"展开节点:  {self.ai.last_nodes}")
        sep()

        # 状态消息（多行截断）
        msg = self._status_msg
        s = self.font_sm.render(msg, True, C_ACCENT)
        self.screen.blit(s, (x, y))
        y += s.get_height() + 8
        sep()

        op_lbl = self.font_sm.render("── 操作 ──", True, C_TEXT_DIM)
        self.screen.blit(op_lbl, (x, y))
        action_y0 = y + op_lbl.get_height() + self._section_label_gap
        self._layout_buttons(action_y0)
        mp = pygame.mouse.get_pos()
        for b in [self.btn_undo, self.btn_reset, self.btn_json,
                  self.btn_csv, self.btn_tree, self.btn_quit]:
            b.draw(self.screen, self.font_sm, b.is_hit(mp))

        time_lbl = self.font_sm.render("── AI 思考时间 ──", True, C_TEXT_DIM)
        y = action_y0 + self._time_section_offset - time_lbl.get_height() - self._section_label_gap
        self.screen.blit(time_lbl, (x, y))
        for tb in self.time_buttons:
            tb.draw(self.screen, self.font_sm, tb.is_hit(mp))

    # ── 坐标转换 ──────────────────────────────────────────────────────────────

    @staticmethod
    def _pixel_to_cell(pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        x, y = pos
        col = round((x - MARGIN) / CELL)
        row = round((y - MARGIN) / CELL)
        if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
            return row, col
        return None


if __name__ == "__main__":
    GomokuApp().run()
