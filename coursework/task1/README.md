# 第一次实验 · 路线 B

从仓库根目录运行。使用官方 .python-version 指定的 Python 3.11 和已有 uv.lock。

```bash
cd packages/energy-expert
uv sync --locked --group dev
uv run python examples/quickstart.py
uv run python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge --h 96 --step 96 --context 672 --season-length 96 --num-samples 3 --top-k 2 --plot --plot-seed 42 --output ../../coursework/task1/results
```

按时间划分 60% / 20% / 20%，从 selection.json 核对真实边界、训练期内部窗口与调参记录。validation_scores.csv 用于排名，test_comparison_scores.csv 和 test_comparison_forecasts.csv 用于多模型比较。单独的 test_scores.csv 不代表所有候选模型。绘图种子 42 只控制选窗。

选一个完整测试窗口绘制实测与两条预测曲线，说明起报时间、单位和选窗理由。记录日期索引的转换，区分历史实测 lmd_ 与起报时可用的预报 nwp_。
