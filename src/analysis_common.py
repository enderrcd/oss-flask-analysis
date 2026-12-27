"""分析模块公共工具：数据加载、中文字体、图表保存。

所有分析脚本共享同一套数据加载与绘图约定，
纯统计函数与绘图函数分离，便于 pytest 测试统计逻辑。
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无 GUI 环境下后台出图

import matplotlib.pyplot as plt
import pandas as pd

# Windows 控制台默认 GBK，统一按 UTF-8 输出避免个别字符报错
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHARTS = ROOT / "charts"

FONT_CANDIDATES = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "SimSun"]


def load_commits() -> pd.DataFrame:
    """读取 commits.csv 并补充日期维度列。"""
    df = pd.read_csv(DATA / "commits.csv")
    df["author_dt"] = pd.to_datetime(df["author_date"], utc=True).dt.tz_localize(None)
    df["year"] = df["author_dt"].dt.year
    df["month"] = df["author_dt"].dt.to_period("M")
    return df


def setup_chinese_font() -> None:
    """配置 matplotlib 中文字体，保证图表中文正常显示。"""
    from matplotlib import font_manager

    installed = {f.name for f in font_manager.fontManager.ttflist}
    chosen = [f for f in FONT_CANDIDATES if f in installed]
    if chosen:
        plt.rcParams["font.sans-serif"] = chosen + ["DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False


def save_fig(fig, name: str) -> Path:
    """保存图表到 charts/ 并关闭 figure，返回输出路径。"""
    CHARTS.mkdir(exist_ok=True)
    out = CHARTS / name
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"saved: {out}")
    return out
