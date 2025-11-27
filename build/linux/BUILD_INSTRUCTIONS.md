# DeepSeek OCR v2.0 - Linux 构建指南

本指南详细说明如何将 DeepSeek OCR 应用程序打包成 Linux 可执行文件和分发包。

## 📋 系统要求

### 开发环境要求
- **操作系统**: Linux (Ubuntu 18.04+, Fedora 30+, Arch Linux, Debian 10+)
- **Python**: 3.8 或更高版本
- **内存**: 至少 2GB RAM
- **磁盘空间**: 至少 1GB 可用空间

### 运行环境要求（最终用户）
- **操作系统**: 任何现代 Linux 发行版
- **图形环境**: X11 或 Wayland
- **Python 3.8+ 运行时库**（已包含在可执行文件中）

## 🚀 快速开始

### 方法一：使用通用构建脚本（推荐）

```bash
# 从项目根目录运行
python build.py
```

### 方法二：使用 Linux 专用脚本

```bash
# 使用 Shell 脚本（推荐）
build/linux/build_linux.sh

# 或使用 Python 脚本
python build/linux/build_linux_app.py
```

### 方法三：手动构建

```bash
# 安装依赖
pip install -r requirements-app.txt

# 使用 PyInstaller 构建
pyinstaller --name="DeepSeek-OCR-v2" --onefile --windowed --clean app.py
```

## 🔧 构建选项

### 标准构建（可执行文件）
- **输出**: 单一可执行文件
- **大小**: 约 50-80 MB
- **优势**: 简单分发，无需安装依赖

### DEB 包构建（Debian/Ubuntu）
- **输出**: `.deb` 安装包
- **优势**: 集成到系统应用菜单，自动处理依赖
- **适用**: Debian, Ubuntu, Linux Mint 等

```bash
# 先构建可执行文件，然后创建 DEB 包
python build/linux/build_linux_app.py
python build/linux/build_deb.py
```

### AppImage 构建（通用 Linux）
- **输出**: `.AppImage` 便携文件
- **优势**: 在任何 Linux 发行版上运行
- **依赖**: 需要安装 AppImageTool

## 📦 详细构建流程

### 1. 环境准备

#### 安装 Python 依赖
```bash
pip3 install -r requirements-app.txt
```

#### 安装系统依赖（根据发行版）

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install python3-tk libxcb-xinerama0 libgl1-mesa-glx
```

**Fedora/RHEL:**
```bash
sudo dnf install python3-tkinter libXinerama mesa-libGL
```

**Arch Linux:**
```bash
sudo pacman -S tk libxinerama mesa
```

**openSUSE:**
```bash
sudo zypper install python3-tk libXinerama Mesa-libGL1
```

### 2. 构建可执行文件

```bash
cd build/linux
python3 build_linux_app.py
```

构建完成后，会生成：
- `DeepSeek-OCR-v2-Linux/` 目录
- `DeepSeek-OCR-v2` 可执行文件
- `run_app.sh` 启动脚本
- `README-Linux.txt` 使用说明

### 3. 可选：创建 DEB 包

```bash
python3 build_deb.py
```

生成的 DEB 包：
- `deepseek-ocr_2.0_amd64.deb`
- 可直接使用 `dpkg -i` 安装

### 4. 可选：创建 AppImage

首先安装 AppImageTool：
```bash
wget https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x appimagetool-x86_64.AppImage
```

然后构建脚本会自动创建 AppImage（如果工具可用）。

## 🔧 自定义配置

### 修改应用信息

编辑 `build_linux_app.py` 中的配置：

```python
APP_NAME = "DeepSeek-OCR"
APP_VERSION = "2.0"
MAIN_SCRIPT = "app.py"
ICON_FILE = "icon.png"
```

### 自定义 PyInstaller 选项

修改 `PYINSTALLER_OPTIONS` 列表：

```python
PYINSTALLER_OPTIONS = [
    "--name=DeepSeek-OCR-v2",
    "--onefile",
    "--windowed",
    "--clean",
    # 添加数据文件
    "--add-data=../README.md:.",
    # 添加隐藏导入
    "--hidden-import=tkinter",
    # 排除模块
    "--exclude-module=matplotlib",
]
```

### 添加自定义图标

1. 准备 PNG 格式图标文件（建议 256x256）
2. 命名为 `icon.png` 放在项目根目录
3. 重新运行构建脚本

## 🐛 故障排除

### 常见问题及解决方案

#### 1. tkinter 导入错误
```bash
# Ubuntu/Debian
sudo apt-get install python3-tk

# Fedora
sudo dnf install python3-tkinter

# Arch
sudo pacman -S tk
```

#### 2. 图形界面显示问题
```bash
# Ubuntu/Debian
sudo apt-get install libxcb-xinerama0 libgl1-mesa-glx

# Fedora
sudo dnf install libXinerama mesa-libGL

# Arch
sudo pacman -S libxinerama mesa
```

#### 3. 权限问题
```bash
# 确保可执行文件有执行权限
chmod +x DeepSeek-OCR-v2-Linux/DeepSeek-OCR-v2
chmod +x DeepSeek-OCR-v2-Linux/run_app.sh
```

#### 4. 构建失败：内存不足
```bash
# 增加交换空间或关闭其他应用
# 或者使用 --onedir 模式减少内存使用
pyinstaller --onedir --windowed app.py
```

#### 5. PyInstaller 找不到模块
```bash
# 手动添加隐藏导入
--hidden-import=module_name
```

### 调试构建问题

1. **启用详细输出**：
```bash
pyinstaller --log-level DEBUG [其他选项] app.py
```

2. **检查导入错误**：
```bash
python -c "import tkinter; print('tkinter OK')"
python -c "import PIL; print('PIL OK')"
python -c "import requests; print('requests OK')"
```

3. **测试运行环境**：
```bash
python3 ../app.py
```

## 📊 性能优化

### 减小文件大小

1. **排除不必要模块**：
```python
--exclude-module=matplotlib
--exclude-module=numpy
--exclude-module=scipy
--exclude-module=pandas
```

2. **使用 UPX 压缩**：
```bash
pip install upx
pyinstaller --upx-dir=/path/to/upx ...
```

3. **使用 --onedir 模式**：
```bash
pyinstaller --onedir --windowed app.py
```

### 提高启动速度

1. **使用 --onedir 模式**：减少启动时的解压时间
2. **延迟导入**：只在需要时导入模块
3. **优化导入**：移除不必要的导入

## 📋 分发指南

### 可执行文件分发

```bash
# 打包
tar -czf deepseek-ocr-v2-linux.tar.gz DeepSeek-OCR-v2-Linux/

# 分发说明
1. 解压：tar -xzf deepseek-ocr-v2-linux.tar.gz
2. 运行：cd DeepSeek-OCR-v2-Linux && ./DeepSeek-OCR-v2
```

### DEB 包分发

```bash
# 安装
sudo dpkg -i deepseek-ocr_2.0_amd64.deb

# 修复依赖问题（如果有）
sudo apt-get install -f

# 卸载
sudo dpkg -r deepseek-ocr
```

### AppImage 分发

```bash
# 使其可执行
chmod +x DeepSeek-OCR-v2.AppImage

# 运行
./DeepSeek-OCR-v2.AppImage
```

## 🔍 测试指南

### 本地测试

1. **功能测试**：
   - 图像粘贴功能
   - PDF 文件处理
   - LaTeX 转换
   - 文件下载

2. **兼容性测试**：
   - 不同桌面环境（GNOME, KDE, XFCE）
   - 不同发行版
   - 不同 Python 版本

3. **性能测试**：
   - 启动时间
   - 内存使用
   - 处理速度

### 自动化测试

```bash
# 创建测试脚本
#!/bin/bash
echo "Testing DeepSeek OCR..."
./DeepSeek-OCR-v2 --version  # 如果支持版本检查
./run_app.sh &               # 启动应用
```

## 📞 技术支持

### 获取帮助

1. **查看日志**：
```bash
./DeepSeek-OCR-v2 2>&1 | tee debug.log
```

2. **检查系统信息**：
```bash
uname -a
python3 --version
ldd DeepSeek-OCR-v2  # 检查库依赖
```

3. **报告问题**：
- 操作系统和版本
- 错误消息
- 重现步骤
- 系统库信息

### 社区支持

- GitHub Issues
- 项目文档
- 用户论坛

---

**注意**: 本指南基于 PyInstaller 5.0+ 和 Python 3.8+。如果使用不同版本，某些步骤可能需要调整。