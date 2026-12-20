# 任务分解

以下为建议的角色分工，最终贡献以实际提交和审核记录为准。统筹负责研究与集成，实验负责复现与模型比较，分析负责场景与误差分析。

|任务|角色|分支|依赖|
|---|---|---|---|
|T01 项目框架与复现规范|统筹|feature/project-setup|启动|
|T02 复现路线 B 的双模型滚动评测|实验|feature/workflow|T01|
|T03 绘制同一测试窗口的功率对比图|实验|feature/window-plot|T02|
|T04 确定场景划分和样本清单|分析|feature/scenarios|T01|
|T05 统一比较至少三种预测方法|实验|feature/comparison|T02、T04|
|T06 解释典型高误差时段|分析|feature/errors|T05|
|T07 探索三站数据并提出研究假设|统筹|feature/research|T01|
|T08 实现次日功率预测接口|统筹|feature/solution|T07|
|T09 实现独立对照与消融实验|实验|feature/ablation|T07 定方案，T08 后完成对照|
|T10 分析三站差异与失败案例|分析|feature/site-errors|T01 可开始，T08 后更新|
|T11 整合报告与复现检查|统筹|feature/final-report|各实验合并后|
|T12 制作 7 分钟课堂汇报|分析|feature/slides|T07 可起草，T11 后核数|

### T01 项目框架与复现规范

交付 公共目录、运行入口、评测约定与基线自测。核验原始 run.py 与两项基线，确认三题入口及数据路径。

### T02 复现路线 B 的双模型滚动评测

交付 task1/results 和 report/01-workflow.md。记录版本、环境、命令、时间边界、调参与选择过程。保存两种方法的验证排名、测试指标及逐点预测，检查时间对齐。

### T03 绘制同一测试窗口的功率对比图

交付 task1/plot_window.py、figures/task1 和第一题报告。注明窗口选择依据、预测起点与单位。同图展示实测、SeasonalNaive、AutoRidge 各 96 点，解释主要偏差。

### T04 确定场景划分和样本清单

交付 task2/scenarios.py 与 report/02-scenarios.md。明确至少两类场景的判定规则、样本数和日期范围。用训练期确定阈值，区分事后分析与预测输入，检查各组都有样本。

### T05 统一比较至少三种预测方法

交付 task2/results 与 report/02-models.md。复用第一题时间边界和窗口，加入第三种模型。核对各方法使用相同样本，按场景汇总 MAE、RMSE 及样本数。

### T06 解释典型高误差时段

交付 task2/error_analysis.py、figures/task2 和 report/02-errors.md。按明确标准选取高误差窗口，对照气象数据和功率曲线，解释可能成因和模型适用条件。

### T07 探索三站数据并提出研究假设

交付 task3/experiments 与 report/03-design.md。检查三站时间连续性、容量、缺失和预报偏差。用训练期提出可检验假设，预先规定对照组和验证方法。

### T08 实现次日功率预测接口

交付 task3/solution.py 和 report/03-method.md。实现 fit 和 predict，统一算法返回 96 个有限值。运行原始评测和分站验证，记录依赖、随机种子和结果。

### T09 实现独立对照与消融实验

交付 task3/experiments/ablation.py 与 report/03-ablation.md。按研究假设移除一个关键组件，在同一批样本比较原版、完整模型与消融模型，报告分站和平均 nMAE。

### T10 分析三站差异与失败案例

交付 task3/experiments/site_errors.py、figures/task3 和 report/03-errors.md。先用基线验证分析脚本。再比较改进前后分站误差，展示一个失败样本，说明结论的适用范围。

### T11 整合报告与复现检查

交付 report/ 最终报告、环境说明与提交清单。核对组织、Fork 地址、真实贡献、文献和三题结果。用干净环境复跑，核对 run.py 原件和提交包内容。

### T12 制作 7 分钟课堂汇报

交付 presentation/ 汇报文件与讲稿。覆盖研究问题、算法设计、实验比较、主要结论和局限。核对数字版本并完成计时演练。
