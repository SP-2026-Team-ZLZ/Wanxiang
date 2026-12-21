# 张栩涛负责部分

本地分支为 `feature/xutao-analysis-slides`，从已同步的 main 创建。本次完成图片分工中的典型高误差时段分析、三站差异与失败案例分析及汇报 PPT。仓库任务代号分别为 T06、T10、T12，图片中的编号与任务代号不同。未创建远程 Issue、推送分支或提交 PR。

## 可直接使用的文件

|交付|位置|
|---|---|
|典型高误差时段报告|[02-errors.md](report/02-errors.md)|
|三站差异与失败案例报告|[03-errors.md](report/03-errors.md)|
|11 页可编辑课堂汇报|[PPTX](presentation/output/次日光伏功率预测_7分钟汇报.pptx)|
|逐页讲稿及答辩问答|[7 分钟汇报讲稿](presentation/7分钟汇报讲稿.md)|
|典型时段分析程序|[error_analysis.py](task2/error_analysis.py)|
|三站误差分析程序|[site_errors.py](task3/experiments/site_errors.py)|
|自动检查|[test_error_analysis.py](tests/test_error_analysis.py)|

PPT 覆盖小组整体研究，使用已有第一、二题结果和第三题综合结论，新增两部分误差分析。没有改动其他成员的模型、原始驱动或综合报告。图表为原生可编辑对象，8 个图表均嵌入数据工作簿及来源说明。PPT 备注中包含逐页讲稿和来源。

讲稿安排共 420 秒，尚未进行真人计时演练。所有实验结论限于公开数据，未声称完成教师盲测。

## 本地复现

本次实际使用 CPython 3.13.9、NumPy 2.3.5、pandas 2.3.3、Matplotlib 3.10.6。依赖固定在 `analysis-requirements.txt`，与已有第三题环境说明分开保存。若要安装，可在个人环境运行 `python -m pip install -r coursework/analysis-requirements.txt`。

学生包原件位于本机微信接收目录。本次只复制 `train.csv` 到 `coursework/task3/`，原始 ZIP 未作修改。该数据和已有消融逐点输出受到仓库忽略规则保护。

在仓库根目录执行以下命令，可核验已有预测，复跑消融、两部分分析与自动检查，并重新计算 PPT 的图表数据。

```powershell
python coursework/run_xutao_analysis.py
```

这一入口不重新训练第一、二题模型，也不重建 PPT。第一、二题完整模型复现涉及独立依赖，见已有 `task1/README.md`。PPT 重建方法见 [presentation/README.md](presentation/README.md)。

## 分析规则与关键结论

- 第二题按 AutoRidge 的测试窗 MAE 取最大的两窗，得到 28、24。前者主要低估，后者主要高估。两窗分别属于低波动和高波动组。
- 第三题在全部 12 个场站日上按原版减第一版的 nMAE 选极值。最大退步为 C02，最大改善为 B04。该规则与综合报告中只在 C 站选案例的范围不同，报告已说明。
- 第一版三站平均 nMAE 由 1.8383% 降至 1.7077%，但只有 7 个场站日改善。B 站贡献三站降幅之和的 72.95%。
- C02 的历史差距接近零，较高的基础转换系数加重高估。本节没有据此修改正式算法。

输出包括 7 幅 300 DPI 图、6 份汇总 CSV 与 2 份输入指纹和环境记录。两部分脚本会核对唯一键、每窗点数、时间网格、原始标签和官方基线。12 项单元检查覆盖指标计算、选样规则及异常输入。

## 本地核验范围

已实际运行 `compare.py`、`ablation.py`、`site_errors.py`、`error_analysis.py`、`validate.py` 和 `generalization.py`。PPT 的跨时段图表也由脚本重新计算，共 864 个场站日。

PPT 已通过文件结构、字体、备注、原生图表与嵌入数据一致性检查，并在 Microsoft PowerPoint 16.0 中实际打开和导出全部 11 页。另在测试副本中修改代表性图表数值、调整图表尺寸，并修改两张原生表格的单元格，保存重开后均保留。渲染产物与检查日志保留在 `presentation/.build/`，该目录不提交。真人计时和教师盲测仍由相应参与者完成。
