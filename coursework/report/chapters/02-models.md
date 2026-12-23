# 第二题 · 辐照度波动与预测误差

高波动组中，AutoRidge 的 MAE 比 SeasonalNaive 低 10.3%，RMSE 也更低。低波动组中，SeasonalNaive 的 MAE 更小，AutoRidge 的 RMSE 更小。由于平方误差对大偏差更敏感，按两种指标选出的模型可能不同。

## 同一批测试点上的比较

每个模型均预测 station00 的 32 个完整窗口，每窗 96 点。按[相对辐照度波动](02-scenarios.md)分组后，在组内合并全部点计算平均绝对误差和均方根误差，保留夜间、零功率点及原模型输出。单位沿用原始 power 标度。表内的窗口数和点数均按单个模型计。

|方法|低波动 MAE|低波动 RMSE|高波动 MAE|高波动 RMSE|全部 MAE|全部 RMSE|
|---|---:|---:|---:|---:|---:|---:|
|SeasonalNaive|0.279514|0.642544|0.428643|0.845761|0.372719|0.775818|
|AutoRidge|0.293668|0.581312|0.384373|0.758374|0.350358|0.697265|
|AutoLasso|0.279514|0.642544|0.428643|0.845761|0.372719|0.775818|
|AutoLinearRegression|0.320252|0.607588|0.432951|0.804338|0.390689|0.736740|
|窗口数 / 点数|12 / 1,152|12 / 1,152|20 / 1,920|20 / 1,920|32 / 3,072|32 / 3,072|

SeasonalNaive 沿用上一天曲线，AutoRidge 和 AutoLasso 分别采用 L2 和 L1 惩罚。初次加入 AutoLasso 后，它与 SeasonalNaive 的测试预测最大绝对差只有 4.44 × 10⁻¹⁶。这个结果仅说明本次所选配置的输出重合。为比较三条不同的预测曲线，我们保留这次结果，并加入无正则惩罚的 AutoLinearRegression，重新运行四模型流程。新增模型使用滞后 96、指数加权均值和滚动均值。各方法同时搜索了不同的变换与特征，差异不能单独归因于惩罚项。

四模型验证 MAE 依次为 AutoRidge 0.499290、AutoLasso 和 SeasonalNaive 并列 0.508167、AutoLinearRegression 0.526444。仍按验证 MAE 选 AutoRidge。测试时保留四个候选用于比较，未纳入官方额外输出的集成模型。未对负预测截零，例如线性回归最小预测为 −0.215。分组结果限于本次单站短期样本，实测波动标签在起报时未知，不能据此在线切换模型。

进一步固定 AutoRidge 的特征并移除 L2 惩罚，测试 MAE 仅从 0.350358 变为 0.350362。详见[补充实验：两日平滑、正则化与零功率偏移](02-mechanisms.md)。

## 复现与交接

先按[第一题](01-workflow.md)准备环境和双模型结果。继续在 packages/energy-expert 下运行以下 PowerShell 命令，沿用相同版本、线程设置与采样种子。

```powershell
& $py ../../coursework/task2/scenarios.py
& $py examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge AutoLasso AutoLinearRegression --h 96 --step 96 --context 672 --season-length 96 --num-samples 3 --top-k 4 --output ../../coursework/task2/results
& $py ../../coursework/task2/compare.py
```

[核验脚本](../../task2/compare.py) 调用第一题检查，核对起报时间、步号、目标时间、原始真值及各模型汇总指标，并核对两次运行的共有模型测试预测。场景清单按起报时间及首个预测时间多对一关联。各模型均有 3,072 个测试点，无漏窗或重复键。

- [分组指标](../../task2/results/scene_scores.csv) 含场景、方法、窗口数、点数、MAE 和 RMSE。
- 运行 compare.py 后生成的本地逐点表 `coursework/task2/results/scene_forecasts.csv` 共 12,288 行。后续误差分析可按 window_id 和 model 取一条曲线，用 ds 关联 station00 的 date_time。origin 为起报时间，forecast_start 为首个目标时间，y 与 y_pred 分别为实测与预测。
- [选模记录](../../task2/results/selection.json) 和[测试指标](../../task2/results/test_comparison_scores.csv) 用于复核参数和全期表现。
