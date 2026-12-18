"""将一次检索的全部余弦分数按图库原顺序绘成透明 PNG。"""
import os
from pathlib import Path

# 字体索引缓存在工程内部。
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / "tmp/mpl"))
import base64
from io import BytesIO
from threading import Lock

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

_lock = Lock()


def chart_png(all_scores, results, compact=False):
    """直接使用后端已产生的数据，排名和图库编号分开处理。"""
    if not results or not all_scores:
        raise ValueError("绘图需要非空的检索结果")
    top = {str(r["display_id"]) for r in results}
    best = str(results[0]["display_id"])
    labels = [str(r["display_id"]) for r in all_scores]
    scores = [float(r["score"]) for r in all_scores]
    colors = ["#A65018" if s == best else "#C58D56" if s in top
              else "#DFC5A5" for s in labels]
    # 每次请求使用独立画布，不写共享的临时图表文件。
    with _lock, BytesIO() as output:
        size = (4.8, 2.2) if compact else (10, 1.95)
        fig = Figure(figsize=size, dpi=150, layout="constrained")
        fig.patch.set_alpha(0)
        ax = fig.subplots()
        ax.patch.set_alpha(0)
        n = len(labels)
        # 每条记录都绘制一根柱子，仅减少标签，保留首尾编号。
        ax.bar(range(n), scores, width=0.68 if n > 25 else 0.42, color=colors)
        intervals = 5 if compact else 10
        if n <= 12:
            ticks = list(range(n))
        else:
            ticks = [0] + [round(i*n/intervals)-1 for i in range(1, intervals+1)]
        ax.set_xticks(ticks, [labels[i] for i in ticks])
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.tick_params(length=0, colors="#553522", labelfontfamily="DejaVu Serif", labelsize=12, pad=6)
        ax.spines[:].set_visible(False)
        ax.axhline(0, color="#907A66", linewidth=0.7)
        ax.margins(x=0.025, y=0.12)
        FigureCanvasAgg(fig).print_png(output)
        return base64.b64encode(output.getvalue()).decode("ascii")

