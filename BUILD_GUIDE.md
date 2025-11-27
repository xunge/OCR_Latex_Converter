# DeepSeek OCR v2.0 - 构建指南

## 🎯 概述

本项目的构建脚本已经重新整理为统一的目录结构，方便跨平台开发和维护。

## 📁 新的目录结构

```
DeepSeek-OCR-vllm/
├── build.py                    # 通用构建脚本（Python）
├── build_all.bat               # Windows 通用构建脚本
├── build/                      # 构建脚本目录
│   ├── README.md               # 构建目录说明
│   ├── windows/                # Windows 构建脚本
│   │   ├── build_windows.exe.py
│   │   ├── build_windows.bat
│   │   ├── quick_build.bat
│   │   └── BUILD_INSTRUCTIONS.md
│   ├── mac/                    # macOS 构建脚本
│   │   └── build_mac_app.py
│   └── linux/                  # Linux 构建脚本（开发中）
│       └── README.md
├── app.py                      # 主应用程序
└── requirements-app.txt        # 前端应用依赖
```

## 🚀 快速开始

### 方法一：使用通用构建脚本（推荐）

#### Windows 用户
```bash
# 双击运行或在命令行执行
build_all.bat

# 或者
python build.py
```

#### macOS/Linux 用户
```bash
python build.py
```

### 方法二：使用平台特定脚本

#### Windows
```bash
# 完整构建
build\windows\build_windows.bat

# 快速构建
build\windows\quick_build.bat
```

#### macOS
```bash
python build/mac/build_mac_app.py
```

## 📋 构建脚本说明

### 通用脚本

- **`build.py`** - 跨平台 Python 构建脚本
  - 自动检测平台
  - 调用对应的构建脚本
  - 统一的错误处理

- **`build_all.bat`** - Windows 通用脚本
  - 检查 Python 环境
  - 调用 `build.py`
  - 用户友好的提示

### Windows 脚本

- **`build_windows.exe.py`** - 完整的 Windows 构建
  - 创建单一可执行文件
  - 生成便携式包
  - 包含文档和启动脚本

- **`build_windows.bat`** - Windows 批处理
  - 自动依赖安装
  - 清理之前的构建
  - 详细的进度提示

- **`quick_build.bat`** - 快速构建
  - 基本 PyInstaller 构建
  - 适合开发测试

### macOS 脚本

- **`build_mac_app.py`** - macOS 应用构建
  - 创建 .app 应用包
  - macOS 特定优化

## 🔧 主要改进

### 1. **统一管理**
- 所有构建脚本集中在 `build/` 目录
- 清晰的目录结构
- 统一的命名规范

### 2. **跨平台支持**
- 自动平台检测
- 统一的构建入口
- 平台特定的优化

### 3. **更好的文档**
- 详细的构建指南
- 平台特定的说明
- 故障排除指南

### 4. **灵活的使用方式**
- 通用脚本（自动检测）
- 平台特定脚本
- 快速和完整构建选项

## 📦 构建输出

构建完成后，会在项目根目录生成：

```
DeepSeek-OCR-v2-Windows/          # Windows 输出目录
├── DeepSeek-OCR-v2.exe          # 可执行文件
├── README-Windows.txt            # 使用说明
└── run_app.bat                   # 启动脚本
```

## 🛠 自定义和扩展

### 添加新平台

1. 在 `build/` 下创建平台目录
2. 创建构建脚本
3. 更新 `build.py` 的平台检测逻辑
4. 添加文档

### 修改构建选项

编辑对应平台的构建脚本：
- PyInstaller 选项
- 包含的数据文件
- 输出设置

### 自定义图标

将图标文件放在项目根目录：
- Windows: `icon.ico`
- macOS: `icon.icns`
- Linux: `icon.png`

## 🐛 故障排除

### 常见问题

1. **路径错误**
   - 确保从项目根目录运行脚本
   - 检查文件路径引用

2. **权限问题**
   - 确保有写入权限
   - Windows 上可能需要管理员权限

3. **依赖缺失**
   - 运行 `pip install -r requirements-app.txt`
   - 检查 Python 环境

4. **平台兼容性**
   - 查看平台特定的文档
   - 检查系统要求

### 获取帮助

1. 查看 `build/README.md`
2. 查看平台特定的构建指南
3. 检查项目 Issues
4. 提交新的 Issue

## 📝 维护指南

### 定期维护任务

1. **更新依赖**
   - 定期检查 `requirements-app.txt`
   - 更新 PyInstaller 版本

2. **测试构建**
   - 定期测试各平台构建
   - 验证输出文件

3. **文档更新**
   - 保持文档最新
   - 添加新功能说明

### 版本发布流程

1. 更新版本号
2. 测试各平台构建
3. 更新文档
4. 创建发布标签

---

**注意**: 这个新的构建系统是为了更好的组织和维护。如果您遇到任何问题，请参考相应的文档或提交 Issue。