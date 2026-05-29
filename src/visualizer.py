"""
博弈树可视化模块（创新点 5）。

功能：
1. draw_tree()  — 用 Matplotlib 绘制 A* 搜索树前若干层的关键分支，
                  节点颜色表示启发值（f 值），越绿表示 AI 越看好该路。
2. save_tree()  — 将博弈树图像保存到 data/records/ 目录。

依赖：matplotlib（无需 Graphviz）。
"""
from __future__ import annotations

import os
import time
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")   # 无头后端，避免与 Pygame 冲突；需要显示时切换为 "TkAgg"
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.font_manager as fm
import numpy as np

from astar import SearchNode

# 最多展示的层数
DISPLAY_DEPTH = 3
# 每层最多展示的分支数
MAX_BRANCH = 5

RECORDS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "records")

# ── 中文字体检测 ──────────────────────────────────────────────────────────────
def _get_cjk_font() -> str | None:
    """尝试找一个系统内可用的中文字体路径，返回 None 则使用 matplotlib 默认。"""
    candidates = ["Microsoft YaHei", "SimHei", "WenQuanYi Micro Hei",
                  "Noto Sans CJK SC", "PingFang SC", "Heiti SC"]
    for name in candidates:
        found = fm.findfont(fm.FontProperties(family=name), fallback_to_default=False)
        if found and "DejaVu" not in found:
            return found
    return None

_CJK_FONT = _get_cjk_font()

def _font_prop(size: int = 9) -> fm.FontProperties:
    if _CJK_FONT:
        return fm.FontProperties(fname=_CJK_FONT, size=size)
    return fm.FontProperties(size=size)


def draw_tree(
    root: SearchNode,
    title: str = "A* 搜索树",
    max_depth: int = DISPLAY_DEPTH,
    max_branch: int = MAX_BRANCH,
    show: bool = False,
) -> plt.Figure:
    """
    绘制搜索树。

    Parameters
    ----------
    root       : 搜索树根节点（AStarPlayer.search_tree）
    title      : 图标题
    max_depth  : 展示层数
    max_branch : 每节点最多展示子节点数
    show       : True 时调用 plt.show()（需要 GUI 后端）

    Returns
    -------
    fig : matplotlib Figure 对象
    """
    # 收集节点位置
    positions: Dict[int, Tuple[float, float]] = {}
    labels: Dict[int, str] = {}
    f_values: Dict[int, float] = {}
    edges: List[Tuple[int, int]] = []

    node_ids: Dict[int, SearchNode] = {}
    counter = [0]

    def _assign(node: SearchNode, depth: int, x: float, width: float) -> None:
        nid = counter[0]
        counter[0] += 1
        node_ids[nid] = node
        positions[nid] = (x, -depth)
        f_values[nid] = node.f
        if node.move is None:
            labels[nid] = "ROOT"
        elif depth >= max_depth - 1:
            # 叶子及倒数第二层用紧凑格式（只显示坐标）
            labels[nid] = f"{node.move[0]},{node.move[1]}"
        else:
            labels[nid] = f"({node.move[0]},{node.move[1]})\nf={node.f:.0f}"

        if depth >= max_depth:
            return

        # 第 1 层展示 8 个最优候选，第 2 层 4 个，叶子层 2 个
        if depth == 0:
            branch_limit = min(max_branch * 2, 8)
        elif depth == max_depth - 1:
            branch_limit = min(max_branch, 2)
        else:
            branch_limit = max_branch
        children = sorted(node.children, key=lambda n: n.f)[:branch_limit]
        if not children:
            return
        step = width / max(len(children), 1)
        for i, child in enumerate(children):
            cx = x - width / 2 + step * (i + 0.5)
            child_id = counter[0]
            edges.append((nid, child_id))
            _assign(child, depth + 1, cx, step)

    _assign(root, 0, 0.0, 1.0)

    # ── 绘图 ─────────────────────────────────────────────────────────────────
    cmap = plt.cm.RdYlGn_r

    # 按深度分组，重新计算均匀 x 坐标避免重叠
    depth_groups: Dict[int, List[int]] = {}
    for nid, (x, y) in positions.items():
        d = -int(y)
        depth_groups.setdefault(d, []).append(nid)
    # 保持原来相对顺序，均匀分配 x（-1 到 1）
    for d, nids in depth_groups.items():
        n = len(nids)
        # 按原始 x 坐标排序保持拓扑顺序
        nids.sort(key=lambda nid: positions[nid][0])
        for i, nid in enumerate(nids):
            positions[nid] = ((i + 0.5) / n * 2 - 1, -d)

    # 固定图宽 8 英寸，字体随叶子数缩小；确保相邻节点恰好紧凑排列
    max_nodes_per_row = max(len(nids) for nids in depth_groups.values())
    n_leaves = len(depth_groups.get(max_depth, []))
    label_size = max(5, min(9, int(60 / max_nodes_per_row)))
    fig_w = 8   # 固定宽度，与参考图一致
    y_gap = 0.65  # 仅控制层间距，<1 会压缩上下层距离
    fig_h = max_depth * 1.4 + 1.2
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    fp = _font_prop(label_size)
    fp_title = _font_prop(12)
    ax.set_title(title, fontsize=12, fontproperties=fp_title)
    ax.axis("off")
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-max_depth * y_gap - 0.4, 0.4)
    ax.set_aspect("auto")

    # 绘制边
    for src, dst in edges:
        x0, y0 = positions[src]
        x1, y1 = positions[dst]
        ax.plot([x0, x1], [y0 * y_gap, y1 * y_gap],
            color="#aaaaaa", linewidth=0.6, zorder=1)

    # 绘制节点（用 bbox 文字框）
    all_f = list(f_values.values())
    f_min, f_max = min(all_f), max(all_f)
    f_range = max(f_max - f_min, 1e-9)
    norm_f = {nid: (f_values[nid] - f_min) / f_range for nid in f_values}

    for nid, (x, y) in positions.items():
        rgba = cmap(norm_f[nid])
        # 用亮度决定文字颜色
        lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
        txt_c = "white" if lum < 0.5 else "black"
        ax.text(x, y * y_gap, labels[nid],
                ha="center", va="center",
                fontsize=label_size, fontproperties=fp,
                color=txt_c, zorder=3,
                bbox=dict(boxstyle="round,pad=0.3", facecolor=rgba,
                          edgecolor="gray", linewidth=0.5))

    # 颜色条
    sm = plt.cm.ScalarMappable(cmap=cmap,
                                norm=mcolors.Normalize(vmin=f_min, vmax=f_max))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, shrink=0.6)
    cbar.set_label("f(n)  (越小 AI 越看好)", fontproperties=_font_prop(8))
    plt.tight_layout()

    if show:
        matplotlib.use("TkAgg")
        plt.show()

    return fig


def save_tree(root: SearchNode, prefix: str = "tree") -> str:
    """将搜索树图像保存为 PNG，返回文件路径。"""
    os.makedirs(RECORDS_DIR, exist_ok=True)
    ts = int(time.time())
    path = os.path.join(RECORDS_DIR, f"{prefix}_{ts}.png")
    fig = draw_tree(root)
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return path
