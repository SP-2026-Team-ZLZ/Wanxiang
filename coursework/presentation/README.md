# 7 分钟课堂汇报

交付共 11 页，覆盖任务与信息边界、工作流复现、场景比较、典型误差、自主算法、消融、分站结果、失败案例和跨时段验证。

- [可编辑 PPTX](output/次日光伏功率预测_7分钟汇报.pptx) 中含逐页讲稿、来源和 8 个原生图表。
- [逐页讲稿与答辩问答](7分钟汇报讲稿.md) 按页安排合计 420 秒。该时间是规划，尚未进行真人计时演练。
- [两部分分析和复现总入口](../XUTAO_DELIVERY.md) 提供报告、代码、输出和验证范围。

## 内容来源

第一、二题使用仓库已有冻结预测和场景结果。第三题使用正式第一版及消融、跨时段实验。`prepare_deck_data.py` 从本地 CSV 读取图表数值，并重新调用跨时段评估生成 864 个场站日汇总，避免手工抄录。

`deck_data.json` 保留 PPT 用到的汇总数据和少量案例曲线。它不包含完整学生包。`speaker_notes.json` 是讲稿来源。原始学生包和完整消融逐点文件不提交。

## 重建方法

先在仓库根目录运行以下命令，生成两部分分析及数值输入。

```powershell
python coursework/run_xutao_analysis.py
```

PPT 通过 Codex 桌面内置的 `@oai/artifact-tool` 制作，本机版本为 2.8.266。构建脚本使用内置 Node.js、Python 和 Presentations 检查工具，普通 Python 分析环境不需要安装这些包。运行前可以通过 `CODEX_RUNTIME_ROOT` 和 `CODEX_PRESENTATIONS_SKILL` 指定对应运行时和技能目录。本机默认路径记录在 `build_deck.mjs` 中。

```powershell
$node = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1218-836-0_26.1218.836.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe'
& $node --check coursework/presentation/build_deck.mjs
$env:DECK_FILENAME = '次日光伏功率预测_7分钟汇报_重建.pptx'
& $node coursework/presentation/build_deck.mjs
```

新的导出文件应使用尚未存在的名称，以保留已经核验的版本。输出保存在 `output/`，中间文件、逐页 PNG 与结构检查记录保存在被忽略的 `.build/`。`enrich_chart_sources.py` 仅为原生图表的嵌入工作簿补充字体和来源说明，保留数值单元格的原始表示。

PPT 中的均值、百分比变化和文字注释是当前结果的静态叙述。如果修改图表背后的数据，需要重新运行构建，并核对这些文字结论。
