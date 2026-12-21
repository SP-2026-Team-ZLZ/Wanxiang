# 随机过程期末作业 · 次日光伏功率预测与历史信息修正研究

[阅读 PDF](report/随机过程期末报告_次日光伏功率预测与历史信息修正研究.pdf) · [下载 Word](report/随机过程期末报告_次日光伏功率预测与历史信息修正研究.docx) · [分章与补充实验](report/chapters/README.md) · [汇报 PPT](presentation/次日光伏功率预测_7分钟汇报.pptx) · [7 分钟讲稿](presentation/7分钟汇报讲稿.md)

本组在 PVOD 单站数据上复现滚动工作流，比较四种方法在不同辐照波动场景中的误差。在课程模拟数据上，第一版单日历史修正将三站公开验证平均 nMAE 从 1.8383% 降至 1.7077%。跨时段验证与失败案例见综合报告。正式盲测由教师独立执行。

## 复现入口

以下路径以仓库根目录为起点。上游项目基准为 [065315c](https://github.com/SLAI-wanxiang-automl/Wanxiang/tree/065315cc5542dcdc6963332a47c5f21e691dbae8)。各实验使用独立环境，请勿将两份版本不同的依赖清单装进同一环境。

|任务|输入与操作|主要结果|
|---|---|---|
|[第一题](task1/README.md)|Python 3.11，使用仓库内的 station00.csv，按路线 B 训练和评测|[测试成绩](task1/results/test_comparison_scores.csv)|
|[第二题](task2/README.md)|沿用第一题环境，比较四种方法，按实测辐照波动事后分组|[分场景误差](task2/results/scene_scores.csv)|
|[第三题](task3/README.md)|Python 3.13，按[预测依赖](requirements.txt)安装，将学生包 train.csv 放在 coursework/task3/|[正式算法](task3/solution.py) · [原始驱动](task3/run.py)|

## 核验已保存的实验结果

在单独的 Python 3.13 环境中准备好上述 train.csv 后运行以下命令。第一、二题使用已提交的预测结果，不重新训练。第三题重新运行消融和分站分析。场景逐点表和含实测功率的预测明细均在本地生成，无需上传。

```bash
python -m pip install -r coursework/analysis-requirements.txt
python coursework/run_xutao_analysis.py
```

该入口执行两项误差分析与 12 项单元检查。第三题扩展实验的逐条命令见[综合研究第六节](report/chapters/03-task3.md)。

## 小组分工

[SP-2026-Team-ZLZ / Wanxiang](https://github.com/SP-2026-Team-ZLZ/Wanxiang)

|成员|主要贡献|
|---|---|
|张景奕|仓库协作、第三题算法、消融及泛化验证、报告整合|
|李家良|路线 B 复现、典型窗口绘图、场景划分与四模型比较|
|张栩涛|逐窗与分站误差分析、自动检查、课堂汇报及讲稿|
