# bburmazhy 1.0.1
凉山彝文图片样本采集软件源代码，包含 Windows、Android 与 GitHub Actions 工程。

- 名称：bburmazhy；版本：1.0.1
- Android 包名：com.bburmazhy
- 字符：U+A000–U+A48C，连续码位共 1165 个（正式发布前请与权威字表核对）
- Windows：Python 3.11 + PySide6；EXE 使用 PyInstaller 打包，Python 运行环境随 EXE 打包
- Android：Kotlin + Jetpack Compose

## 当前实现
Windows：1165 字符列表、字符/码位/可选拼音搜索、画笔（钢笔/毛笔/马克笔）、PNG/SVG 文件保存、PDF 第一页和图片导入、鼠标框选裁剪、样本列表、ZIP 数据集导入导出。
Android：字符列表、触控绘画并保存 PNG、图片/PDF 选择、框选并保存 PNG。
GitHub Actions：分别构建 Windows 文件夹和 Android Debug APK。

## Windows 运行
安装 Python 3.11 后依次运行 `scripts/install_windows.bat`、`scripts/run_windows.bat`。打包运行 `scripts/build_windows.bat`。

## Android 运行
Android Studio 打开 `android/`，安装 JDK 17 与 Android SDK 35，等待 Gradle 同步后构建 APK。

## 重要限制
这是样本采集基础版，不包含已训练的 OCR 模型，不能宣称已有自动识别准确率。Windows SVG 当前以内嵌 PNG 方式保存，并非可编辑矢量笔画。Android 端尚未实现 SVG 与 ZIP 数据集导入导出。PDF 当前处理第一页。用户指定图标 `A35D_ꍝ_001_1796952588078.png` 未在本次请求中附带，assets 目录仅作预留。
