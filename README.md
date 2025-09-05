# 浏览器置顶工具

本工具提供：
- 下拉选择常见浏览器或手动指定本地浏览器可执行路径（仅用于记录/选择，不会自动启动原生浏览器）
- 设置嵌套浏览器窗口的尺寸与透明度
- 输入网址并点击“打开浏览器”
- 永远置顶的控制窗口；新开的嵌套浏览器窗口按设定尺寸与透明度创建；运行中调整透明度会实时同步
- 提供 Windows 一键打包脚本，生成可在未安装 Python 的机器上运行的独立 EXE

## 运行环境（源码方式）
- Windows 10+
- Python 3.10+（建议 64 位）

## 安装依赖并运行（源码）
```bash
pip install -r requirements.txt
python main.py
```

## 打包为独立 EXE（无需安装 Python）
方法一：一键脚本（推荐）
```bat
build_windows.bat
```
打包完成后，可执行文件位于：`dist\BrowserEmbedTool\BrowserEmbedTool.exe`

方法二：手动命令
```bash
pip install pyinstaller
pyinstaller --noconfirm BrowserEmbedTool.spec
```

若你不使用 spec 文件，也可以直接：
```bash
pyinstaller --noconfirm --windowed --name "BrowserEmbedTool" --collect-all PySide6 main.py
```

## 说明
- 若目标机器缺少 VC++ 运行库，首次运行可能需要安装对应组件；大多数情况下 PyInstaller 会一并打包所需 DLL。
- 如需隐藏控制台，已在 spec 设置为 `console=False`。
- 若遇到 WebEngine 资源缺失或空白页，确保使用 spec 或 `--collect-all PySide6` 打包。
