# 随机过程期末作业 · 次日光伏功率预测

[小组仓库](https://github.com/SP-2026-Team-ZLZ/Wanxiang) · [任务列表](https://github.com/SP-2026-Team-ZLZ/Wanxiang/issues) · [任务分工与验收](TASKS.md)

首次实验基于上游版本 `065315cc5542dcdc6963332a47c5f21e691dbae8` 的工作流。下面的命令均从仓库根目录开始。课程文件集中在 coursework/。

## 从哪里开始

- 实验负责人先按 [第一题](task1/README.md) 运行路线 B，保存滚动预测，再按 [第二题](task2/README.md) 扩展比较。
- 分析负责人可直接阅读 station00.csv 设计场景规则，等第一题导出预测后核对时间窗口。
- 研究负责人按 [第三题](task3/README.md) 复跑原版基线，在训练期设计研究假设。第三题使用单独的学生包和环境。

## 如何提交

在小组仓库领取一项任务。先更新 main，再用任务表中的分支名新建分支。以下以 T02 为例。

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/workflow
# 完成实验，核查待提交文件
git status --short
git add coursework/task1 coursework/report/01-workflow.md
git diff --cached --stat
git commit -m "T02 复现 PVOD 双模型滚动评测"
git push -u origin feature/workflow
```

在 GitHub 新建 Pull Request，目标选择 **SP-2026-Team-ZLZ/Wanxiang 的 main**。正文写明实际命令、指标、结果路径和局限，使用 `Closes #编号` 关联真实 Issue。另一位成员复核后合并，下一项任务从最新 main 开始。任务代号 T01 等与 GitHub 自动生成的编号相互独立。

## 结果交接

每次实验记录代码版本、Python 与依赖、数据范围、随机种子、参数、验证和测试样本数。保留官方输出列名。汇总表用 UTF-8 CSV，图片用 300 DPI PNG，文件名包含题号和用途。大型中间文件放在各题的 outputs/，提交可复现脚本和必要结果。不要提交学生包原始数据、密钥或本地环境。

报告按[章节规范](report/README.md)分文件编写。所有结论注明对应实验和样本范围。
