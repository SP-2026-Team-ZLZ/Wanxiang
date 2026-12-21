# 第一题 · 路线 B 的滚动评测

在 PVOD 单站 station00 上，验证集选择了 AutoRidge。测试集上，它比直接重复上一天曲线的 SeasonalNaive 降低了 **6.00% 的 MAE**。这个结论覆盖 32 个完整窗口，包含低功率和零功率时段。

|验证排名|方法|验证 MAE|验证 RMSE|测试 MAE|测试 RMSE|
|---:|---|---:|---:|---:|---:|
|1|AutoRidge|0.499290|0.961381|0.350358|0.697265|
|2|SeasonalNaive|0.508167|1.031854|0.372719|0.775818|

误差沿用 [station00 的 power 标度](../../../packages/energy-expert/dataset/PVOD/README.md)，数据未标注物理单位或时区。计算 MAE 时对所有点的绝对误差求均值，RMSE 为全部点均方误差开方。

## 数据和信息边界

[官方读入函数](../../../packages/energy-expert/examples/pvod_split_pipeline.py) 将 date_time 和 power 改名为 ds 和 y，按时间排序去重，保留最后一个缺口后的连续 15 分钟网格，不插值。对 15,802 点依次取前 60% 和随后 20%（分别向下取整），其余留作测试。

|区间|首点|末点|点数|完整计分窗口|
|---|---|---|---:|---|
|训练|2018-12-31 01:30|2019-04-08 19:30|9,481|91 个内部验证窗|
|验证|2019-04-08 19:45|2019-05-11 17:30|3,160|32 个，余 88 点|
|测试|2019-05-11 17:45|2019-06-13 15:45|3,161|32 个，余 89 点|

起报时间 origin 是最后可见的历史时刻，第 k 个目标为 origin 加 k × 15 分钟。每次预测 96 点，向前滚动 96 点。已到达的实测值可进入下一窗历史。末尾不满 96 点不计分。时间戳未经时区换算，因此 24 小时窗口不一定从零时开始。

工作流将历史气象观测 lmd_* 和天气预报 nwp_* 分开管理。未来实测不可用，未来预报需在起报前发布，文件缺少发布时间记录。本次两个适配器实际只读取历史功率及时间、序列标识，未用天气变量。

## 从训练到测试

1. SeasonalNaive 固定周期 96，逐点复制上一周期。AutoRidge 用 MLForecast 原生搜索，训练期至少预留 672 点，按 96 点步长从训练末端向前安排 91 个完整内窗，首窗有 745 点历史。每个候选在内窗重新拟合。672 是预测上下文长度，阶段初始拟合使用全部可见历史。
2. MLForecast 1.0.2 默认 TPE 采样种子为 0。三次试验的内部 MAE 依次为 0.223875、无穷大、0.213670。第二次没有可用特征，库直接返回无穷大。最终选择滞后 96、差分及局部标准化、无截距、岭惩罚系数 4.562047。详见 [选择记录](../../task1/results/selection.json)。
3. [官方评测流程](../../../packages/energy-expert/eneygyexpert/pipeline.py) 在验证开始前用训练期拟合，按验证 MAE 升序排名。保留前两名便于比较。测试开始前用训练和验证期重新拟合已定配置，每个阶段内冻结权重，只更新预测上下文。未用测试误差调参或重新排名。

## 复现与核验

[小组仓库](https://github.com/SP-2026-Team-ZLZ/Wanxiang) 基线 f92d0b3，算法来自[上游 065315c](https://github.com/SLAI-wanxiang-automl/Wanxiang/tree/065315cc5542dcdc6963332a47c5f21e691dbae8/packages/energy-expert)。Windows x64、CPython 3.11.9、uv 0.12.18。使用 uv.lock 约束的运行依赖，含 NumPy 1.26.4、pandas 2.1.4、scikit-learn 1.6.1、statsforecast 2.0.2、Optuna 4.5.0、Matplotlib 3.10.6。未安装完整开发依赖。以下为从仓库根目录复现的 PowerShell 命令，安装时可使用经锁文件校验的本地 wheel 缓存。

```powershell
cd packages/energy-expert
uv export --locked --no-dev --no-emit-project --no-hashes -o outputs-constraints.txt
uv venv --python 3.11 .venv-pvod
$py = (Resolve-Path .venv-pvod/Scripts/python.exe).Path
uv pip install --python $py -c outputs-constraints.txt mlforecast optuna matplotlib pandas scikit-learn statsforecast
$env:PYTHONPATH = (Get-Location).Path
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
& $py examples/quickstart.py
& $py examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge --h 96 --step 96 --context 672 --season-length 96 --num-samples 3 --top-k 2 --output ../../coursework/task1/results
& $py ../../coursework/task1/check_workflow.py
```

合成数据自测选中 weekly。核验脚本按原始功率重建时间轴，核对两阶段各模型的 3,072 个时间戳、起报点、步号、真值、季节基线及 MAE、RMSE。表中指标来自[验证结果](../../task1/results/validation_scores.csv)和[测试对比](../../task1/results/test_comparison_scores.csv)。[逐点结果](../../task1/results/test_comparison_forecasts.csv) 含官方自动生成的集成预测，表中仅比较指定模型。
