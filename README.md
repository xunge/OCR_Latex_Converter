# DeepSeek OCR 客户端使用指南

app.py 文件参考[UNLINEARITY/Atlas-of-Control-and-AI/Deepseek-OCR 配套工具.md](https://github.com/UNLINEARITY/Atlas-of-Control-and-AI/blob/main/src/site/notes/Deepseek-OCR%20%E9%85%8D%E5%A5%97%E5%B7%A5%E5%85%B7.md)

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