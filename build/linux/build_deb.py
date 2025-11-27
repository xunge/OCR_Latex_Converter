#!/usr/bin/env python3
"""
Build script for creating DEB package for DeepSeek OCR on Debian/Ubuntu systems.
"""
import os
import sys
import subprocess
import shutil
import stat
from pathlib import Path
from datetime import datetime

# Package information
PACKAGE_NAME = "deepseek-ocr"
PACKAGE_VERSION = "2.0"
PACKAGE_MAINTAINER = "DeepSeek OCR Team <support@deepseek.com>"
PACKAGE_DESCRIPTION = "OCR and LaTeX Converter - Desktop application for text recognition and LaTeX conversion"
PACKAGE_ARCHITECTURE = "amd64"
PACKAGE_SECTION = "utils"
PACKAGE_PRIORITY = "optional"

# Build directories
BUILD_DIR = Path("deb_build")
DEBIAN_DIR = BUILD_DIR / "DEBIAN"
USR_BIN_DIR = BUILD_DIR / "usr" / "bin"
USR_SHARE_APP_DIR = BUILD_DIR / "usr" / "share" / "applications"
USR_SHARE_ICON_DIR = BUILD_DIR / "usr" / "share" / "icons" / "hicolor" / "256x256" / "apps"

def check_dependencies():
    """Check if required dependencies are installed."""
    print("Checking DEB build dependencies...")

    required_commands = ["dpkg-deb", "fakeroot"]
    missing_commands = []

    for cmd in required_commands:
        try:
            subprocess.run([cmd, "--help"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            missing_commands.append(cmd)

    if missing_commands:
        print(f"Missing required commands: {', '.join(missing_commands)}")
        print("Install with:")
        print("  sudo apt-get install dpkg-dev fakeroot")
        return False

    return True

def clean_build():
    """Clean previous build artifacts."""
    print("Cleaning previous build...")
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    print("✅ Build directory cleaned")

def create_directory_structure():
    """Create the DEB package directory structure."""
    print("Creating DEB directory structure...")

    # Create all necessary directories
    BUILD_DIR.mkdir(exist_ok=True)
    DEBIAN_DIR.mkdir(exist_ok=True)
    USR_BIN_DIR.mkdir(parents=True, exist_ok=True)
    USR_SHARE_APP_DIR.mkdir(parents=True, exist_ok=True)
    USR_SHARE_ICON_DIR.mkdir(parents=True, exist_ok=True)

    print("✅ Directory structure created")

def create_control_file():
    """Create the DEB control file."""
    print("Creating DEB control file...")

    # Calculate installed size (rough estimation)
    estimated_size = 15  # MB

    control_content = f"""Package: {PACKAGE_NAME}
Version: {PACKAGE_VERSION}
Architecture: {PACKAGE_ARCHITECTURE}
Maintainer: {PACKAGE_MAINTAINER}
Depends: python3 (>= 3.8), python3-tk, libxcb-xinerama0, libgl1-mesa-glx
Section: {PACKAGE_SECTION}
Priority: {PACKAGE_PRIORITY}
Description: {PACKAGE_DESCRIPTION}
 DeepSeek OCR is a powerful desktop application for optical character
 recognition (OCR) and LaTeX conversion. It supports image processing
 from clipboard and PDF document processing with automatic text
 recognition and mathematical formula conversion.
 .
 Features:
  • Image OCR with clipboard support
  • PDF batch processing
  • LaTeX formula conversion
  • User-friendly GUI interface
Installed-Size: {estimated_size}
"""

    (DEBIAN_DIR / "control").write_text(control_content)
    print("✅ Control file created")

def create_postinst_script():
    """Create post-installation script."""
    print("Creating post-installation script...")

    postinst_content = """#!/bin/bash
set -e

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database -q /usr/share/applications || true
fi

# Update icon cache if available
if command -v gtk-update-icon-cache &> /dev/null; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi

echo "DeepSeek OCR v2.0 has been installed successfully!"
echo "You can run it from the applications menu or by typing 'deepseek-ocr' in terminal."
"""

    (DEBIAN_DIR / "postinst").write_text(postinst_content)
    os.chmod(DEBIAN_DIR / "postinst", 0o755)
    print("✅ Post-installation script created")

def create_prerm_script():
    """Create pre-removal script."""
    print("Creating pre-removal script...")

    prerm_content = """#!/bin/bash
set -e

echo "Removing DeepSeek OCR v2.0..."
"""

    (DEBIAN_DIR / "prerm").write_text(prerm_content)
    os.chmod(DEBIAN_DIR / "prerm", 0o755)
    print("✅ Pre-removal script created")

def copy_executable():
    """Copy the built executable to the package."""
    print("Copying executable to package...")

    # Look for the built executable
    executable_path = Path("../dist/DeepSeek-OCR-v2")
    if not executable_path.exists():
        print("❌ Error: Executable not found")
        print("Please run the main build script first: python build_linux_app.py")
        return False

    # Copy executable
    target_path = USR_BIN_DIR / "deepseek-ocr"
    shutil.copy2(executable_path, target_path)
    os.chmod(target_path, 0o755)
    print(f"✅ Executable copied to {target_path}")

    return True

def create_desktop_file():
    """Create the .desktop file for applications menu."""
    print("Creating desktop file...")

    desktop_content = """[Desktop Entry]
Version=2.0
Type=Application
Name=DeepSeek OCR
Comment=OCR and LaTeX Converter
Comment[zh_CN]=OCR和LaTeX转换器
GenericName=OCR Tool
GenericName[zh_CN]=OCR工具
Exec=deepseek-ocr
Icon=deepseek-ocr
Terminal=false
StartupNotify=true
Categories=Office;Utility;TextTools;
Keywords=OCR;Text Recognition;LaTeX;PDF;Image;
Keywords[zh_CN]=OCR;文字识别;LaTeX;PDF;图像;
"""

    (USR_SHARE_APP_DIR / "deepseek-ocr.desktop").write_text(desktop_content)
    print("✅ Desktop file created")

def copy_icon():
    """Copy application icon."""
    print("Copying application icon...")

    # Look for icon file
    icon_sources = [
        Path("../icon.png"),
        Path("../icon.ico"),
        Path("../../assets/icon.png"),
    ]

    icon_copied = False
    for icon_path in icon_sources:
        if icon_path.exists():
            # Convert/copy icon to PNG if needed
            if icon_path.suffix.lower() in ['.png']:
                shutil.copy2(icon_path, USR_SHARE_ICON_DIR / "deepseek-ocr.png")
                icon_copied = True
                break
            elif icon_path.suffix.lower() in ['.ico', '.jpg', '.jpeg']:
                # Would need conversion, skip for now
                print(f"⚠️  Icon found ({icon_path}) but needs conversion to PNG")
                break

    if not icon_copied:
        print("⚠️  No suitable icon found. Creating a simple placeholder...")
        # Create a simple placeholder icon (this would be better with proper image creation)
        placeholder_content = """# Placeholder icon file
# In a real build, this should be replaced with an actual PNG icon
# You can create one with:
# convert -size 256x256 xc:transparent -fill blue -draw "circle 128,128 128,64" icon.png
"""
        (USR_SHARE_ICON_DIR / "deepseek-ocr.png").write_text(placeholder_content)

    print("✅ Icon file processed")

def create_debian_changelog():
    """Create changelog file."""
    print("Creating changelog...")

    changelog_content = f"""deepseek-ocr ({PACKAGE_VERSION}) unstable; urgency=medium

  * Initial release for DeepSeek OCR v2.0
  * Image OCR with clipboard support
  * PDF batch processing with page range selection
  * LaTeX formula conversion
  * Cross-platform GUI application
  * Server-based OCR processing

 -- {PACKAGE_MAINTAINER}  {datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')}
"""

    (DEBIAN_DIR / "changelog").write_text(changelog_content)
    print("✅ Changelog created")

def build_package():
    """Build the DEB package."""
    print("Building DEB package...")

    # Calculate installed size
    total_size = 0
    for root, dirs, files in os.walk(BUILD_DIR):
        for file in files:
            file_path = Path(root) / file
            if file_path.is_file():
                total_size += file_path.stat().st_size

    installed_size_kb = total_size // 1024

    # Update control file with correct size
    control_path = DEBIAN_DIR / "control"
    control_content = control_path.read_text()
    control_content = control_content.replace(
        f"Installed-Size: {int(control_content.split('Installed-Size:')[1].split()[0])}",
        f"Installed-Size: {installed_size_kb}"
    )
    control_path.write_text(control_content)

    # Build the package
    package_filename = f"{PACKAGE_NAME}_{PACKAGE_VERSION}_{PACKAGE_ARCHITECTURE}.deb"

    try:
        subprocess.run([
            "fakeroot", "dpkg-deb", "--build", str(BUILD_DIR), package_filename
        ], check=True)
        print(f"✅ DEB package created: {package_filename}")
        return True

    except subprocess.CalledProcessError as e:
        print(f"❌ Error building DEB package: {e}")
        return False

def main():
    """Main build process."""
    print("=" * 60)
    print("DeepSeek OCR v2.0 - DEB Package Build Script")
    print("=" * 60)

    # Check if running on compatible system
    if not os.path.exists('/etc/debian_version'):
        print("⚠️  Warning: This script is designed for Debian/Ubuntu systems")
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            return 1

    # Check dependencies
    if not check_dependencies():
        return 1

    # Check if executable exists
    if not Path("../dist/DeepSeek-OCR-v2").exists():
        print("❌ Error: Executable not found")
        print("Please run the main build script first:")
        print("  python build_linux_app.py")
        print("  or ./build_linux.sh")
        return 1

    # Build process
    try:
        clean_build()
        create_directory_structure()
        create_control_file()
        create_postinst_script()
        create_prerm_script()
        create_debian_changelog()

        if not copy_executable():
            return 1

        create_desktop_file()
        copy_icon()

        if not build_package():
            return 1

        print("\n" + "=" * 60)
        print("🎉 DEB package build completed successfully!")
        print("=" * 60)
        print(f"📦 Package created: {PACKAGE_NAME}_{PACKAGE_VERSION}_{PACKAGE_ARCHITECTURE}.deb")
        print("\nTo install the package:")
        print(f"  sudo dpkg -i {PACKAGE_NAME}_{PACKAGE_VERSION}_{PACKAGE_ARCHITECTURE}.deb")
        print("  sudo apt-get install -f  # If there are dependency issues")
        print("\nTo uninstall:")
        print("  sudo dpkg -r deepseek-ocr")

        return 0

    except Exception as e:
        print(f"❌ Build failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())