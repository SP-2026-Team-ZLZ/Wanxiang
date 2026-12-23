# 第二题　四种预测方法的场景比较与误差分析

先完成[第一题](../task1/README.md)或使用仓库已有的双模型结果。在同一 PowerShell 会话中继续，当前目录为 packages/energy-expert，沿用第一题的 Python 3.11 环境、线程配置和搜索种子 0。

```powershell
& $py ../../coursework/task2/scenarios.py
& $py examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge AutoLasso AutoLinearRegression --h 96 --step 96 --context 672 --season-length 96 --num-samples 3 --top-k 4 --output ../../coursework/task2/results
& $py ../../coursework/task2/compare.py
```

如只核验已有预测，在仓库根目录、[分析环境](../analysis-requirements.txt)中运行以下命令。误差分析脚本调用 compare.py，自动生成本地 results/scene_forecasts.csv，再计算逐窗误差。

```bash
python coursework/task2/scenarios.py
python coursework/task2/error_analysis.py
```

每个模型使用相同的 32 个完整测试窗。训练期相对辐照波动的中位数作为阈值，测试期低波动 12 窗、高波动 20 窗。实测标签只用于事后分析。按 AutoRidge 窗口 MAE 降序选出窗口 28 和 24。

[场景划分](../report/chapters/02-scenarios.md) · [四模型指标](results/scene_scores.csv) · [典型窗口](results/error_cases.csv) · [误差分析](../report/chapters/02-errors.md)

## 补充实验 · 固定特征后，L2 惩罚贡献了多少？

[机制分析与对照结果](../report/chapters/02-mechanisms.md)解释了两日平滑、Lasso 与基线重合以及普通回归的零功率偏移。使用第一题的 Python 3.11 环境（含 scikit-learn），从仓库根目录执行以下命令，无需重新搜索模型。

```bash
python coursework/task2/mechanisms.py
```

脚本核对仓库中的四模型预测，生成 [16 组指标](results/mechanisms/metrics.csv)、[系数](results/mechanisms/coefficients.csv)、[逐窗敏感性分析](results/mechanisms/windows.csv)和[案例图](../figures/task2/task2-mechanisms.png)。补充实验不参与选模。
