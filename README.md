# QuickLabel

当前为 **v1.0.0-beta.1** 本地测试版，尚未正式发布。

Windows 离线 YOLO 矩形框标注工具。已有检测框时，勾选「锁定检测框」即可逐框改类，保留原始坐标文本和行顺序。类别由人指定，无需模型、账户或项目数据库。

![QuickLabel 浅色主题与示例零件](docs/images/preview.png)

[使用指南](docs/user-guide.md) · [深色界面](docs/images/dark.png) · [窄窗口](docs/images/narrow.png) · [开发与打包](docs/development.md) · [测试](docs/testing.md) · [版本记录](CHANGELOG.md)

## 使用便携版

解压 Windows x64 便携包，保留完整目录，双击 QuickLabel.exe。已有本地安装的用户可以继续使用 portable 目录。运行库与发布包不随源码提交。

**默认自动保存至输入标签目录。** 想保留原件，请在编辑前从「文件 → 设置保存目录」选择空目录。单独输出时，未修改的图片也需要按 S 才会写出完整标签。

## 试用示例

1. 分别打开 [图片目录](examples/demo/images)、[标签目录](examples/demo/labels)，加载 [classes.txt](examples/classes.txt) 或 [data.yaml](examples/data.yaml)。
2. 将保存目录设为根目录下新建的 labels_output。勾选「锁定检测框」。
3. 选中一个目标，按 1 或 2 改为圆形或方形。列表中的 ID 0 和 ID 1 对应文件里的类别编号。Ctrl+Z 撤销，A 和 D 翻页。
4. 也可启用类别刷，分别指定鼠标左右键的类别。处理手套数据可加载 [hand_classes.txt](examples/hand_classes.txt)。

## 源码启动

Windows x64、Python 3.11、PowerShell 7。在项目根目录执行以下命令。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\scripts\run.ps1
```

## 使用范围

当前为私有项目，未选定开源许可证。示例为合成图形。公开代码或对外分发程序前需确认项目授权与[第三方组件](THIRD_PARTY.md)的分发要求。
