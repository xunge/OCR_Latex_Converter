import PyInstaller.__main__
import os
import platform

# 检查是否是 macOS
if platform.system() != "Darwin":
    print("This script is for macOS only!")
    exit(1)

# PyInstaller 配置
args = [
    'app.py',  # 你的主程序文件
    '--name=OCR_Latex_Converter',  # 应用名称
    '--windowed',  # 不显示命令行窗口
    '--onefile',  # 打包成单个文件
    '--icon=app_icon.icns',  # 应用图标（如果有的话）
    '--add-data=requirements.txt:.',  # 添加依赖文件
    '--osx-bundle-identifier=com.yourcompany.ocrlatexconverter',  # Bundle ID
    '--target-architecture=arm64',  # 支持 M1 和 Intel Mac
    '--clean',  # 清理临时文件
]

# 执行打包
PyInstaller.__main__.run(args)