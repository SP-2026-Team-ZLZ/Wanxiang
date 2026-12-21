# 第一题　复现 PVOD 滚动评测

在仓库根目录用 PowerShell 执行以下命令。使用 Python 3.11 和 uv，依赖由上游锁文件约束。先进行合成数据自测，再运行 station00 单站实验。首次安装依赖需联网或有本地缓存。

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
& $py ../../coursework/task1/plot_window.py --window 1
```

SeasonalNaive 和 AutoRidge 按时间划分训练、验证和测试集。MLForecast 内部搜索种子为 0，三次试验。测试阶段固定参数，按 96 点滚动。绘图固定选择第一个完整测试窗口，不随机抽窗。

核对 [验证排名](results/validation_scores.csv) 和 [测试指标](results/test_comparison_scores.csv)。AutoRidge 测试 MAE 为 0.350358，SeasonalNaive 为 0.372719。详见[实验记录](../report/chapters/01-workflow.md)及[窗口分析](../report/chapters/01-window.md)。

如仅核查仓库已有结果，可在安装 NumPy、pandas 的环境中从仓库根目录执行 `python coursework/task1/check_workflow.py`。
