# 开发与构建

使用 Windows x64、Python 3.11 和 PowerShell 7。所有命令从根目录运行。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -e .
.\scripts\run.ps1
.\.venv\Scripts\python.exe -m pytest -q
.\scripts\build.ps1
```

运行依赖由 requirements.txt 提供。开发依赖增加测试和打包工具。只安装运行依赖时仍需通过 pip install -e . 注册包入口、资源和版本元数据。修改 pyproject.toml 中的版本后重新安装并同步 CHANGELOG。

- src/quicklabel 放应用逻辑。assets 和 docs 通过 setuptools 映射为资源包，保留其中的 __init__.py。
- 从项目根目录执行 python -m quicklabel.visuals 可依据 assets/QuickLabel.svg 重新生成 ICO，重新打包后 EXE 图标生效。
- build.ps1 默认使用 .venv，缺少时会创建。指定 -Python 参数会复用已安装开发依赖和本项目的解释器。-Work 指定中间目录，-Destination 指定新的输出目录。
- 默认输出 dist/QuickLabel、带版本号的 Windows ZIP 及同名 .sha256。已有同名结果时使用新目录，不覆盖正在使用的便携版。
- 打包脚本复制使用说明、手套类别和第三方清单。构建后请检查 EXE 文件版本、ZIP 校验值和解压运行情况。便携版 config.json 属于个人偏好，不加入发行包。

本地 portable 和 releases 供实际使用与留存。开发改动不会自动更新这些目录。

## 版本约定

版本仅在 pyproject.toml 中定义，按 Python 包规范填写。当前测试基线为 1.0.0b1，界面和 Windows 版本字符串显示 1.0.0-beta.1，压缩包使用 QuickLabel-v1.0.0-beta.1-Windows-x64.zip。Windows 固定数字版本为 1.0.0.0，预发布标志开启。后续 Beta 序号通过版本字符串区分。

支持三段正式版本以及 a、b、rc 加序号的预发布版本。更新版本后重新安装包，构建脚本会校验安装的元数据。构建只生成本地文件，不创建 Git 标签或发布记录。
