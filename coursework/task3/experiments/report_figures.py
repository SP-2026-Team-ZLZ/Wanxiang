"""Rebuild the three report panels from the course data and frozen algorithms."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

import ablation
import fusion
from generalization import ROOT, run

OUT = ROOT.parent / "figures/task3"
INK, BLUE, GREEN, ORANGE = "#19364c", "#416aad", "#008171", "#ce572b"
font = next((name for name in ["Microsoft YaHei", "Noto Sans CJK SC", "SimHei", "PingFang SC"]
             if name in {f.name for f in font_manager.fontManager.ttflist}), None)
if not font:
    raise RuntimeError("Install Noto Sans CJK SC to draw the Chinese figure labels")
plt.rcParams.update({"font.family": font, "font.size": 10, "axes.unicode_minus": False,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#b0bdca", "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.axisbelow": True})


def save(fig, name):
    fig.savefig(OUT / (name + ".png"), dpi=300, facecolor="white")
    plt.close(fig)


def residuals(data):
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=.09, right=.98, bottom=.21, top=.79, wspace=.12)
    for ax, (site, frame) in zip(axes, data[data.time < "2025-11-30"].groupby("site")):
        daily = frame.groupby(frame.time.dt.normalize())[["nwp_ghi", "lmd_ghi"]].mean()
        f, g = daily.nwp_ghi.to_numpy()[1:], daily.lmd_ghi.to_numpy()
        z = np.column_stack([np.ones(len(f)), f])
        pair = np.column_stack([f - g[:-1], f - g[1:]])
        x, y = (pair - z @ np.linalg.lstsq(z, pair, rcond=None)[0]).T
        ax.grid(color="#e7edf2")
        ax.scatter(x, y, s=12, alpha=.36, color=BLUE, edgecolors="none")
        line = np.array([x.min(), x.max()])
        ax.plot(line, line * (x @ y) / (x @ x), color=GREEN, lw=2.4)
        ax.set_title(f"{site} 站     偏相关  {np.corrcoef(x,y)[0,1]:.3f}", loc="left", pad=10)
        ax.set_xticks([-100, 0, 100])
    axes[0].set_ylabel("当日预报误差残差（W/m²）")
    fig.supxlabel("当日预报与昨日实测之差的残差（W/m²）", fontsize=10, y=.045)
    fig.suptitle("控制日均预报后，历史差距与预报误差仍呈正相关", weight="bold", y=.99)
    save(fig, "history-signal")


def examples():
    df = pd.read_csv(ROOT / "results/ablation_predictions.csv", parse_dates=["time"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.95), sharey=True)
    fig.subplots_adjust(left=.075, right=.98, bottom=.18, top=.75, wspace=.12)
    for ax, day in zip(axes, [23, 15]):
        part = df[(df.site == "C") & (df.time.dt.day == day)].sort_values("time")
        assert len(part) == 96
        hours = np.arange(96) / 4
        ax.fill_between(hours, part.power_mw, color="#e5edf4")
        for field, color, label, style in [("power_mw", INK, "实测功率", "-"),
                                           ("original", ORANGE, "学生包原版", "--"),
                                           ("full", GREEN, "第一版", "-")]:
            ax.plot(hours, part[field], color=color, label=label, ls=style, lw=2)
        err = part[["original","full"]].sub(part.power_mw, axis=0).abs().mean() * 100 / 25
        ax.set_title(f"12 月 {day} 日      nMAE   {err.original:.3f}% → {err.full:.3f}%", loc="left", pad=9)
        ax.grid(axis="y", color="#e1e9ef")
        ax.set(xlim=(0,24), xticks=range(0,25,4), xlabel="本地时间（时）")
    axes[0].set_ylabel("功率（MW）")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right", ncol=3, frameon=False)
    fig.text(.074,.93,"C 站   /   历史修正的收益与失效", fontsize=13, weight="bold")
    save(fig,"case-pair")


def schedules(data):
    results = fusion.evaluate(data)
    groups = results[results.end != 333].groupby(["end","offset"])[fusion.NAMES].mean()
    assert len(groups) == 24
    cmap = LinearSegmentedColormap.from_list("gain", [ORANGE, "#f6f8fa", GREEN])
    fig, axes = plt.subplots(2, 1, figsize=(10, 4.8))
    fig.subplots_adjust(left=.115, right=.97, bottom=.17, top=.82, hspace=.51)
    for ax, name, title in zip(axes, ["refined","dynamic"], ["第二版 · 七日加权", "第三版 · 动态融合"]):
        gain = (groups["first"] - groups[name]).unstack().to_numpy()
        ax.imshow(gain, cmap=cmap, vmin=-.30, vmax=.30, aspect="auto")
        ax.set_yticks(range(3), ["70 天","166 天","262 天"])
        ax.set_ylabel("训练长度")
        ax.set_xticks(range(8))
        ax.tick_params(length=0, pad=6)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for (i,j), val in np.ndenumerate(gain):
            ax.text(j,i, f"{val:+.3f}" if abs(val) > 1e-10 else "0", ha="center", va="center",
                    color="white" if abs(val)>.18 else INK, fontsize=10)
        ax.set_title(title, loc="left", pad=7)
    axes[0].tick_params(labelbottom=False)
    axes[1].set_xlabel("首个历史窗口相对训练截止次日的推迟天数")
    fig.text(.115,.935,"相对第一版的 nMAE 降幅（百分点）", fontsize=13, weight="bold")
    fig.text(.75,.935,"正值为改善",color=GREEN)
    fig.text(.87,.935,"负值为退步",color=ORANGE)
    save(fig,"schedule-gains")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    data = run.load(ROOT / "train.csv")
    ablation.main()
    residuals(data)
    examples()
    schedules(data)
