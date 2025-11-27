# DeepSeek OCR 客户端 v2.0 - 模块化版本

一个功能强大的桌面应用程序，用于 OCR 处理和 LaTeX 转换，支持图像和 PDF 文档的智能识别和转换。

> 📝 **注意**: 本版本为 v2.0 重构版本，采用模块化设计，代码更清晰、更易维护。参考 [UNLINEARITY/Atlas-of-Control-and-AI/Deepseek-OCR 配套工具.md](https://github.com/UNLINEARITY/Atlas-of-Control-and-AI/blob/main/src/site/notes/Deepseek-OCR%20%E9%85%8D%E5%A5%97%E5%B7%A5%E5%85%B7.md)

## 🚀 新特性（v2.0）

- **模块化架构**: 代码拆分为多个独立模块，便于维护和扩展
- **现代化界面**: 改进的 UI 设计，更好的用户体验
- **自适应对话框**: 对话框大小根据内容自动调整
- **优化的按钮布局**: 更直观的操作界面
- **增强的错误处理**: 更友好的错误提示和进度显示
- **类型提示**: 完整的类型注解，提高代码可读性

## 功能概述

这个客户端应用提供了完整的PDF文件上传、处理和结果下载功能。

## 主要功能

### 1. 文件上传
- 点击 "File" 按钮选择本地PDF或图片文件
- 文件会自动上传到服务器，并在输入路径框中显示服务器路径
- 支持的格式：PDF, PNG, JPG, JPEG, BMP, WEBP
- 支持中文文件名和路径
- 自动生成基于原文件名的唯一输出目录

### 2. 输出路径设置
- 系统会自动生成唯一的输出路径，格式为：
  ```
  /home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/OCR/文件名_时间戳
  ```
  例如：`/home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/OCR/mydocument_20241126_143022`
- 点击 "New Path" 按钮可以生成新的唯一路径
- 每次文件上传成功后会自动生成新的输出路径

### 3. 页面范围设置（可选）
- Prefix: 页面前缀（默认为0）
- Start: 起始页码
- End: 结束页码

### 4. OCR处理
- 点击 "DeepSeek OCR!" 按钮开始处理
- 处理在服务器后台进行
- 每次处理使用独立的输出目录，避免结果混淆

### 5. 结果下载
- 处理完成后，点击 "Download Results" 按钮
- 系统会：
  - 将输出文件夹压缩为ZIP文件
  - 让您选择保存位置
  - 显示下载进度和文件大小
  - ZIP文件包含所有处理结果

## 使用流程

1. **上传文件**：
   - 点击 "File (Upload)" 选择要处理的PDF文件
   - 等待上传完成（会显示成功消息）
   - 系统会自动生成基于文件名的唯一输出路径

2. **确认输出路径**：
   - 系统已自动设置唯一输出路径
   - 如需生成新路径，点击 "New Path"

3. **设置页面范围**（可选）：
   - 如果只需要处理部分页面，设置Start和End

4. **开始处理**：
   - 点击 "DeepSeek OCR!" 按钮
   - 等待处理完成

5. **下载结果**：
   - 点击 "Download Results" 按钮
   - 确认下载对话框
   - 选择ZIP文件保存位置
   - 等待下载完成

## 优势特性

- **唯一输出路径**：每个文件都有独立的时间戳输出目录，避免结果混淆
- **智能命名**：输出路径基于原文件名生成，便于识别
- **中文支持**：完美支持中文文件名和路径处理
- **历史保留**：所有处理结果都保存在服务器上，可随时下载
- **独立会话**：每次处理完全独立，不会覆盖之前的结果
- **安全编码**：使用标准URL编码确保文件名在传输中的安全性

## 注意事项

- 确保服务器正在运行且可访问
- 大文件处理和下载可能需要较长时间
- 下载的ZIP文件包含所有处理结果：
  - Markdown文件（处理后的文本）
  - 图片文件（识别出的图像）
  - 标注PDF文件（带标注的PDF）
- 确保有足够的磁盘空间保存下载的文件
- 输出路径格式：`文件名_时间戳`（例如：`document_20241126_143022`）

## 错误处理

- **上传失败**：检查网络连接和服务器状态
- **下载失败**：确认处理已完成且输出文件夹存在
- **文件夹为空**：等待处理完成或检查处理是否成功

## 服务器端点

- 文件上传：`POST /ocr/upload_file`
- 文件处理：`POST /ocr/process_path`
- 结果下载：`GET /ocr/download_results`

## 📁 项目结构

```
DeepSeek-OCR-vllm/
├── app.py                 # 主应用程序入口
├── app_config.py         # 前端应用配置（UI、超时等）
├── core.py               # LaTeX 转换和文本处理核心逻辑
├── image_processor.py    # 图像处理和剪贴板操作
├── api_client.py         # 与后端服务器的 API 通信
├── file_processor.py     # 文件上传、下载和处理逻辑
├── ui_components.py      # 可复用的 UI 组件库
├── README.md            # 项目文档（本文件）
└── config.py            # 后端 OCR 服务器配置
```

### 🔧 模块说明

| 模块 | 功能 | 主要类/函数 |
|------|------|------------|
| **app.py** | 主应用程序，UI 逻辑 | `OCRApp` |
| **app_config.py** | 应用配置 | 服务器地址、超时设置、UI 配置 |
| **core.py** | 核心处理逻辑 | `convert_latex()`, `normalize_math_chars()` |
| **image_processor.py** | 图像处理 | `ImageProcessor` 类 |
| **api_client.py** | API 通信 | `APIClient` 类 |
| **file_processor.py** | 文件处理 | `FileProcessor` 类 |
| **ui_components.py** | UI 组件 | `SuccessDialog`, `ProgressDialog` 等 |

## 🎯 功能特性

### 🖼️ 图像 OCR
- 支持剪贴板图像粘贴
- 智能文本识别和提取
- 自动 LaTeX 格式转换
- 支持多种图像格式（PNG, JPG, JPEG, BMP, WEBP）

### 📄 PDF 文档处理
- 批量文件上传
- 页面范围选择
- 服务器端处理
- 结果下载为压缩包

### 🔧 LaTeX 转换
- Unicode 数学字符转换
- 数学公式标准化
- 文本格式优化
- 一键复制结果

### 🎨 用户界面
- 现代化的 Tkinter 界面
- 分标签页设计
- 直观的操作流程
- 实时进度显示

## ⚙️ 系统要求

- Python 3.8+
- tkinter（通常随 Python 安装）
- PIL (Pillow)
- requests
- 后端 OCR 服务器支持

## 📦 安装步骤

### 1. 克隆仓库
```bash
git clone <repository-url>
cd DeepSeek-OCR-master/DeepSeek-OCR-vllm
```

### 2. 安装依赖
```bash
pip install pillow requests
```

### 3. 配置服务器
确保后端 OCR 服务器正在运行，并检查 `app_config.py` 中的服务器配置：

```python
SERVER_BASE_URL = "http://your-server-address:8000"
```

## 🚀 启动应用

```bash
python app.py
```

## 🔧 配置说明

### 服务器配置
在 `app_config.py` 中修改以下设置：

```python
# 服务器地址
SERVER_BASE_URL = "http://your-server:8000"

# API 超时设置
TIMEOUTS = {
    "api_request": 120,
    "download": 300,
    "file_processing": 20
}
```

### UI 配置
```python
# 窗口设置
APP_TITLE = "OCR and LaTeX Converter v2.0"
WINDOW_GEOMETRY = "900x800"
DEFAULT_FONT_FAMILY = "Consolas"
DEFAULT_FONT_SIZE = 12
```

## 🐛 故障排除

### 常见问题

1. **服务器连接失败**
   - 检查服务器地址配置
   - 确认后端服务正在运行
   - 检查网络连接

2. **图像粘贴失败**
   - 确保剪贴板中有图像
   - 尝试使用 Ctrl+V / Command+V
   - 检查图像格式支持

3. **文件上传失败**
   - 检查文件格式是否支持
   - 确认文件大小合适
   - 检查服务器存储空间

4. **LaTeX 转换异常**
   - 检查输入文本格式
   - 确认 Unicode 字符支持
   - 查看错误信息

## 💡 开发指南

### 添加新功能
1. 在相应模块中添加功能代码
2. 更新 UI 组件（如需要）
3. 修改配置文件
4. 测试新功能

### 自定义 UI 组件
在 `ui_components.py` 中创建新组件：

```python
class CustomWidget:
    def __init__(self, parent, **kwargs):
        self.frame = ttk.Frame(parent)
        # 组件实现

    def get_widget(self):
        return self.frame
```

## 📈 版本历史

- **v2.0**: 完全重构，模块化设计，改进的用户界面，自适应对话框
- **v1.0**: 初始版本，基本 OCR 功能

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 📄 许可证

本项目采用 MIT 许可证。详见 LICENSE 文件。

---

**感谢使用 DeepSeek OCR 客户端 v2.0！** 🎉

如有问题或建议，请提交 Issue 或联系开发团队。