import os
import io
import json
import re
import uuid
import time
import base64
import logging
import requests
import ast
import urllib.parse
from typing import List, Optional, Dict, Union, Literal, Tuple

import torch
import fitz  # PyMuPDF
import numpy as np
import img2pdf
import zipfile
import tempfile
import shutil
from PIL import Image, ImageDraw, ImageFont
from fastapi import FastAPI, UploadFile, Form, HTTPException, BackgroundTasks, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, Extra

# =================== Logging Setup ===================
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# =================== Environment and VLLM Setup ===================
# Set environment variables before importing VLLM
if torch.version.cuda == '11.8':
    os.environ["TRITON_PTXAS_PATH"] = "/usr/local/cuda-11.8/bin/ptxas"
os.environ['VLLM_USE_V1'] = '0'
os.environ["CUDA_VISIBLE_DEVICES"] = '5'

from vllm import LLM, SamplingParams
from vllm.model_executor.models.registry import ModelRegistry
from process.image_process import DeepseekOCRProcessor
from process.ngram_norepeat import NoRepeatNGramLogitsProcessor
from config import MODEL_PATH, MAX_CONCURRENCY, CROP_MODE, PROMPT as DEFAULT_PROMPT
from deepseek_ocr import DeepseekOCRForCausalLM

# Define the output directory for chat-based completions
CHAT_OUTPUT_DIR = "/home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/OCR"
# Define the upload directory for PDF files
UPLOAD_DIR = "/home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/uploads"
# The base URL where this backend is accessible. Used to construct absolute URLs for images.
BACKEND_BASE_URL = "http://jiang3090_4.xungejiang.com:8000"


# Register the custom model with VLLM
ModelRegistry.register_model("DeepseekOCRForCausalLM", DeepseekOCRForCausalLM)


# =================== Pydantic Models for API Configuration ===================

# --- Models for path-based and upload-based OCR ---
class VLLMSamplingParams(BaseModel):
    temperature: float = Field(0.0, ge=0.0, le=1.0)
    max_tokens: int = Field(8192, gt=0)


class PdfConfig(BaseModel):
    first_page: Optional[int] = Field(None)
    last_page: Optional[int] = Field(None)


class OCRConfig(BaseModel):
    prompt: str = Field(DEFAULT_PROMPT)
    sampling_params: VLLMSamplingParams = Field(default_factory=VLLMSamplingParams)
    pdf_config: Optional[PdfConfig] = Field(default_factory=PdfConfig)


class PathProcessingRequest(BaseModel):
    input_path: str = Field(..., description="Absolute path to the input file on the server.")
    output_path: str = Field(..., description="Absolute path to the output directory to save results.")
    webhook_url: Optional[str] = Field(None,
                                       description="Optional webhook URL to send a POST request to upon completion.")
    config: OCRConfig = Field(default_factory=OCRConfig)


# --- Models for OpenAI Compatibility (Open-WebUI) ---
class TextPart(BaseModel):
    type: Literal["text"]
    text: str


class ImageUrlPart(BaseModel):
    type: Literal["image_url"]
    image_url: Dict[str, str]


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: Union[str, List[Union[TextPart, ImageUrlPart]]]


class ChatCompletionReq(BaseModel):
    model: str = "Deepseek-OCR"
    messages: List[Message]
    temperature: Optional[float] = 0.3
    max_tokens: Optional[int] = 4096
    stream: bool = False

    class Config:
        extra = Extra.allow


# Models for non-streaming response
class UsageInfo(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionMessage(BaseModel):
    role: Literal["assistant"] = "assistant"
    content: str


class Choice(BaseModel):
    index: int
    message: ChatCompletionMessage
    finish_reason: Optional[str] = None
    logprobs: Optional[None] = None


class ChatCompletionResp(BaseModel):
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid.uuid4()}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[Choice]
    usage: UsageInfo
    system_fingerprint: Optional[str] = "fp_deepseek_ocr_v1"


# Models for streaming response
class DeltaMessage(BaseModel):
    role: Optional[Literal["assistant"]] = None
    content: Optional[str] = None


class ChatCompletionChoiceDelta(BaseModel):
    index: int
    delta: DeltaMessage
    finish_reason: Optional[str] = None
    logprobs: Optional[None] = None


class ChatCompletionChunk(BaseModel):
    id: str
    object: str = "chat.completion.chunk"
    created: int
    model: str
    choices: List[ChatCompletionChoiceDelta]
    system_fingerprint: Optional[str] = "fp_deepseek_ocr_v1"
    usage: Optional[UsageInfo] = Field(None,
                                       description="Usage stats for the entire request, present in the final chunk.")


# =================== FastAPI App and Global Objects ===================

app = FastAPI(
    title="Enhanced DeepSeek-OCR API",
    version="3.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Mount the OCR output directory to be served statically at the /outputs path
os.makedirs(CHAT_OUTPUT_DIR, exist_ok=True)
app.mount("/outputs", StaticFiles(directory=CHAT_OUTPUT_DIR), name="outputs")

# Create and mount the upload directory for PDF files
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

logging.info("🚀 Initializing VLLM Engine... (This may take a moment)")
llm = LLM(
    model=MODEL_PATH,
    hf_overrides={"architectures": ["DeepseekOCRForCausalLM"]},
    block_size=256,
    enforce_eager=False,
    trust_remote_code=True,
    max_model_len=8192,
    swap_space=0,
    max_num_seqs=MAX_CONCURRENCY,
    tensor_parallel_size=1,
    gpu_memory_utilization=0.95,
    disable_mm_preprocessor_cache=True
    # dtype="float16"
)

# llm = LLM(
#     model=MODEL_PATH,
#     hf_overrides={"architectures": ["DeepseekOCRForCausalLM"]},
#     block_size=256,
#     enforce_eager=False,
#     trust_remote_code=True,
#     max_model_len=4096,
#     max_num_seqs=16,
#     gpu_memory_utilization=0.95,
#     disable_mm_preprocessor_cache=True,
#     dtype="float16"
# )
logging.info("✅ VLLM Engine Initialized.")

# ocr_processor = DeepseekOCRProcessor()

# Explicitly load the tokenizer, disabling the "fast" version to ensure
# correct handling of Chinese characters, which can be buggy in some fast tokenizers.
logging.info("Loading tokenizer with use_fast=False...")
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, use_fast=False)
# Pass the explicitly loaded tokenizer to the processor.
ocr_processor = DeepseekOCRProcessor(tokenizer=tokenizer)

logging.info("✅ DeepSeek-OCR Processor Initialized.")


# =================== Helper Functions ===================

def cleanup_model_output(text: str) -> str:
    """Removes raw model tags from the output for a cleaner response."""
    # This pattern finds all occurrences of the ref/det tags.
    pattern = r'(<\|ref\|>.*?<\|/ref\|><\|det\|>.*?<\|/det\|>)'
    cleaned_text = re.sub(pattern, '', text, flags=re.DOTALL)
    # Also remove the end of sentence token
    cleaned_text = cleaned_text.replace('<｜end of sentence｜>', '').strip()
    return cleaned_text


def get_images_from_path(input_path: str, pdf_config: PdfConfig) -> Tuple[List[Image.Image], int]:
    """
    Gets a list of PIL images from a local file path (image, PDF, or folder).
    Returns a tuple of (list_of_images, actual_start_page).
    For single images, actual_start_page is 1.
    For folders, processes all PDF and image files in the folder.
    """
    import glob

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input path not found at: {input_path}")

    # Check if input_path is a directory
    if os.path.isdir(input_path):
        logging.info(f"Processing folder: {input_path}")

        # Find all PDF and image files in the folder
        file_patterns = ['*.pdf', '*.PDF', '*.png', '*.PNG', '*.jpg', '*.JPG', '*.jpeg', '*.JPEG', '*.bmp', '*.BMP', '*.webp', '*.WEBP']
        all_files = []
        for pattern in file_patterns:
            found_files = glob.glob(os.path.join(input_path, pattern))
            all_files.extend(found_files)
            logging.info(f"Pattern {pattern} found {len(found_files)} files: {[os.path.basename(f) for f in found_files]}")

        if not all_files:
            raise ValueError(f"No supported files found in folder: {input_path}")

        # Sort files for consistent processing order
        all_files = sorted(all_files)
        logging.info(f"Total files to process: {len(all_files)}")
        logging.info(f"Files: {[os.path.basename(f) for f in all_files]}")

        # Process all files
        all_images = []
        actual_start_page = 1
        processed_files = 0

        for file_path in all_files:
            try:
                _, extension = os.path.splitext(file_path)
                extension = extension.lower()
                filename = os.path.basename(file_path)

                logging.info(f"Processing file {processed_files + 1}/{len(all_files)}: {filename} ({extension})")

                if extension == ".pdf":
                    logging.info(f"Reading PDF from path: {file_path}")
                    with open(file_path, "rb") as f:
                        pdf_bytes = f.read()
                    images, start_page = pdf_to_images(pdf_bytes, pdf_config.first_page, pdf_config.last_page)
                    logging.info(f"PDF {filename} extracted {len(images)} pages, start_page={start_page}")
                    all_images.extend(images)
                elif extension in [".png", ".jpg", ".jpeg", ".bmp", ".webp"]:
                    logging.info(f"Reading image from path: {file_path}")
                    image = Image.open(file_path).convert("RGB")
                    all_images.append(image)
                    logging.info(f"Image {filename} loaded successfully")
                else:
                    logging.warning(f"Skipping unsupported file: {filename} ({extension})")
                    continue

                processed_files += 1

            except Exception as e:
                logging.error(f"Error processing file {file_path}: {e}", exc_info=True)
                continue

        if not all_images:
            raise ValueError(f"No images could be extracted from any files in folder: {input_path}")

        logging.info(f"Successfully processed {processed_files} files and extracted {len(all_images)} total images")
        return all_images, actual_start_page

    # Handle single file case (existing logic)
    else:
        _, extension = os.path.splitext(input_path)
        extension = extension.lower()

        if extension == ".pdf":
            logging.info(f"Reading PDF from path: {input_path}")
            with open(input_path, "rb") as f:
                pdf_bytes = f.read()
            # pdf_to_images now returns a tuple
            return pdf_to_images(pdf_bytes, pdf_config.first_page, pdf_config.last_page)
        elif extension in [".png", ".jpg", ".jpeg", ".bmp", ".webp"]:
            logging.info(f"Reading image from path: {input_path}")
            return [Image.open(input_path).convert("RGB")], 1
        else:
            raise ValueError(f"Unsupported file extension: {extension}")


def pdf_to_images(pdf_bytes: bytes, first_page: Optional[int], last_page: Optional[int], dpi: int = 300) -> Tuple[
    List[Image.Image], int]:
    """
    Converts a PDF file in bytes to a list of PIL images with detailed logging and custom page range logic.
    Returns a tuple of (list_of_images, actual_start_page).
    """
    images = []
    try:
        logging.info("Opening PDF document from bytes...")
        pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        logging.error(f"Failed to open PDF with PyMuPDF: {e}")
        raise

    total_pages = pdf_document.page_count
    logging.info(f"PDF has {total_pages} pages. Requested range: {first_page}-{last_page}")

    # Determine the page range based on user's flexible logic
    user_start = first_page if first_page is not None else 1
    user_end = last_page if last_page is not None else total_pages

    actual_start = user_start
    actual_end = user_end

    # Apply user's custom fallback logic
    if user_start > total_pages or user_start > user_end:
        logging.warning(
            f"Invalid page range detected (start={user_start}, end={user_end}, total={total_pages}). Defaulting to read all pages.")
        actual_start = 1
        actual_end = total_pages

    # Convert to 0-based index for fitz library
    start_index = actual_start - 1
    end_index = min(actual_end, total_pages)

    if start_index >= end_index:
        logging.warning(
            f"Calculated invalid page range: start index {start_index} is not before end index {end_index}. No pages will be processed.")
        pdf_document.close()
        return [], 1  # Return empty list and default start page 1

    logging.info(f"Processing pages from {actual_start} to {end_index}.")

    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)

    for page_num in range(start_index, end_index):
        logging.info(f"Rendering page {page_num + 1}...")
        try:
            page = pdf_document[page_num]
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            img_data = pixmap.tobytes("png")
            images.append(Image.open(io.BytesIO(img_data)).convert("RGB"))
            logging.info(f"Successfully rendered page {page_num + 1}.")
        except Exception as e:
            logging.error(f"Failed to render page {page_num + 1}: {e}")
            # Continue to next page if one page fails
            continue

    pdf_document.close()
    logging.info(f"Finished PDF processing. Extracted {len(images)} images.")
    return images, actual_start


def re_match(text):
    """Extracts structured data references from OCR text."""
    pattern = r'(<\|ref\|>(.*?)<\|/ref\|><\|det\|>(.*?)<\|/det\|>)'
    matches = re.findall(pattern, text, re.DOTALL)

    mathes_image = []
    mathes_other = []
    for a_match in matches:
        if '<|ref|>image<|/ref|>' in a_match[0]:
            mathes_image.append(a_match)
        else:
            mathes_other.append(a_match)
    return matches, mathes_image, mathes_other


def extract_coordinates_and_label(ref_text, image_width, image_height):
    """Extracts label and coordinates from a reference."""
    try:
        label_type = ref_text[1]
        # Using ast.literal_eval for safe evaluation
        cor_list = ast.literal_eval(ref_text[2])
        # Basic validation: ensure it's a list (or list of lists)
        if not isinstance(cor_list, list):
            return None
        return (label_type, cor_list)
    except (ValueError, SyntaxError, TypeError) as e:
        # Silently handle expected parsing errors from literal_eval
        # This prevents log flooding for malformed or empty coordinate strings
        return None
    except Exception as e:
        # Log other unexpected errors
        logging.error(f"Unexpected error extracting coordinates: {e}")
        return None


def draw_bounding_boxes_and_save_crops(image, refs, page_num, output_dir, is_pdf, base_filename):
    """Draws bounding boxes on an image and saves cropped sub-images."""
    image_width, image_height = image.size
    img_draw = image.copy()
    draw = ImageDraw.Draw(img_draw)

    overlay = Image.new('RGBA', img_draw.size, (0, 0, 0, 0))
    draw2 = ImageDraw.Draw(overlay)

    try:
        font = ImageFont.load_default()
    except IOError:
        font = ImageFont.load_default()

    images_dir = os.path.join(output_dir, "images")
    os.makedirs(images_dir, exist_ok=True)

    img_idx = 0

    for i, ref in enumerate(refs):
        try:
            result = extract_coordinates_and_label(ref, image_width, image_height)
            if result:
                label_type, points_list = result

                color = (np.random.randint(0, 200), np.random.randint(0, 200), np.random.randint(0, 255))
                color_a = color + (20,)

                for points in points_list:
                    x1, y1, x2, y2 = points
                    x1 = int(x1 / 999 * image_width)
                    y1 = int(y1 / 999 * image_height)
                    x2 = int(x2 / 999 * image_width)
                    y2 = int(y2 / 999 * image_height)

                    if label_type == 'image':
                        try:
                            cropped = image.crop((x1, y1, x2, y2))
                            img_name = f"{base_filename}_{page_num}_{img_idx}.jpg" if is_pdf else f"{base_filename}_{img_idx}.jpg"
                            cropped.save(os.path.join(images_dir, img_name))
                        except Exception as e:
                            logging.error(f"Error saving cropped image: {e}")
                        img_idx += 1

                    try:
                        width = 4 if label_type == 'title' else 2
                        draw.rectangle([x1, y1, x2, y2], outline=color, width=width)
                        draw2.rectangle([x1, y1, x2, y2], fill=color_a, outline=(0, 0, 0, 0), width=1)

                        text_x = x1
                        text_y = max(0, y1 - 15)

                        text_bbox = draw.textbbox((text_x, text_y), label_type, font=font)
                        text_width = text_bbox[2] - text_bbox[0]
                        text_height = text_bbox[3] - text_bbox[1]
                        draw.rectangle([text_x, text_y, text_x + text_width, text_y + text_height],
                                       fill=(255, 255, 255, 30))
                        draw.text((text_x, text_y), label_type, font=font, fill=color)
                    except Exception as e:
                        logging.error(f"Error drawing bounding box: {e}")
        except Exception as e:
            logging.error(f"Error processing ref: {e}")
            continue

    img_draw.paste(overlay, (0, 0), overlay)
    return img_draw


def pil_to_pdf_img2pdf(pil_images, output_path):
    """Converts a list of PIL images to a single PDF file."""
    if not pil_images:
        return

    image_bytes_list = []
    for img in pil_images:
        if img.mode != 'RGB':
            img = img.convert('RGB')

        img_buffer = io.BytesIO()
        img.save(img_buffer, format='JPEG', quality=95)
        image_bytes_list.append(img_buffer.getvalue())

    try:
        pdf_bytes = img2pdf.convert(image_bytes_list)
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
    except Exception as e:
        logging.error(f"Error converting images to PDF: {e}")


def _extract_image_from_uri(uri: str) -> Optional[Image.Image]:
    """Extracts a PIL image from a data URI."""
    if not uri:
        return None

    # Regex to find base64 content in a data URI.
    # It looks for `base64,` and captures everything after it.
    # This is more robust than matching the full `data:image/...` prefix.
    match = re.search(r"base64,(.*)", uri)
    if not match:
        return None

    base64_str = match.group(1)
    try:
        image_bytes = base64.b64decode(base64_str)
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return image
    except Exception as e:
        logging.warning(f"Found base64 data but failed to decode/open image: {e}")
        return None


def create_zip_from_folder(folder_path: str, zip_filename: str) -> StreamingResponse:
    """Create a zip file from a folder and return as streaming response."""
    # Ensure we're working with a properly encoded path
    if isinstance(folder_path, bytes):
        folder_path = folder_path.decode('utf-8')

    if not os.path.exists(folder_path):
        raise HTTPException(status_code=404, detail=f"Folder not found: {folder_path}")

    if not os.path.isdir(folder_path):
        raise HTTPException(status_code=400, detail=f"Path is not a directory: {folder_path}")

    def iter_file():
        # Create a temporary file for the zip
        with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
            tmp_path = tmp_file.name

        try:
            # Create the zip file
            with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(folder_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        # Ensure file_path is properly encoded
                        if isinstance(file_path, bytes):
                            file_path = file_path.decode('utf-8')

                        # Calculate relative path for zip
                        try:
                            arcname = os.path.relpath(file_path, folder_path)
                            # Ensure arcname is properly handled
                            if isinstance(arcname, bytes):
                                arcname = arcname.decode('utf-8')
                            zipf.write(file_path, arcname)
                        except (UnicodeDecodeError, UnicodeEncodeError) as e:
                            logging.warning(f"Skipping file due to encoding issue: {file_path}, error: {e}")
                            continue

            # Read the zip file and yield chunks
            with open(tmp_path, 'rb') as f:
                while True:
                    chunk = f.read(8192)
                    if not chunk:
                        break
                    yield chunk

        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    # Remove all non-ASCII characters (including Chinese)
    safe_zip_filename = re.sub(r'[^\x00-\x7F]', '', zip_filename)
    if not safe_zip_filename:
        safe_zip_filename = "results.zip"

    # Encode filename for HTTP header
    content_disposition = f"attachment; filename={safe_zip_filename}"

    return StreamingResponse(
        iter_file(),
        media_type="application/zip",
        headers={"Content-Disposition": content_disposition}
    )


def do_path_processing(req: PathProcessingRequest):
    """The actual long-running task for path-based processing."""
    logging.info(f"Starting background job for input: {req.input_path}")

    total_images = 0
    try:
        pdf_config = req.config.pdf_config or PdfConfig()
        images_to_process, actual_start_page = get_images_from_path(req.input_path, pdf_config)
        total_images = len(images_to_process)

        status = "success"
        error_message = None
        output_files = {}

        if not images_to_process:
            logging.warning(f"No images extracted from {req.input_path}. Aborting job.")
            status = "aborted"
            error_message = "No images could be extracted from the input file."
            return

        
        # Correctly format the prompt to ensure exactly one <image> placeholder
        user_prompt = req.config.prompt
        if "<image>" not in user_prompt:
            prompt_with_placeholder = f"<image>\n{user_prompt}"
        else:
            prompt_with_placeholder = user_prompt

        batch_inputs = [
            {
                "prompt": prompt_with_placeholder,
                "multi_modal_data": {
                    # "image": ocr_processor.tokenize_with_images(images=[img], conversation=prompt_with_placeholder,
                    #                                             bos=True, eos=True, cropping=CROP_MODE)},
                    "image": ocr_processor.tokenize_with_images(images=[img], bos=True, eos=True, cropping=CROP_MODE)},
            }
            for img in images_to_process
        ]

        sampling_params = SamplingParams(
            temperature=req.config.sampling_params.temperature,
            max_tokens=req.config.sampling_params.max_tokens,
            logits_processors=[NoRepeatNGramLogitsProcessor(ngram_size=20, window_size=50)],
            skip_special_tokens=False,
        )

        
        # Track VLLM generation progress
        total_requests = len(batch_inputs)
        start_time = time.time()

        # Generate for all prompts
        outputs = llm.generate(batch_inputs, sampling_params)

        
        os.makedirs(req.output_path, exist_ok=True)

        # Determine if input is PDF or folder, and generate appropriate base filename
        if os.path.isdir(req.input_path):
            is_pdf = False  # Folder input
            base_filename = os.path.basename(req.input_path.rstrip('/'))
            if not base_filename:
                base_filename = "batch_processing"
        else:
            is_pdf = req.input_path.lower().endswith('.pdf')
            base_filename = os.path.splitext(os.path.basename(req.input_path))[0]

        page_suffix = f"_{actual_start_page}-{actual_start_page + len(images_to_process) - 1}" if is_pdf and len(
            images_to_process) > 0 else ""

        contents_det = ""
        contents = ""
        draw_images = []

        
        for i, (output, original_image) in enumerate(zip(outputs, images_to_process)):
            raw_text = output.outputs[0].text
            real_page_num = actual_start_page + i
            page_separator = f'\n\n<--- Page {real_page_num} --->\n\n'
            contents_det += raw_text + page_separator

            matches_ref, matches_images, matches_other = re_match(raw_text)

            annotated_image = draw_bounding_boxes_and_save_crops(
                original_image, matches_ref, real_page_num, req.output_path, is_pdf, base_filename
            )
            draw_images.append(annotated_image)

            processed_text = raw_text
            for idx, match_image in enumerate(matches_images):
                img_name = f"{base_filename}_{real_page_num}_{idx}.jpg" if is_pdf else f"{base_filename}_{idx}.jpg"
                processed_text = processed_text.replace(match_image[0], f'![](images/{img_name})\n')

            for match_other in matches_other:
                processed_text = processed_text.replace(match_other[0], '')

            processed_text = processed_text.replace('<｜end of sentence｜>', '').replace('\\coloneqq', ':=').replace(
                '\\eqqcolon', '=:').replace('\n\n\n\n', '\n\n').replace('\n\n\n', '\n\n')
            contents += processed_text + page_separator

        det_output_filename = os.path.join(req.output_path, f"{base_filename}{page_suffix}_det.md")
        with open(det_output_filename, "w", encoding="utf-8") as f:
            f.write(contents_det.strip())
        output_files["detailed_markdown"] = det_output_filename

        md_output_filename = os.path.join(req.output_path, f"{base_filename}{page_suffix}.md")
        with open(md_output_filename, "w", encoding="utf-8") as f:
            f.write(contents.strip())
        output_files["processed_markdown"] = md_output_filename

        if is_pdf:
            pdf_out_path = os.path.join(req.output_path, f"{base_filename}{page_suffix}_layouts.pdf")
            pil_to_pdf_img2pdf(draw_images, pdf_out_path)
            logging.info(f"✅ Saved annotated PDF to: {pdf_out_path}")
            output_files["annotated_pdf"] = pdf_out_path
        elif draw_images:
            img_out_path = os.path.join(req.output_path, f"{base_filename}_layout.jpg")
            draw_images[0].save(img_out_path)
            logging.info(f"✅ Saved annotated image to: {img_out_path}")
            output_files["annotated_image"] = img_out_path

        
        logging.info(f"✅ Background job finished. Outputs saved in: {req.output_path}")

    except Exception as e:
        status = "error"
        error_message = str(e)

        
        logging.error(f"❌ Error in background job for {req.input_path}: {e}", exc_info=True)

    finally:
        if req.webhook_url:
            logging.info(f"Sending webhook callback to: {req.webhook_url}")
            try:
                payload = {
                    "status": status,
                    "input_path": req.input_path,
                    "output_path": req.output_path,
                    "output_files": output_files,
                    "error": error_message,
                    "timestamp": time.time()
                }
                requests.post(req.webhook_url, json=payload, timeout=10)
                logging.info(f"[webhook] about to POST to -> {req.webhook_url}")
                logging.info("✅ Webhook callback sent successfully.")

            except Exception as e:
                logging.error(f"❌ Failed to send webhook callback to {req.webhook_url}: {e}", exc_info=True)

        # Force clear CUDA cache to prevent memory fragmentation
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logging.info("CUDA cache cleared after path processing job.")


# =================== API Endpoints ===================

# --- Endpoint for creating upload folder ---
@app.post("/ocr/create_folder")
async def create_upload_folder(folder_name: str = Form(...)):
    """Create a new folder in uploads directory."""
    try:
        # Sanitize folder name
        safe_folder_name = re.sub(r'[^\w\-_]', '_', folder_name)[:50].strip('_')
        if not safe_folder_name:
            safe_folder_name = "upload"

        # Create full folder path
        folder_path = os.path.join(UPLOAD_DIR, safe_folder_name)

        # Create directory if it doesn't exist
        os.makedirs(folder_path, exist_ok=True)

        logging.info(f"Created upload folder: {folder_path}")

        return {
            "status": "success",
            "folder_path": folder_path,
            "folder_name": safe_folder_name
        }

    except Exception as e:
        logging.error(f"Error creating folder: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create folder: {str(e)}")


# --- Endpoint for file upload to specific folder ---
@app.post("/ocr/upload_file_to_folder")
async def upload_file_to_folder(file: UploadFile, folder_path: str = Form(...)):
    """Upload a PDF or image file to a specific folder on the server."""
    try:
        # Validate folder path
        if not folder_path.startswith(UPLOAD_DIR):
            raise HTTPException(status_code=403, detail="Access to this directory is not allowed")

        if not os.path.exists(folder_path):
            raise HTTPException(status_code=404, detail=f"Folder not found: {folder_path}")

        # Validate file type
        allowed_extensions = ['.pdf', '.png', '.jpg', '.jpeg', '.bmp', '.webp']
        file_extension = os.path.splitext(file.filename)[1].lower()

        if file_extension not in allowed_extensions:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_extension}. Allowed types: {', '.join(allowed_extensions)}")

        # Sanitize filename
        safe_filename = file.filename
        if re.search(r'\s', safe_filename):
            safe_filename = re.sub(r'\s+', '-', safe_filename)

        file_path = os.path.join(folder_path, safe_filename)

        # Save the file
        file_content = await file.read()
        with open(file_path, "wb") as f:
            f.write(file_content)

        logging.info(f"File uploaded and saved to: {file_path}")

        return {
            "status": "success",
            "filename": safe_filename,
            "file_path": file_path,
            "original_filename": file.filename
        }

    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


# --- Endpoint for file upload and save ---
@app.post("/ocr/upload_file")
async def upload_file(file: UploadFile):
    """Upload a PDF or image file to the server and return the saved file path."""
    try:
        # Validate file type
        allowed_extensions = ['.pdf', '.png', '.jpg', '.jpeg', '.bmp', '.webp']
        file_extension = os.path.splitext(file.filename)[1].lower()

        if file_extension not in allowed_extensions:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_extension}. Allowed types: {', '.join(allowed_extensions)}")

        # Generate unique filename to avoid conflicts
        timestamp = int(time.time())
        safe_filename = f"{timestamp}_{file.filename}"
        if re.search(r'\s', safe_filename):
            safe_filename = re.sub(r'\s+', '-', safe_filename)

        file_path = os.path.join(UPLOAD_DIR, safe_filename)

        # Save the file
        file_content = await file.read()
        with open(file_path, "wb") as f:
            f.write(file_content)

        logging.info(f"File uploaded and saved to: {file_path}")

        return {
            "status": "success",
            "filename": safe_filename,
            "file_path": file_path,
            "original_filename": file.filename
        }

    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


# --- Endpoint for downloading processed results as zip ---
@app.get("/ocr/download_results")
async def download_results(folder_path: str, zip_name: Optional[str] = None):
    """Download processed results as a zip file."""
    try:
        # URL decode the folder path to handle Chinese characters
        decoded_path = urllib.parse.unquote(folder_path)

        # Validate that the folder path is within allowed directories
        if not decoded_path.startswith(CHAT_OUTPUT_DIR):
            raise HTTPException(status_code=403, detail="Access to this directory is not allowed")

        # Check if the decoded path exists
        if not os.path.exists(decoded_path):
            raise HTTPException(status_code=404, detail=f"Folder not found: {decoded_path}")

        if not os.path.isdir(decoded_path):
            raise HTTPException(status_code=400, detail=f"Path is not a directory: {decoded_path}")

        # Generate zip filename if not provided
        if not zip_name:
            folder_name = os.path.basename(decoded_path.rstrip('/'))
            # Remove all non-ASCII characters (including Chinese)
            safe_folder_name = re.sub(r'[^\x00-\x7F]', '_', folder_name)
            # Remove remaining problematic characters
            safe_folder_name = re.sub(r'[<>:"/\\|?*]', '_', safe_folder_name)
            if not safe_folder_name:
                safe_folder_name = "ocr_results"
            zip_name = f"{safe_folder_name}_results.zip"

        logging.info(f"Creating zip for folder: {decoded_path}")
        return create_zip_from_folder(decoded_path, zip_name)

    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error creating zip file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create zip file: {str(e)}")


# --- Endpoint for n8n and file-based automation ---
@app.post("/ocr/process_path")
async def ocr_process_path(request: PathProcessingRequest, background_tasks: BackgroundTasks):
    logging.info(f"Input path: {request.input_path}")
    logging.info(f"Starting background task")

    # Start background task
    background_tasks.add_task(do_path_processing, request)

    return {
        "status": "processing_started",
        "input_path": request.input_path,
        "output_path": request.output_path
    }




# --- Endpoint for interactive file uploads ---
@app.post("/ocr/process_upload")
async def ocr_process_upload(file: UploadFile, config_json: str = Form('{}')):
    try:
        try:
            config = OCRConfig.parse_obj(json.loads(config_json))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid config_json: {e}")

        file_content = await file.read()
        images_to_process = []
        actual_start_page = 1  # Default for single images or if PDF processing fails before returning a start page

        if file.content_type == "application/pdf":
            try:
                # pdf_to_images now returns a tuple (images, actual_start_page)
                images_to_process, actual_start_page = pdf_to_images(file_content, config.pdf_config.first_page,
                                                                     config.pdf_config.last_page)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to process PDF: {e}")
        elif file.content_type and file.content_type.startswith("image/"):
            images_to_process.append(Image.open(io.BytesIO(file_content)).convert("RGB"))
        else:
            raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

        if not images_to_process:
            raise HTTPException(status_code=400, detail="No images could be extracted from the uploaded file.")

        # Correctly format the prompt to ensure exactly one <image> placeholder
        user_prompt = config.prompt
        if "<image>" not in user_prompt:
            prompt_with_placeholder = f"<image>\n{user_prompt}"
        else:
            prompt_with_placeholder = user_prompt

        batch_inputs = [{"prompt": prompt_with_placeholder, "multi_modal_data": {
            "image": ocr_processor.tokenize_with_images(images=[img], conversation=prompt_with_placeholder, bos=True,
                                                        eos=True, cropping=CROP_MODE)}} for img in images_to_process]

        sampling_params = SamplingParams(temperature=config.sampling_params.temperature,
                                         max_tokens=config.sampling_params.max_tokens, logits_processors=[
                NoRepeatNGramLogitsProcessor(ngram_size=20, window_size=50)], skip_special_tokens=False)
        outputs = llm.generate(batch_inputs, sampling_params)

        results = []
        # Use the actual_start_page for correct labeling
        for i, output in enumerate(outputs):
            raw_text = output.outputs[0].text
            cleaned_text = cleanup_model_output(raw_text)
            results.append({
                "page_number": actual_start_page + i,
                "text": cleaned_text
            })
        return {"results": results}
    finally:
        # Force clear CUDA cache to prevent memory fragmentation
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logging.info("CUDA cache cleared after upload processing.")


# --- Endpoints for Open-WebUI Compatibility ---
@app.get("/v1/models")
async def list_models():
    return {"object": "list",
            "data": [{"id": "deepseek-ocr", "object": "model", "created": int(time.time()), "owned_by": "deepseek"}]}


@app.post("/v1/chat/completions")
async def chat_completions(body: ChatCompletionReq):
    image = None
    text_prompt = ""

    if not body.messages:
        raise HTTPException(status_code=400, detail="No messages provided")

    last_msg = body.messages[-1]

    if isinstance(last_msg.content, str):
        text_prompt = last_msg.content
        image = _extract_image_from_uri(text_prompt)
    elif isinstance(last_msg.content, list):
        for part in last_msg.content:
            if part.type == "text":
                text_prompt += part.text
            elif part.type == "image_url":
                if image is not None:
                    logging.warning("Multiple images detected, but only the first one will be used.")
                    continue

                image_url_data = part.image_url.get("url")
                image = _extract_image_from_uri(image_url_data)

    if image is None:
        # If no image is found, return a regular chat message asking the user to upload one.
        if body.stream:
            async def stream_error_generator():
                chunk_id = f"chatcmpl-{uuid.uuid4()}"
                created_time = int(time.time())
                error_message = "Please upload an image for OCR processing."

                # Chunk 1: Role
                yield f"data: {ChatCompletionChunk(id=chunk_id, created=created_time, model=body.model, choices=[ChatCompletionChoiceDelta(index=0, delta=DeltaMessage(role='assistant'))]).model_dump_json(exclude_none=True)}\n\n"

                # Chunk 2: Content
                yield f"data: {ChatCompletionChunk(id=chunk_id, created=created_time, model=body.model, choices=[ChatCompletionChoiceDelta(index=0, delta=DeltaMessage(content=error_message))]).model_dump_json(exclude_none=True)}\n\n"

                # Chunk 3: Finish reason
                yield f"data: {ChatCompletionChunk(id=chunk_id, created=created_time, model=body.model, choices=[ChatCompletionChoiceDelta(index=0, delta=DeltaMessage(), finish_reason='stop')]).model_dump_json(exclude_none=True)}\n\n"

                yield "data: [DONE]\n\n"

            return StreamingResponse(stream_error_generator(), media_type="text/event-stream")
        else:
            return ChatCompletionResp(model=body.model, choices=[
                Choice(index=0, message=ChatCompletionMessage(content="Please upload an image for OCR processing."),
                       finish_reason="stop")], usage=UsageInfo(prompt_tokens=0, completion_tokens=0, total_tokens=0))

    # --- Logic to save files and prepare response URL ---
    os.makedirs(CHAT_OUTPUT_DIR, exist_ok=True)
    base_filename = f"chat_{uuid.uuid4().hex[:8]}"

    user_provided_prompt = text_prompt.strip()
    prompt = f"<image>\n{user_provided_prompt}" if user_provided_prompt else "<image>\n<|grounding|>Convert the document to markdown."

    vllm_input = {"prompt": prompt, "multi_modal_data": {
        # "image": ocr_processor.tokenize_with_images(images=[image], conversation=prompt, bos=True, eos=True,
        #                                             cropping=CROP_MODE)}}
        "image": ocr_processor.tokenize_with_images(images=[image], bos=True, eos=True, cropping=CROP_MODE)}}

    sampling_params = SamplingParams(temperature=body.temperature or 0.0, max_tokens=body.max_tokens or 4096,
                                     logits_processors=[NoRepeatNGramLogitsProcessor(ngram_size=20, window_size=50)],
                                     skip_special_tokens=False)

    outputs = llm.generate([vllm_input], sampling_params)
    output = outputs[0]
    raw_text = output.outputs[0].text
    finish_reason = output.outputs[0].finish_reason

    # --- Save annotated image and process text ---
    matches_ref, matches_images, matches_other = re_match(raw_text)

    # This function saves the cropped images in an 'images' sub-directory and returns the main annotated image
    annotated_image = draw_bounding_boxes_and_save_crops(image, matches_ref, 1, CHAT_OUTPUT_DIR, False, base_filename)

    # Save the main layout image
    annotated_filename = f"{base_filename}_layout.jpg"
    annotated_image_path = os.path.join(CHAT_OUTPUT_DIR, annotated_filename)
    annotated_image.save(annotated_image_path)
    logging.info(f"✅ Saved chat annotated image to: {annotated_image_path}")

    # --- Prepare the final rich markdown response content ---

    # 1. Process the raw_text to include cropped images with absolute URLs
    processed_text = raw_text
    # Replace image references with absolute URLs
    for idx, match_image in enumerate(matches_images):
        img_name = f"{base_filename}_{idx}.jpg"
        img_url = f"{BACKEND_BASE_URL}/outputs/images/{img_name}"
        processed_text = processed_text.replace(match_image[0], f'![sub-image {idx}]({img_url})\n')

    # Remove other non-image reference blocks
    for match_other in matches_other:
        processed_text = processed_text.replace(match_other[0], '')

    # Final cleanup of special tokens and formatting
    processed_text = processed_text.replace('<｜end of sentence｜>', '').replace('\\coloneqq', ':=').replace('\\eqqcolon',
                                                                                                           '=:').replace(
        '\n\n\n\n', '\n\n').replace('\n\n\n', '\n\n').strip()

    # 2. Create the URL for the main annotated image
    main_image_url = f"{BACKEND_BASE_URL}/outputs/{annotated_filename}"

    # 3. Combine processed text (with cropped images) and the main annotated image
    final_content = f"{processed_text}\n\n![Annotated Image]({main_image_url})"

    # --- End of New Logic ---

    prompt_tokens = len(output.prompt_token_ids)
    completion_tokens = len(output.outputs[0].token_ids)
    usage = UsageInfo(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
                      total_tokens=prompt_tokens + completion_tokens)

    if body.stream:
        async def stream_generator():
            chunk_id = f"chatcmpl-{uuid.uuid4()}"
            created_time = int(time.time())

            # First chunk: send role
            yield f"data: {ChatCompletionChunk(id=chunk_id, created=created_time, model=body.model, choices=[ChatCompletionChoiceDelta(index=0, delta=DeltaMessage(role='assistant'))]).model_dump_json(exclude_none=True)}\n\n"

            # Second chunk: send the entire rich content
            if final_content:
                yield f"data: {ChatCompletionChunk(id=chunk_id, created=created_time, model=body.model, choices=[ChatCompletionChoiceDelta(index=0, delta=DeltaMessage(content=final_content))]).model_dump_json(exclude_none=True)}\n\n"

            # Final chunk: signal completion and include usage stats
            final_chunk = ChatCompletionChunk(
                id=chunk_id,
                created=created_time,
                model=body.model,
                choices=[ChatCompletionChoiceDelta(index=0, delta=DeltaMessage(), finish_reason=finish_reason)],
                usage=usage
            )
            yield f"data: {final_chunk.model_dump_json(exclude_none=True)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(stream_generator(), media_type="text/event-stream")
    else:
        # Non-streaming response
        choice = Choice(index=0, message=ChatCompletionMessage(content=final_content), finish_reason=finish_reason)
        return ChatCompletionResp(model=body.model, choices=[choice], usage=usage)


# =================== Main Execution ===================

if __name__ == "__main__":
    import uvicorn

    print("\n🚀  Enhanced DeepSeek-OCR API is running. ✅")
    print("🔗 Endpoints available:")
    print("  - OpenAI compatible: POST /v1/chat/completions (for Open-WebUI)")
    print("  - File upload:       POST /ocr/upload_file (upload files to server)")
    print("  - Download results:  GET /ocr/download_results (download zip of processed results)")
    print("  - Path-based OCR:    POST /ocr/process_path (for n8n, automation)")
    print("  - Upload-based OCR:  POST /ocr/process_upload (for interactive testing)")
    print(f"👉  Local:     http://127.0.0.1:8000/docs")

    uvicorn.run(app, host="0.0.0.0", port=8000)
