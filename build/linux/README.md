# Linux Build Scripts

Linux 平台构建脚本目录。现在支持完整的 Linux 构建流程！

## 📁 文件说明

### 构建脚本

- **`build_linux.sh`** - Shell 脚本（推荐使用）
  - 自动安装系统依赖
  - 支持 Debian/Ubuntu, Fedora/RHEL, Arch Linux
  - 完整的构建流程

- **`build_linux_app.py`** - Python 构建脚本
  - 跨发行版兼容
  - AppImage 支持（可选）
  - 详细的错误诊断

- **`build_deb.py`** - DEB 包构建脚本
  - 创建 Debian/Ubuntu 安装包
  - 系统集成（应用菜单、图标）
  - 自动依赖处理

### 文档

- **`BUILD_INSTRUCTIONS.md`** - 详细的 Linux 构建指南
  - 完整的构建流程
  - 故障排除指南
  - 性能优化建议
  - 分发指南

## 🚀 快速开始

### 方法一：使用通用构建脚本（推荐）
```bash
# 从项目根目录
python build.py
```

### 方法二：使用 Linux 专用脚本
```bash
# 推荐：使用 Shell 脚本
build/linux/build_linux.sh

# 或使用 Python 脚本
python build/linux/build_linux_app.py
```

### 方法三：创建 DEB 包
```bash
# 先构建可执行文件
python build/linux/build_linux_app.py

# 然后创建 DEB 包
python build/linux/build_deb.py
```

## 🔧 支持的功能

### ✅ 已实现
- ✅ 可执行文件构建（单一文件）
- ✅ 系统依赖自动检测和安装
- ✅ 多发行版支持（Ubuntu, Fedora, Arch, 等）
- ✅ DEB 包构建
- ✅ AppImage 支持（可选）
- ✅ 便携式包生成
- ✅ 桌面集成（.desktop 文件）
- ✅ 图标支持

### 🚧 开发中
- 🔄 RPM 包构建（Fedora/CentOS）
- 🔄 AUR 包构建（Arch Linux）
- 🔄 Snap 包构建
- 🔄 Flatpak 支持

### 📋 计划功能
- 📝 自动化测试
- 📝 CI/CD 集成
- 📝 更多包格式支持

## 🖥️ 支持的发行版

- **Ubuntu**: 18.04 LTS 及以上
- **Debian**: 10 及以上
- **Fedora**: 30 及以上
- **Arch Linux**: 最新版本
- **openSUSE**: Leap 15.3 及以上
- **Linux Mint**: 19.x 及以上
- **其他发行版**: 基本兼容

## 📦 输出格式

### 标准构建
```
DeepSeek-OCR-v2-Linux/
├── DeepSeek-OCR-v2          # 可执行文件
├── run_app.sh               # 启动脚本
└── README-Linux.txt         # 使用说明
```

### DEB 包
```
deepseek-ocr_2.0_amd64.deb   # Debian/Ubuntu 安装包
```

### AppImage
```
DeepSeek-OCR-v2.AppImage     # 通用 Linux 应用
```

## 🔧 系统要求

### 构建环境
- Python 3.8+
- tkinter 开发包
- 图形库（X11, xcb, xinerama）
- 构建工具（gcc, make）

### 运行环境
- 现代图形 Linux 发行版
- X11 或 Wayland 图形环境
- 网络连接（用于 OCR 服务器）

## 📝 贡献

欢迎为 Linux 构建脚本贡献代码！

### 贡献方式
1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 测试多发行版兼容性
5. 创建 Pull Request

### 测试指南
- 在多个发行版上测试
- 验证系统依赖安装
- 测试 GUI 功能
- 检查包安装和卸载

---

**提示**: 首次构建可能需要安装额外的系统依赖，脚本会提示您安装。