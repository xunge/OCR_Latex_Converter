#!/usr/bin/env python3
"""
Build script for packaging DeepSeek OCR application as Windows executable.
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

# App information
APP_NAME = "DeepSeek-OCR"
APP_VERSION = "2.0"
MAIN_SCRIPT = "app.py"
ICON_FILE = "icon.ico"  # Optional: add icon file if available

# PyInstaller configuration
PYINSTALLER_OPTIONS = [
    "--name=DeepSeek-OCR-v2",
    "--onefile",  # Create single executable
    "--windowed",  # Windows application (no console)
    "--clean",  # Clean temporary files
    "--noconfirm",  # Replace output directory without asking
    # Add data files and directories
    "--add-data=../README.md;.",
    "--add-data=../LICENSE;.",
    # Hidden imports to ensure all modules are included
    "--hidden-import=tkinter",
    "--hidden-import=tkinter.ttk",
    "--hidden-import=tkinter.font",
    "--hidden-import=tkinter.messagebox",
    "--hidden-import=tkinter.filedialog",
    "--hidden-import=PIL",
    "--hidden-import=PIL.Image",
    "--hidden-import=PIL.ImageTk",
    "--hidden-import=requests",
    "--hidden-import=threading",
    "--hidden-import=typing",
    "--hidden-import=typing_extensions",
    # Exclude unused modules to reduce size
    "--exclude-module=matplotlib",
    "--exclude-module=numpy",  # Only if not used
    "--exclude-module=scipy",   # Only if not used
    "--exclude-module=pandas",  # Only if not used
]

def check_requirements():
    """Check if required packages are installed."""
    required_packages = ["pyinstaller"]
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        print(f"Missing required packages: {', '.join(missing_packages)}")
        print("Please install them using: pip install " + " ".join(missing_packages))
        return False
    return True

def create_icon_if_needed():
    """Create a simple icon if none exists."""
    icon_path = os.path.join("..", ICON_FILE)
    if not os.path.exists(icon_path):
        print(f"Note: No icon file found at '{ICON_FILE}' in parent directory. You can add one for better branding.")
        # Remove icon from options if no icon file exists
        global PYINSTALLER_OPTIONS
        PYINSTALLER_OPTIONS = [opt for opt in PYINSTALLER_OPTIONS if not opt.startswith("--icon=")]
        return False

    # Update icon path in options
    for i, option in enumerate(PYINSTALLER_OPTIONS):
        if option.startswith("--icon="):
            PYINSTALLER_OPTIONS[i] = f"--icon={icon_path}"
            break
    else:
        PYINSTALLER_OPTIONS.append(f"--icon={icon_path}")
    return True

def build_executable():
    """Build the executable using PyInstaller."""
    print("Building DeepSeek OCR executable...")

    # Build command
    main_script_path = os.path.join("..", MAIN_SCRIPT)
    cmd = ["pyinstaller"] + PYINSTALLER_OPTIONS + [main_script_path]

    print(f"Running command: {' '.join(cmd)}")

    try:
        # Run PyInstaller
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Build completed successfully!")
        print(result.stdout)

        # Check output
        dist_dir = Path("dist")
        if dist_dir.exists():
            exe_files = list(dist_dir.glob("*.exe"))
            if exe_files:
                print(f"\n📦 Executable created: {exe_files[0]}")
                print(f"📏 File size: {exe_files[0].stat().st_size / (1024*1024):.1f} MB")
                return True
            else:
                print("❌ No executable file found in dist directory")
                return False
        else:
            print("❌ No dist directory created")
            return False

    except subprocess.CalledProcessError as e:
        print(f"❌ Build failed with error:")
        print(e.stderr)
        return False
    except FileNotFoundError:
        print("❌ PyInstaller not found. Please install it with: pip install pyinstaller")
        return False

def create_portable_package():
    """Create a portable package with the executable."""
    print("\nCreating portable package...")

    dist_dir = Path("dist")
    package_dir = Path(f"DeepSeek-OCR-v2-Windows")

    # Remove existing package directory
    if package_dir.exists():
        shutil.rmtree(package_dir)

    # Create package directory
    package_dir.mkdir(exist_ok=True)

    # Copy executable
    exe_files = list(dist_dir.glob("*.exe"))
    if exe_files:
        shutil.copy2(exe_files[0], package_dir)
        print(f"✅ Copied executable: {exe_files[0].name}")

    # Create documentation files
    readme_content = """# DeepSeek OCR 客户端 v2.0 - Windows 可执行版本

## 使用说明

1. **运行应用**：双击 `DeepSeek-OCR-v2.exe` 启动应用程序

2. **功能介绍**：
   - 🖼️ **图像 OCR**: 支持剪贴板图像粘贴和智能文本识别
   - 📄 **PDF 处理**: 批量文件上传和页面范围选择
   - 🔧 **LaTeX 转换**: 自动将识别的文本转换为 LaTeX 格式
   - 📥 **结果下载**: 处理完成后自动下载结果文件

3. **系统要求**：
   - Windows 10 或更高版本
   - 网络连接（用于与 OCR 服务器通信）

4. **注意事项**：
   - 首次运行可能需要防火墙权限
   - 确保网络连接正常
   - 大文件处理需要等待时间

5. **技术支持**：
   - 如有问题，请检查网络连接和服务器状态
   - 详细使用说明请参考项目文档

---
构建时间: {build_time}
版本: v2.0
"""

    from datetime import datetime
    readme_path = package_dir / "README-Windows.txt"
    readme_path.write_text(readme_content.format(build_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")), encoding='utf-8')
    print("✅ Created README-Windows.txt")

    # Create batch file for easy running
    batch_content = """@echo off
title DeepSeek OCR v2.0
echo Starting DeepSeek OCR Application...
echo.
dist\\DeepSeek-OCR-v2.exe
if errorlevel 1 (
    echo.
    echo Application encountered an error.
    pause
)
"""

    batch_path = package_dir / "run_app.bat"
    batch_path.write_text(batch_content, encoding='utf-8')
    print("✅ Created run_app.bat")

    print(f"\n📦 Portable package created: {package_dir}")
    return True

def main():
    """Main build process."""
    print("=" * 50)
    print("DeepSeek OCR v2.0 - Windows Build Script")
    print("=" * 50)

    # Check current directory
    main_script_path = os.path.join("..", MAIN_SCRIPT)
    if not os.path.exists(main_script_path):
        print(f"❌ Error: {MAIN_SCRIPT} not found in parent directory")
        print("Please run this script from the build/windows/ directory")
        print("Or run from project root using: python build/windows/build_windows_exe.py")
        return 1

    # Check requirements
    if not check_requirements():
        return 1

    # Create icon if needed
    create_icon_if_needed()

    # Build executable
    if not build_executable():
        return 1

    # Create portable package
    if not create_portable_package():
        return 1

    print("\n" + "=" * 50)
    print("🎉 Build completed successfully!")
    print("=" * 50)
    print("📁 Output directory: DeepSeek-OCR-v2-Windows/")
    print("🚀 You can now distribute the portable package to Windows users")
    print("\nTo test the executable:")
    print("1. Navigate to DeepSeek-OCR-v2-Windows/")
    print("2. Double-click DeepSeek-OCR-v2.exe")
    print("3. Or run: run_app.bat")

    return 0

if __name__ == "__main__":
    sys.exit(main())