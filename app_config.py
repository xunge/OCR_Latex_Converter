"""
Configuration constants and settings for OCR and LaTeX Converter application.
"""

# Server Configuration
SERVER_BASE_URL = "http://jiang3090_4.xungejiang.com:8000"

# API Endpoints
API_ENDPOINTS = {
    "chat_completions": "/v1/chat/completions",
    "upload_file": "/ocr/upload_file",
    "upload_file_to_folder": "/ocr/upload_file_to_folder",
    "create_folder": "/ocr/create_folder",
    "process_path": "/ocr/process_path",
    "download_results": "/ocr/download_results"
}

# UI Configuration
APP_TITLE = "OCR and LaTeX Converter v2.0"
WINDOW_GEOMETRY = "900x800"
DEFAULT_FONT_FAMILY = "Consolas"
DEFAULT_FONT_SIZE = 12

# File Types Configuration
SUPPORTED_IMAGE_TYPES = [
    ("Processable Files", "*.pdf *.png *.jpg *.jpeg *.bmp *.webp"),
    ("PDF Files", "*.pdf"),
    ("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp")
]

FILE_PATTERNS = ['*.pdf', '*.PDF', '*.png', '*.PNG', '*.jpg', '*.JPG',
                 '*.jpeg', '*.JPEG', '*.bmp', '*.BMP', '*.webp', '*.WEBP']

# Processing Configuration
DEFAULT_PROMPT = "<|grounding|>Convert the document to markdown."
DEFAULT_PREFIX = "0"
OCR_MODEL = "deepseek-ocr"

# Output Directory Configuration
OUTPUT_BASE_DIR = "/home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/OCR"

# Timeout Configuration (seconds)
TIMEOUTS = {
    "api_request": 120,
    "download": 300,
    "file_processing": 20,
    "upload": 120,
    "folder_creation": 30
}

# Monitoring Configuration
MAX_WAIT_TIME = 600  # Maximum wait time: 10 minutes
CHECK_INTERVAL = 2   # Check every 2 seconds

# Colors and UI Elements
BUTTON_COLOR = "#D0E0FF"

# Platform-specific settings
def get_paste_shortcut():
    """Returns the platform-specific paste shortcut text."""
    import platform
    return "Command+V" if platform.system() == "Darwin" else "Ctrl+V"

def get_paste_keybind():
    """Returns the platform-specific paste key binding."""
    import platform
    if platform.system() == "Darwin":
        return ["<Command-v>", "<Command-V>"]
    else:
        return ["<Control-v>", "<Control-V>"]