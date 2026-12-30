# 测试说明

按 [开发与构建](development.md) 安装开发环境，运行以下命令。

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m pytest -q
```

默认测试使用临时目录与合成输入。真实样本测试默认跳过。若有本地测试副本，将 QUICKLABEL_FIXTURES 指向含 pics/ 图片和 real/ 同名单类别 TXT 的父目录。要求输入类别为 0，结果写到 pytest 临时目录。禁止把测试副本加入仓库。

| 模块 | 验证范围 |
|---|---|
| versions | 预发布版本、正式版本、Windows 数字版本和异常输入 |
| labels | 字节保留、非法标签、YAML |
| canvas | 绘制、缩放、拖动、悬停、重叠框与辅助线 |
| save | 输出优先级、保存失败、手动保存和可选样本 |
| shortcuts | 切换目标、撤销、快捷键与设置 |
| ui | 快速翻页、单行工具栏、类别按钮与目标列表 |

本次 Beta 基线验证中，Windows x64、Python 3.11、Qt 离屏环境下，启用独立样本副本的 26 项测试通过（含 7 项版本格式与边界测试）。另检查 960、1280 和 1440 像素窗口。离屏测试未覆盖真实网络断连、多显示器 DPI 切换或独立无 Python 电脑。
