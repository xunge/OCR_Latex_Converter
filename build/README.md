# Build Scripts Directory

这个目录包含了用于构建和打包 DeepSeek OCR v2.0 应用程序的所有脚本和工具。

## 📁 目录结构

```
build/
├── README.md                 # 本文件 - 构建脚本说明
├── windows/                  # Windows 平台构建脚本
│   ├── build_windows.exe.py  # 完整的 Python 构建脚本
│   ├── build_windows.bat     # Windows 批处理构建脚本（完整版）
│   ├── quick_build.bat       # 快速构建脚本
│   └── BUILD_INSTRUCTIONS.md # 详细的 Windows 构建指南
├── mac/                      # macOS 平台构建脚本
│   └── build_mac_app.py      # macOS 应用构建脚本
└── linux/                    # Linux 平台构建脚本（待开发）
    └── README.md             # Linux 构建说明（占位符）
```

## 🚀 快速开始

### Windows 用户

从项目根目录运行：
```bash
# 完整构建（推荐）
build\windows\build_windows.bat

# 或快速构建
build\windows\quick_build.bat
```

### macOS 用户

```bash
python build/mac/build_mac_app.py
```

## 📋 各平台说明

### Windows 平台 (`windows/`)

- **`build_windows.exe.py`** - 完整的 Python 构建脚本
  - 创建单一可执行文件
  - 自动处理依赖和数据文件
  - 生成便携式包

- **`build_windows.bat`** - Windows 批处理脚本
  - 自动安装依赖
  - 清理之前的构建
  - 用户友好的错误提示

- **`quick_build.bat`** - 快速构建
  - 基本的 PyInstaller 构建
  - 适合快速测试和开发

- **`BUILD_INSTRUCTIONS.md`** - 详细构建指南
  - 系统要求
  - 故障排除
  - 配置选项

### macOS 平台 (`mac/`)

- **`build_mac_app.py`** - macOS 应用构建脚本
  - 创建 .app 应用包
  - 代码签名支持
  - macOS 特定的优化

### Linux 平台 (`linux/`)

- **`build_linux.sh`** - Shell 构建脚本（推荐）
  - 自动检测 Linux 发行版
  - 安装系统依赖
  - 完整构建流程

- **`build_linux_app.py`** - Python 构建脚本
  - 跨发行版兼容
  - AppImage 支持（可选）
  - 详细错误诊断

- **`build_deb.py`** - DEB 包构建脚本
  - 创建 Debian/Ubuntu 安装包
  - 系统集成功能
  - 依赖管理

- **`BUILD_INSTRUCTIONS.md`** - 详细 Linux 构建指南
  - 多发行版支持说明
  - 故障排除指南
  - 性能优化建议

## 🔧 构建要求

### 通用要求

- Python 3.8+
- 项目依赖（见 `requirements-app.txt`）

### 平台特定要求

**Windows:**
- Windows 10 或更高版本
- Visual C++ Redistributable

**macOS:**
- macOS 10.14 或更高版本
- Xcode Command Line Tools

**Linux:**
- 现代 Linux 发行版
- 基本构建工具

## 📦 输出文件

构建完成后，会生成以下文件：

```
DeepSeek-OCR-v2-[Platform]/          # 平台特定的输出目录
├── DeepSeek-OCR-v2.exe              # Windows 可执行文件
├── DeepSeek-OCR.app                 # macOS 应用包
├── README-[Platform].txt            # 平台特定的使用说明
└── run_app.[ext]                    # 便捷启动脚本
```

## 🛠 开发和自定义

### 添加新平台支持

1. 在对应平台目录创建构建脚本
2. 更新本 README 文件
3. 测试构建流程

### 修改构建选项

编辑对应平台的构建脚本：
- 修改 `PYINSTALLER_OPTIONS`
- 添加/移除依赖
- 调整输出设置

### 自定义图标

将图标文件放在项目根目录：
- Windows: `icon.ico`
- macOS: `icon.icns`
- Linux: `icon.png`

## 🐛 故障排除

### 常见问题

1. **权限错误**: 确保有写入权限
2. **依赖缺失**: 运行 `pip install -r requirements-app.txt`
3. **路径错误**: 确保从正确目录运行脚本

### 获取帮助

- 查看平台特定的构建指南
- 检查项目 Issues
- 提交新的 Issue

## 📝 贡献指南

欢迎贡献新的构建脚本或改进：

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 创建 Pull Request

### 代码规范

- 使用清晰的注释
- 添加错误处理
- 提供用户友好的消息
- 测试多个 Python 版本

---

**注意**: 这些构建脚本是为开发者和高级用户准备的。普通用户应该使用预构建的可执行文件。