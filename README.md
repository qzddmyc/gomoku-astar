# 基于 A* 的五子棋博弈系统

## 项目简介

本项目实现了一个基于 A* 思想的五子棋人机对弈系统，包含 15x15 棋盘交互界面、AI 落子决策、对局记录导出（JSON/CSV）以及搜索树图像导出功能，可用于课程设计中的算法验证与结果分析。

## 快速开始

```bash
pip install -r requirements.txt
cd src
python main.py
```

## 单元测试

```bash
cd src
pytest ../tests/test_astar.py -v
```

## 项目结构

```text
.
├── README.md                        # 项目说明
├── experiment_requirements.md       # 实验基本要求
├── data/
│   └── records/                     # 对局记录与搜索树图导出目录
├── src/
│   ├── ai_player.py                 # AI 玩家封装与思考时间控制
│   ├── astar.py                     # A* 搜索核心
│   ├── board.py                     # 棋盘状态与规则
│   ├── game.py                      # 对局控制与记录
│   ├── heuristic.py                 # 局面评估函数
│   ├── main.py                      # 程序入口与界面
│   └── visualizer.py                # 搜索树可视化
├── tests/
│   └── test_astar.py                # 单元测试
└── requirements.txt                 # Python 依赖列表
```
