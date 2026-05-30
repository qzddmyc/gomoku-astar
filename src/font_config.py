"""项目级字体配置：统一 Pygame 与 Matplotlib 的中文字体回退策略。"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Optional, Sequence


# Windows 上是否优先使用系统字体。
# True  -> 系统字体优先，项目字体作为保底。
# False -> 项目字体优先，系统字体作为保底。
USE_SYSTEM_FONTS_FIRST: bool = True

# 统一候选字体（按优先级从高到低）
PYGAME_CJK_FONT_NAMES: Sequence[str] = (
    "microsoftyahei",
    "microsoft yahei",
    "msyh",
    "simhei",
    "simsun",
    "nsimsun",
    "dengxian",
    "fangsong",
    "kaiti",
    "heiti",
    "pingfangsc",
    "pingfang sc",
    "hiraginosansgb",
    "notosanscjksc",
    "noto sans cjk sc",
    "wenquanyimicrohei",
    "wenquanyi micro hei",
    "sourcehansanssc",
    "source han sans sc",
)

MATPLOTLIB_CJK_FONT_FAMILIES: Sequence[str] = (
    "Microsoft YaHei",
    "SimHei",
    "SimSun",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "PingFang SC",
    "Heiti SC",
    "Source Han Sans SC",
)


def _project_font_candidates() -> Iterable[Path]:
    root = Path(__file__).resolve().parent.parent
    rel_paths = (
        "fonts/LXGWWenKaiMono-Regular.ttf",
        "assets/fonts/NotoSansSC-Regular.otf",
        "assets/fonts/NotoSansSC-Regular.ttf",
        "fonts/NotoSansSC-Regular.otf",
        "fonts/NotoSansSC-Regular.ttf",
        "resources/fonts/NotoSansSC-Regular.otf",
        "resources/fonts/NotoSansSC-Regular.ttf",
    )
    for rel in rel_paths:
        yield root / rel


def _system_font_candidates() -> Iterable[Path]:
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    windows_fonts = (
        windir / "Fonts" / "msyh.ttc",
        windir / "Fonts" / "msyhl.ttc",
        windir / "Fonts" / "simhei.ttf",
        windir / "Fonts" / "simsun.ttc",
        windir / "Fonts" / "Deng.ttf",
    )
    mac_fonts = (
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
        Path("/System/Library/Fonts/STHeiti Light.ttc"),
    )
    linux_fonts = (
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttf"),
        Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
    )
    yield from windows_fonts
    yield from mac_fonts
    yield from linux_fonts


def _first_existing_path(paths: Iterable[Path]) -> Optional[str]:
    for path in paths:
        if path.exists():
            return str(path)
    return None


def _safe_match_font(name: str) -> Optional[str]:
    import pygame

    try:
        return pygame.font.match_font(name)
    except Exception:
        return None


def _pygame_font_candidates() -> Iterable[Path]:
    matched: list[Path] = []
    seen: set[str] = set()
    for name in PYGAME_CJK_FONT_NAMES:
        found = _safe_match_font(name)
        if found and found not in seen:
            matched.append(Path(found))
            seen.add(found)

    if os.name == "nt":
        if USE_SYSTEM_FONTS_FIRST:
            yield from matched
            yield from _system_font_candidates()
            yield from _project_font_candidates()
        else:
            yield from _project_font_candidates()
            yield from matched
            yield from _system_font_candidates()
    else:
        yield from matched
        yield from _project_font_candidates()
        yield from _system_font_candidates()


def _matplotlib_font_candidates() -> Iterable[Path]:
    import matplotlib.font_manager as fm

    matched: list[Path] = []
    seen: set[str] = set()
    for family in MATPLOTLIB_CJK_FONT_FAMILIES:
        try:
            found = fm.findfont(fm.FontProperties(family=family), fallback_to_default=False)
        except Exception:
            continue
        if found and Path(found).exists() and found not in seen:
            matched.append(Path(found))
            seen.add(found)

    if os.name == "nt":
        if USE_SYSTEM_FONTS_FIRST:
            yield from matched
            yield from _system_font_candidates()
            yield from _project_font_candidates()
        else:
            yield from _project_font_candidates()
            yield from matched
            yield from _system_font_candidates()
    else:
        yield from matched
        yield from _project_font_candidates()
        yield from _system_font_candidates()


def get_pygame_font_path() -> Optional[str]:
    return _first_existing_path(_pygame_font_candidates())


def get_pygame_font(size: int):
    import pygame

    font_path = get_pygame_font_path()
    if font_path:
        try:
            return pygame.font.Font(font_path, size)
        except Exception:
            pass
    return pygame.font.Font(None, size)


def configure_matplotlib_fonts() -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = [*MATPLOTLIB_CJK_FONT_FAMILIES, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def get_matplotlib_font_path() -> Optional[str]:
    return _first_existing_path(_matplotlib_font_candidates())
