# DeepSeek OCR v2.0 - Windows 打包指南

本指南详细说明如何将 DeepSeek OCR 应用程序打包成 Windows 可执行文件。

## 📋 系统要求

### 开发环境要求
- **操作系统**: Windows 10 或更高版本
- **Python**: 3.8 或更高版本
- **内存**: 至少 4GB RAM
- **磁盘空间**: 至少 2GB 可用空间

### 运行环境要求（最终用户）
- **操作系统**: Windows 10 或更高版本
- **内存**: 2GB RAM
- **网络连接**: 用于与 OCR 服务器通信

## 🚀 快速开始

### 方法一：使用批处理脚本（推荐）

1. **克隆项目**：
   ```bash
   git clone <repository-url>
   cd DeepSeek-OCR-master/DeepSeek-OCR-vllm
   ```

2. **运行构建脚本**：
   ```bash
   # 完整构建（推荐）
   build\windows\build_windows.bat

   # 或快速构建
   build\windows\quick_build.bat
   ```

3. **测试可执行文件**：
   ```bash
   # 进入输出目录
   cd DeepSeek-OCR-v2-Windows

   # 运行应用
   DeepSeek-OCR-v2.exe
   ```

### 方法二：手动构建

1. **安装依赖**：
   ```bash
   pip install -r requirements-app.txt
   ```

2. **运行构建脚本**：
   ```bash
   python build\windows\build_windows_exe.py
   ```

3. **或使用 PyInstaller 直接构建**：
   ```bash
   pyinstaller --name="DeepSeek-OCR-v2" --onefile --windowed --clean --add-data="README.md;." app.py
   ```

## 📦 构建选项说明

### PyInstaller 配置选项

- `--onefile`: 创建单个可执行文件
- `--windowed`: 运行为 Windows 应用程序（无控制台窗口）
- `--clean`: 清理临时文件
- `--noconfirm`: 替换输出目录而不询问
- `--add-data`: 添加数据文件到可执行文件

### 排除的模块

为了减小文件大小，排除了以下不常用的模块：
- `matplotlib`, `numpy`, `scipy`, `pandas` - 科学计算库
- 其他不必要的标准库模块

## 📁 输出结构

构建完成后，会生成以下目录结构：

```
DeepSeek-OCR-v2-Windows/
├── DeepSeek-OCR-v2.exe          # 主可执行文件
├── README-Windows.txt            # Windows 用户说明
├── run_app.bat                   # 便捷启动脚本
└── dist/                         # PyInstaller 输出目录
    └── DeepSeek-OCR-v2.exe
```

## 🔧 自定义配置

### 修改应用信息

编辑 `build_windows_exe.py` 中的以下常量：

```python
APP_NAME = "DeepSeek-OCR"
APP_VERSION = "2.0"
MAIN_SCRIPT = "app.py"
ICON_FILE = "icon.ico"  # 可选
```

### 添加图标

1. 准备一个 `.ico` 格式的图标文件
2. 将其命名为 `icon.ico` 放在项目根目录
3. 重新运行构建脚本

### 自定义包含的文件

修改 `PYINSTALLER_OPTIONS` 列表：

```python
# 添加数据文件
"--add-data=your_file.txt;.",
# 添加隐藏导入
"--hidden-import=your_module",
```

## 🐛 常见问题解决

### 1. 构建失败

**问题**: PyInstaller 找不到模块
```
解决方法:
1. 检查 requirements-app.txt 是否包含所有必需依赖
2. 手动添加隐藏导入: --hidden-import=module_name
3. 确保在正确的 Python 环境中运行
```

**问题**: 内存不足
```
解决方法:
1. 关闭其他应用程序释放内存
2. 使用 --noconfirml 选项减少内存使用
3. 考虑使用 --onedir 而不是 --onefile（内存使用更少）
```

### 2. 运行时错误

**问题**: 找不到数据文件
```
解决方法:
1. 确保所有必需的文件都通过 --add-data 添加
2. 检查文件路径是否正确
3. 使用绝对路径
```

**问题**: 防火墙阻止网络连接
```
解决方法:
1. 首次运行时允许防火墙访问
2. 在防火墙设置中添加例外
3. 检查服务器地址配置
```

### 3. 文件大小过大

**问题**: 可执行文件太大（>100MB）
```
解决方法:
1. 排除更多不必要的模块: --exclude-module=module_name
2. 使用 UPX 压缩: --upx-dir=path_to_upx
3. 考虑使用 --onedir 模式
```

## 📊 性能优化

### 减小文件大小

1. **排除不必要的模块**：
   ```bash
   pyinstaller --exclude-module=module_name ...
   ```

2. **使用 UPX 压缩**：
   ```bash
   pyinstaller --upx-dir=path_to_upx ...
   ```

3. **优化导入**：只在需要时导入模块

### 提高启动速度

1. **使用 --onedir 模式**：
   ```bash
   pyinstaller --onedir ...
   ```

2. **减少启动时的导入**
3. **延迟加载非关键模块**

## 🧪 测试指南

### 本地测试

1. **功能测试**：
   - 图像粘贴和 OCR 功能
   - PDF 文件上传和处理
   - LaTeX 转换功能
   - 文件下载功能

2. **兼容性测试**：
   - 不同 Windows 版本
   - 不同屏幕分辨率
   - 不同网络环境

3. **性能测试**：
   - 启动时间
   - 内存使用
   - 文件处理速度

### 分发测试

1. **干净系统测试**：在没有 Python 的系统上测试
2. **用户验收测试**：让目标用户试用
3. **长时间运行测试**：检查内存泄漏

## 📋 部署检查清单

- [ ] 可执行文件能够正常启动
- [ ] 所有功能模块正常工作
- [ ] 网络连接正常
- [ ] 文件路径处理正确
- [ ] 错误处理友好
- [ ] 用户界面显示正常
- [ ] 内存使用合理
- [ ] 在不同 Windows 版本上兼容
- [ ] 防病毒软件不误报
- [ ] 用户文档完整

## 📞 技术支持

如果遇到问题：

1. 检查本指南的常见问题部分
2. 查看 PyInstaller 官方文档
3. 检查项目的 GitHub Issues
4. 联系开发团队

---

**注意**: 本指南基于 PyInstaller 5.0+ 和 Python 3.8+。如果使用不同版本，某些步骤可能需要调整。