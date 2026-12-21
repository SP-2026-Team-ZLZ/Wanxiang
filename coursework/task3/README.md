# 第三题 · 独立离线评测

将课程学生包的 train.csv 复制到 coursework/task3/。仓库保留原始驱动和当前改进算法，数据由组员各自在本地放置。已验证环境为 Python 3.13.7。

```bash
cd coursework/task3
uv venv --python 3.13
uv pip install -r ../requirements.txt
uv run --no-project --offline python run.py
uv run --no-project --offline python validate.py
```

也可以在已安装依赖的环境运行 `python run.py` 和 `python validate.py`。原版基线见 [分站结果](results/baseline.csv)。改进后将验证输出另存，不覆盖基线。

- run.py 保持教师原件。只在 solution.py 实现 fit(train)、predict(models, history, forecast)。候选模型放 experiments/，由算法负责人统一接入。
- 每个样本只有本站 672 行历史和 96 行次日预报。预测时按原顺序返回 96 个有限的 MW 值。不得读取未来实测、共享测试信息或在盲测时更新模型。
- 训练截止 2025-11-29。三站各验证 12 月 7、15、23、31 日，含夜间。各站逐点绝对误差除以装机容量取平均，再对三站等权平均，以百分数表示。正式盲测由教师另行执行。
- 在同一批验证样本比较基线、改进方案和消融版本。额外滚动验证需逐窗口限制训练截止时间。

正式接口采用第一版单日修正。见[第三题综合报告与复现说明](../report/chapters/03-task3.md)。逐点文件中 full 是正式预测，refined 是七日对照。
