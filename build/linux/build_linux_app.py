#!/usr/bin/env python3
"""
Build script for packaging DeepSeek OCR application as Linux executable.
"""
import os
import sys
import subprocess
import shutil
import platform
from pathlib import Path

# App information
APP_NAME = "DeepSeek-OCR"
APP_VERSION = "2.0"
MAIN_SCRIPT = "app.py"
ICON_FILE = "icon.png"  # Optional: add icon file if available

# PyInstaller configuration
PYINSTALLER_OPTIONS = [
    "--name=DeepSeek-OCR-v2",
    "--onefile",  # Create single executable
    "--windowed",  # GUI application (no console)
    "--clean",  # Clean temporary files
    "--noconfirm",  # Replace output directory without asking
    # Add data files and directories
    "--add-data=../README.md:.",
    "--add-data=../LICENSE:.",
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
    # Linux specific imports
    "--hidden-import=PIL._tkinter_finder",
    # Exclude unused modules to reduce size
    "--exclude-module=matplotlib",
    "--exclude-module=numpy",  # Only if not used
    "--exclude-module=scipy",   # Only if not used
    "--exclude-module=pandas",  # Only if not used
]

def check_system_requirements():
    """Check if system requirements are met."""
    print("Checking system requirements...")

    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Error: Python 3.8 or higher is required")
        return False

    print(f"✅ Python version: {sys.version}")

    # Check if we're on Linux
    if platform.system().lower() != 'linux':
        print(f"❌ Error: This script is designed for Linux systems")
        print(f"   Current system: {platform.system()}")
        return False

    # Check for required system packages
    try:
        # Check for tkinter
        import tkinter
        print("✅ tkinter is available")
    except ImportError:
        print("❌ Error: tkinter is not available")
        print("   Please install: sudo apt-get install python3-tk (Ubuntu/Debian)")
        return False

    return True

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

def install_system_dependencies():
    """Install system dependencies based on distribution."""
    print("\nChecking system dependencies...")

    # Try to detect distribution
    try:
        with open('/etc/os-release', 'r') as f:
            os_release = f.read()
            if 'ubuntu' in os_release.lower() or 'debian' in os_release.lower():
                distro = 'debian'
            elif 'fedora' in os_release.lower() or 'centos' in os_release.lower() or 'rhel' in os_release.lower():
                distro = 'rhel'
            elif 'arch' in os_release.lower():
                distro = 'arch'
            else:
                distro = 'unknown'
    except:
        distro = 'unknown'

    packages_installed = True

    if distro == 'debian':
        print("Detected Debian/Ubuntu-based system")
        # Check for common dependencies
        dependencies = ["python3-tk", "libxcb-xinerama0"]
        missing = []
        for dep in dependencies:
            try:
                subprocess.run(["dpkg", "-l", dep],
                             capture_output=True, check=True)
            except (subprocess.CalledProcessError, FileNotFoundError):
                missing.append(dep)

        if missing:
            print(f"Missing system packages: {', '.join(missing)}")
            print(f"Install with: sudo apt-get install {' '.join(missing)}")
            packages_installed = False

    elif distro == 'rhel':
        print("Detected Fedora/RHEL-based system")
        dependencies = ["python3-tkinter", "libXinerama"]
        print(f"Make sure these packages are installed: {', '.join(dependencies)}")
        print(f"Install with: sudo dnf install {' '.join(dependencies)}")

    elif distro == 'arch':
        print("Detected Arch-based system")
        dependencies = ["tk"]
        print(f"Make sure these packages are installed: {', '.join(dependencies)}")
        print(f"Install with: sudo pacman -S {' '.join(dependencies)}")

    else:
        print("Could not detect Linux distribution")
        print("Please ensure you have the following installed:")
        print("- Python 3.8+ with tkinter support")
        print("- Required graphics libraries (X11, xcb, xinerama)")

    return packages_installed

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
    print("Building DeepSeek OCR executable for Linux...")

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
            exe_files = list(dist_dir.glob("DeepSeek-OCR-v2"))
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
    package_dir = Path(f"DeepSeek-OCR-v2-Linux")

    # Remove existing package directory
    if package_dir.exists():
        shutil.rmtree(package_dir)

    # Create package directory
    package_dir.mkdir(exist_ok=True)

    # Copy executable
    exe_files = list(dist_dir.glob("DeepSeek-OCR-v2"))
    if exe_files:
        shutil.copy2(exe_files[0], package_dir)
        print(f"✅ Copied executable: {exe_files[0].name}")

        # Make executable
        exe_path = package_dir / exe_files[0].name
        os.chmod(exe_path, 0o755)
        print("✅ Made executable file executable")

    # Create documentation files
    readme_content = """# DeepSeek OCR 客户端 v2.0 - Linux 可执行版本

## 使用说明

1. **运行应用**：
   ```bash
   chmod +x DeepSeek-OCR-v2
   ./DeepSeek-OCR-v2
   ```

2. **功能介绍**：
   - 🖼️ **图像 OCR**: 支持剪贴板图像粘贴和智能文本识别
   - 📄 **PDF 处理**: 批量文件上传和页面范围选择
   - 🔧 **LaTeX 转换**: 自动将识别的文本转换为 LaTeX 格式
   - 📥 **结果下载**: 处理完成后自动下载结果文件

3. **系统要求**：
   - Linux 发行版 (Ubuntu 18.04+, Fedora 30+, Arch Linux 等)
   - Python 3.8+ 兼容的运行时库
   - X11 图形环境
   - 网络连接（用于与 OCR 服务器通信）

4. **依赖项说明**：
   - 此可执行文件已包含所有 Python 依赖
   - 仍需要系统的图形库支持：
     ```bash
     # Ubuntu/Debian:
     sudo apt-get install libxcb-xinerama0 libgl1-mesa-glx

     # Fedora/RHEL:
     sudo dnf install libXinerama mesa-libGL

     # Arch:
     sudo pacman -S libxinerama mesa
     ```

5. **故障排除**：
   - 如果遇到图形界面错误，请安装上述系统依赖
   - 确保有网络连接访问 OCR 服务器
   - 检查防火墙设置

6. **技术支持**：
   - 如有问题，请检查网络连接和服务器状态
   - 详细使用说明请参考项目文档

---
构建时间: {build_time}
版本: v2.0
"""

    from datetime import datetime
    readme_path = package_dir / "README-Linux.txt"
    readme_path.write_text(readme_content.format(build_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")), encoding='utf-8')
    print("✅ Created README-Linux.txt")

    # Create shell script for easy running
    shell_content = """#!/bin/bash
# DeepSeek OCR v2.0 Launcher Script

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Run the executable
cd "$SCRIPT_DIR"
./DeepSeek-OCR-v2

# Keep terminal open if there's an error
if [ $? -ne 0 ]; then
    echo "Application encountered an error."
    echo "Press Enter to exit..."
    read
fi
"""

    shell_path = package_dir / "run_app.sh"
    shell_path.write_text(shell_content, encoding='utf-8')
    os.chmod(shell_path, 0o755)
    print("✅ Created run_app.sh")

    print(f"\n📦 Portable package created: {package_dir}")
    return True

def create_appimage():
    """Create an AppImage package (optional)."""
    print("\nCreating AppImage package...")

    # Check if appimagetool is available
    try:
        subprocess.run(["appimagetool", "--version"],
                     capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  AppImageTool not found. Skipping AppImage creation.")
        print("   Install with: wget https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage")
        print("   chmod +x appimagetool-x86_64.AppImage")
        return False

    # Create AppImage directory structure
    appdir = Path("DeepSeek-OCR-v2.AppDir")
    if appdir.exists():
        shutil.rmtree(appdir)

    appdir.mkdir(exist_ok=True)

    # Copy executable
    dist_dir = Path("dist")
    exe_files = list(dist_dir.glob("DeepSeek-OCR-v2"))
    if exe_files:
        shutil.copy2(exe_files[0], appdir / "AppRun")
        os.chmod(appdir / "AppRun", 0o755)

    # Create desktop file
    desktop_content = """[Desktop Entry]
Type=Application
Name=DeepSeek OCR
Comment=OCR and LaTeX Converter
Exec=AppRun
Icon=deepseek-ocr
Categories=Office;Utility;
"""
    (appdir / "deepseek-ocr.desktop").write_text(desktop_content)

    # Copy icon if exists
    icon_path = Path("..") / ICON_FILE
    if icon_path.exists():
        shutil.copy2(icon_path, appdir / "deepseek-ocr.png")
    else:
        print("⚠️  No icon found for AppImage")

    # Create AppRun symlink
    if (appdir / "AppRun").exists():
        (appdir / "AppRun").unlink()
    (appdir / "AppRun").symlink_to("DeepSeek-OCR-v2")

    print("✅ AppImage directory structure created")
    return True

def main():
    """Main build process."""
    print("=" * 60)
    print("DeepSeek OCR v2.0 - Linux Build Script")
    print("=" * 60)

    # Check system requirements
    if not check_system_requirements():
        return 1

    # Check current directory
    main_script_path = os.path.join("..", MAIN_SCRIPT)
    if not os.path.exists(main_script_path):
        print(f"❌ Error: {MAIN_SCRIPT} not found in parent directory")
        print("Please run this script from the build/linux/ directory")
        print("Or run from project root using: python build/linux/build_linux_app.py")
        return 1

    # Check requirements
    if not check_requirements():
        return 1

    # Install/check system dependencies
    if not install_system_dependencies():
        print("\n⚠️  Some system dependencies may be missing.")
        print("   The build may fail without them.")
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            return 1

    # Create icon if needed
    create_icon_if_needed()

    # Build executable
    if not build_executable():
        return 1

    # Create portable package
    if not create_portable_package():
        return 1

    # Try to create AppImage
    create_appimage()

    print("\n" + "=" * 60)
    print("🎉 Build completed successfully!")
    print("=" * 60)
    print("📁 Output directory: DeepSeek-OCR-v2-Linux/")
    print("🚀 You can now distribute the portable package to Linux users")
    print("\nTo test the executable:")
    print("1. Navigate to DeepSeek-OCR-v2-Linux/")
    print("2. Run: ./DeepSeek-OCR-v2")
    print("3. Or run: ./run_app.sh")

    return 0

if __name__ == "__main__":
    sys.exit(main())