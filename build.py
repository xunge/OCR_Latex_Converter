#!/usr/bin/env python3
"""
Universal build script for DeepSeek OCR v2.0
Detects the current platform and runs the appropriate build script.
"""
import os
import sys
import subprocess
import platform

def detect_platform():
    """Detect the current platform."""
    system = platform.system().lower()
    if system == 'windows':
        return 'windows'
    elif system == 'darwin':
        return 'mac'
    elif system in ['linux', 'freebsd', 'openbsd']:
        return 'linux'
    else:
        return 'unknown'

def run_build_script(platform_name):
    """Run the appropriate build script for the detected platform."""
    if platform_name == 'windows':
        # Check if we're on Windows and can run .bat files
        script_path = os.path.join('build', 'windows', 'build_windows.bat')
        if os.path.exists(script_path):
            print("Running Windows build script...")
            try:
                subprocess.run([script_path], check=True)
                return True
            except subprocess.CalledProcessError as e:
                print(f"Windows build script failed: {e}")
                return False
            except FileNotFoundError:
                print("Windows batch script not found or cannot be executed")
                return False
        else:
            print(f"Windows build script not found: {script_path}")
            return False

    elif platform_name == 'mac':
        script_path = os.path.join('build', 'mac', 'build_mac_app.py')
        if os.path.exists(script_path):
            print("Running macOS build script...")
            try:
                subprocess.run([sys.executable, script_path], check=True)
                return True
            except subprocess.CalledProcessError as e:
                print(f"macOS build script failed: {e}")
                return False
            except FileNotFoundError:
                print("macOS build script not found")
                return False
        else:
            print(f"macOS build script not found: {script_path}")
            return False

    elif platform_name == 'linux':
        # Try shell script first, then Python script
        script_path = os.path.join('build', 'linux', 'build_linux.sh')
        if os.path.exists(script_path):
            print("Running Linux build script...")
            try:
                subprocess.run([script_path], check=True)
                return True
            except subprocess.CalledProcessError as e:
                print(f"Linux build script failed: {e}")
                return False
            except FileNotFoundError:
                print("Linux build script not found or cannot be executed")
                return False
        else:
            # Fallback to Python script
            python_script_path = os.path.join('build', 'linux', 'build_linux_app.py')
            if os.path.exists(python_script_path):
                print("Running Linux Python build script...")
                try:
                    subprocess.run([sys.executable, python_script_path], check=True)
                    return True
                except subprocess.CalledProcessError as e:
                    print(f"Linux Python build script failed: {e}")
                    return False
                except FileNotFoundError:
                    print("Linux Python build script not found")
                    return False
            else:
                print("Linux build scripts not found")
                print(f"  Expected: {script_path} or {python_script_path}")
                return False

    else:
        print(f"Unsupported platform: {platform_name}")
        return False

def main():
    """Main build process."""
    print("=" * 60)
    print("DeepSeek OCR v2.0 - Universal Build Script")
    print("=" * 60)

    # Detect platform
    platform_name = detect_platform()
    print(f"Detected platform: {platform_name}")

    if platform_name == 'unknown':
        print("❌ Unable to detect your platform")
        print("Supported platforms: Windows, macOS, Linux")
        return 1

    # Check if we're in the correct directory
    if not os.path.exists('app.py'):
        print("❌ Error: app.py not found in current directory")
        print("Please run this script from the project root directory")
        return 1

    if not os.path.exists('build'):
        print("❌ Error: build directory not found")
        print("Please ensure the build directory exists")
        return 1

    # Run the appropriate build script
    print(f"\n🚀 Starting {platform_name} build...")
    success = run_build_script(platform_name)

    if success:
        print("\n" + "=" * 60)
        print("🎉 Build completed successfully!")
        print("=" * 60)
        print("Check the output directory for your executable.")
        return 0
    else:
        print("\n" + "=" * 60)
        print("❌ Build failed!")
        print("=" * 60)
        print("Please check the error messages above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())