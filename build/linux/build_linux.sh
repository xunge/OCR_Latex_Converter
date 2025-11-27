#!/bin/bash
# DeepSeek OCR v2.0 - Linux Build Script
# This script builds the GUI application into a Linux executable

set -e  # Exit on any error

echo "=========================================="
echo "DeepSeek OCR v2.0 - Linux Build Script"
echo "=========================================="
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Please install Python 3.8+ from your distribution's package manager"
    echo "Example: sudo apt-get install python3 python3-pip (Ubuntu/Debian)"
    exit 1
fi

echo "Python version:"
python3 --version
echo

# Check if we're in the correct directory
if [ ! -f "../app.py" ]; then
    echo "Error: app.py not found in parent directory"
    echo "Please run this script from the build/linux/ directory"
    echo "Or run from project root using: build/linux/build_linux.sh"
    exit 1
fi

if [ ! -f "../requirements-app.txt" ]; then
    echo "Error: requirements-app.txt not found in parent directory"
    echo "Please ensure the requirements file exists"
    exit 1
fi

# Install Python dependencies
echo "Installing/updating Python dependencies..."
pip3 install -r ../requirements-app.txt
if [ $? -ne 0 ]; then
    echo "Error: Failed to install Python dependencies"
    exit 1
fi

echo
echo "Python dependencies installed successfully!"
echo

# Install system dependencies based on distribution
echo "Checking system dependencies..."

if [ -f /etc/debian_version ]; then
    echo "Detected Debian/Ubuntu-based system"
    echo "Checking for required system packages..."

    packages="python3-tk libxcb-xinerama0 libgl1-mesa-glx"
    missing_packages=""

    for package in $packages; do
        if ! dpkg -l | grep -q "^ii.*$package "; then
            missing_packages="$missing_packages $package"
        fi
    done

    if [ -n "$missing_packages" ]; then
        echo "Missing system packages:$missing_packages"
        echo "Installing them now..."
        sudo apt-get update
        sudo apt-get install -y $missing_packages
        if [ $? -ne 0 ]; then
            echo "Warning: Failed to install some system packages"
            echo "You may need to install them manually"
        fi
    else
        echo "All required system packages are installed"
    fi

elif [ -f /etc/redhat-release ]; then
    echo "Detected Fedora/RHEL-based system"
    packages="python3-tkinter libXinerama mesa-libGL"
    echo "Please ensure these packages are installed: $packages"
    echo "Install with: sudo dnf install $packages"

elif [ -f /etc/arch-release ]; then
    echo "Detected Arch-based system"
    packages="tk libxinerama mesa"
    echo "Please ensure these packages are installed: $packages"
    echo "Install with: sudo pacman -S $packages"

else
    echo "Could not detect Linux distribution"
    echo "Please ensure you have the following installed:"
    echo "- Python 3.8+ with tkinter support"
    echo "- Required graphics libraries (X11, xcb, xinerama)"
fi

echo

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf dist build DeepSeek-OCR-v2-Linux *.spec
echo "Previous builds cleaned."
echo

# Run the Python build script
echo "Building executable..."
python3 build_linux_app.py
if [ $? -ne 0 ]; then
    echo "Error: Build failed"
    exit 1
fi

echo
echo "=========================================="
echo "Build completed successfully!"
echo "=========================================="
echo
echo "Your Linux executable has been created in:"
echo "  DeepSeek-OCR-v2-Linux/DeepSeek-OCR-v2"
echo
echo "To test the application:"
echo "  1. Navigate to DeepSeek-OCR-v2-Linux folder"
echo "  2. Run: ./DeepSeek-OCR-v2"
echo "  3. Or run: ./run_app.sh"
echo
echo "The portable package can now be distributed to Linux users."
echo

# Make the executable file executable (in case it's not)
if [ -f "DeepSeek-OCR-v2-Linux/DeepSeek-OCR-v2" ]; then
    chmod +x DeepSeek-OCR-v2-Linux/DeepSeek-OCR-v2
    echo "Made executable file executable"
fi

# Make the run script executable
if [ -f "DeepSeek-OCR-v2-Linux/run_app.sh" ]; then
    chmod +x DeepSeek-OCR-v2-Linux/run_app.sh
    echo "Made run script executable"
fi

echo "Build process completed successfully!"