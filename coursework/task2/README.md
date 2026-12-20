# 第二题 · 场景对比

沿用 [第一题](../task1/README.md) 的站点、时间划分和滚动步长。可试用官方支持的 AutoRandomForest 作为第三个模型，先检查本机运行成本。命令在 packages/energy-expert 下运行。

```bash
uv run python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge AutoRandomForest --h 96 --step 96 --context 672 --season-length 96 --num-samples 3 --top-k 3 --output ../../coursework/task2/results
```

T04 先生成按预测起点索引的场景清单，至少两类。若按实测天气划分，明确其仅用于事后分析。T05 按场站、起报时间、目标时间对齐三种方法，核对缺失、重复与各组样本量，统一计算 MAE 和 RMSE。汇总表使用 scene、model、n_windows、n_points、mae、rmse 列。功率和误差单位以原始数据说明为准。

T06 从同一测试集挑选高误差窗口，叠加预报与实测气象曲线，解释模型差异和可能原因。
