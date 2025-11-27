import re
import unicodedata
import tkinter as tk
from tkinter import messagebox, Frame, Label, Button, Text, filedialog, Entry
from tkinter import ttk  # Import for Notebook
import tkinter.font as tkFont
from PIL import Image, ImageTk, ImageGrab
import requests
import base64
import io
import threading
import json
import platform
import time
import datetime
import os


# ---------- CORE PROCESSING FUNCTIONS ----------
def normalize_math_chars(text):
    """Converts Unicode math variables to plain characters wrapped in $...$"""

    def convert_char(match):
        original_text = match.group(0)
        normalized_text = unicodedata.normalize('NFKD', original_text)
        normalized_text = normalized_text.replace("−", "-")
        return f"${normalized_text}$"

    math_unicode_pattern = r'[\U0001D434-\U0001D467\U0001D6A8-\U0001D6E1\U0001D7EC-\U0001D7F6]+(?:[^\\]+)?'
    text = re.sub(math_unicode_pattern, convert_char, text)
    return text


def convert_latex(text):
    """Basic LaTeX conversion"""
    text = re.sub(r'\\\[([\s\S]*?)\\\]', r'$\1$', text)
    text = re.sub(r'\\\(([\s\S]*?)\\\)', r'$\1', text)
    text = normalize_math_chars(text)
    return text


# ---------- UI HELPER FUNCTIONS ----------
def copy_to_clipboard():
    result_text = output_text.get("1.0", tk.END).strip()
    if result_text:
        root.clipboard_clear()
        root.clipboard_append(result_text)
        messagebox.showinfo("Success", "Result copied to clipboard!")
    else:
        messagebox.showwarning("Warning", "No text to copy.")


def convert_action():
    input_text_value = input_text.get("1.0", tk.END).strip()
    if input_text_value:
        converted = convert_latex(input_text_value)
        output_text.delete("1.0", tk.END)
        output_text.insert(tk.END, converted)
        output_text.see("1.0")
    else:
        messagebox.showwarning("Warning", "Please input some text to convert.")


def clear_input():
    input_text.delete("1.0", tk.END)


def select_all(event):
    event.widget.tag_add("sel", "1.0", "end")
    return 'break'


# ---------- IMAGE OCR ----------
pasted_image = None
photo = None


def paste_image():
    """Pastes an image from the clipboard and displays it."""
    global pasted_image, photo
    try:
        img = ImageGrab.grabclipboard()
        if isinstance(img, Image.Image):
            pasted_image = img
            display_img = pasted_image.copy()
            display_img.thumbnail((image_label.winfo_width() - 10, image_label.winfo_height() - 10))
            photo = ImageTk.PhotoImage(display_img)
            image_label.config(image=photo, text="")
            image_label.image = photo
        elif img:
            messagebox.showinfo("Info", "Clipboard does not contain an image.")
        else:
            messagebox.showwarning("Warning", "No image found on clipboard.")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to paste image: {e}")


def run_image_ocr():
    """Prepares and runs the OCR for the pasted image."""
    if pasted_image is None:
        messagebox.showwarning("Warning", "Please paste an image first.")
        return

    prompt = prompt_text.get("1.0", tk.END).strip()
    if not prompt:
        prompt = "<|grounding|>Convert the document to markdown."

    ocr_button.config(state=tk.DISABLED, text="Processing...")
    thread = threading.Thread(target=api_call_image_ocr, args=(pasted_image, prompt))
    thread.start()


def api_call_image_ocr(image, prompt):
    """Sends the image to the DeepSeek OCR API."""
    try:
        buffered = io.BytesIO()
        image.convert("RGB").save(buffered, format="JPEG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        data_uri = f"data:image/jpeg;base64,{img_str}"

        payload = {
            "model": "deepseek-ocr",
            "messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
                                                      {"type": "image_url", "image_url": {"url": data_uri}}]}],
            "stream": False
        }

        response = requests.post("http://jiang3090_4.xungejiang.com:8000/v1/chat/completions", json=payload, timeout=120)
        response.raise_for_status()
        result = response.json()
        ocr_text = result['choices'][0]['message']['content']
        root.after(0, update_ui_with_ocr_result, ocr_text)
    except requests.exceptions.RequestException as e:
        root.after(0, lambda: messagebox.showerror("Error",
                                                   f"API request failed: {e}\n\nIs the flexible_app.py server running?"))
    except Exception as e:
        root.after(0, lambda: messagebox.showerror("Error", f"An error occurred during OCR: {e}"))
    finally:
        root.after(0, lambda: ocr_button.config(state=tk.NORMAL, text="DeepSeek OCR!"))


def update_ui_with_ocr_result(text):
    """Updates the input box with OCR result and triggers conversion."""
    input_text.delete("1.0", tk.END)
    input_text.insert(tk.END, text)
    convert_action()


# ---------- HELPER FUNCTIONS ----------
def generate_unique_output_path(filename=None):
    """Generate a unique output path based on current timestamp and optional filename."""
    base_output_dir = "/home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/OCR"
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    if filename:
        # Extract base filename without extension
        base_name = os.path.splitext(os.path.basename(filename))[0]
        # Remove all non-ASCII characters (including Chinese)
        clean_name = re.sub(r'[^\x00-\x7F]', '_', base_name)
        # Remove remaining problematic characters
        clean_name = re.sub(r'[^\w\-_]', '_', clean_name)
        # Ensure the name is not too long and starts with valid character
        clean_name = clean_name[:30]  # Limit length
        clean_name = clean_name.strip('_')
        if not clean_name:
            clean_name = f"result_{timestamp}"
        else:
            clean_name = f"{clean_name}_{timestamp}"
    else:
        clean_name = f"result_{timestamp}"

    unique_output_path = os.path.join(base_output_dir, clean_name)
    return unique_output_path


def update_output_path_to_unique():
    """Update the output path entry with a unique path."""
    unique_path = generate_unique_output_path()
    pdf_output_path_entry.delete(0, tk.END)
    pdf_output_path_entry.insert(0, unique_path)


# ---------- FILE UPLOAD ----------
def upload_file_to_server(file_path):
    """Upload a file to the server and update the input path entry."""
    try:
        # Store original filename for output path generation
        original_filename = os.path.basename(file_path)

        # Show progress dialog
        progress_window = tk.Toplevel(root)
        progress_window.title("Uploading...")
        progress_window.geometry("300x100")
        progress_window.transient(root)
        progress_window.grab_set()

        label = tk.Label(progress_window, text="Uploading file to server...")
        label.pack(pady=10)

        progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
        progress_bar.pack(pady=10, padx=20, fill='x')
        progress_bar.start(10)

        def upload_in_background():
            try:
                with open(file_path, 'rb') as f:
                    files = {'file': (original_filename, f, 'application/octet-stream')}
                    response = requests.post("http://jiang3090_4.xungejiang.com:8000/ocr/upload_file",
                                           files=files, timeout=120)

                response.raise_for_status()
                result = response.json()

                # Update UI in main thread with original filename
                root.after(0, lambda: update_input_after_upload(result.get('file_path', ''), progress_window, original_filename))

            except Exception as upload_error:
                error_message = str(upload_error)
                root.after(0, lambda err=error_message: show_upload_error(err, progress_window))

        # Start upload in background thread
        thread = threading.Thread(target=upload_in_background)
        thread.daemon = True
        thread.start()

    except Exception as upload_start_error:
        messagebox.showerror("Upload Error", f"Failed to start upload: {upload_start_error}")


def upload_folder_to_server(folder_path):
    """Upload all PDF/image files from a folder (without processing)."""
    import glob

    try:
        # Find all PDF and image files in the folder
        file_patterns = ['*.pdf', '*.PDF', '*.png', '*.PNG', '*.jpg', '*.JPG', '*.jpeg', '*.JPEG', '*.bmp', '*.BMP', '*.webp', '*.WEBP']
        files = []
        for pattern in file_patterns:
            files.extend(glob.glob(os.path.join(folder_path, pattern)))

        if not files:
            messagebox.showwarning("No Files Found", f"No supported files found in:\n{folder_path}")
            return

        # Show upload dialog
        progress_window = tk.Toplevel(root)
        progress_window.title("Uploading Files...")
        progress_window.geometry("400x150")
        progress_window.transient(root)
        progress_window.grab_set()

        label = tk.Label(progress_window, text=f"Uploading {len(files)} files...")
        label.pack(pady=10)

        progress_bar = ttk.Progressbar(progress_window, mode='determinate', maximum=len(files))
        progress_bar.pack(pady=10, padx=20, fill='x')

        status_label = tk.Label(progress_window, text="Starting upload...")
        status_label.pack(pady=(0, 10))

        uploaded_files = []
        failed_files = []

        def upload_in_background():
            # Upload all files
            for i, file_path in enumerate(files):
                try:
                    root.after(0, lambda idx=i+1, total=len(files), fname=os.path.basename(file_path):
                              status_label.config(text=f"Uploading {idx}/{total}: {fname}"))
                    root.after(0, lambda idx=i: progress_bar.config(value=idx))

                    # Upload file
                    filename = os.path.basename(file_path)
                    with open(file_path, 'rb') as f:
                        files_data = {'file': (filename, f, 'application/octet-stream')}
                        response = requests.post("http://jiang3090_4.xungejiang.com:8000/ocr/upload_file",
                                               files=files_data, timeout=120)

                    response.raise_for_status()
                    result = response.json()
                    uploaded_files.append({
                        'original_filename': filename,
                        'server_path': result.get('file_path', ''),
                        'original_path': file_path
                    })

                except Exception as e:
                    failed_files.append({
                        'filename': os.path.basename(file_path),
                        'error': f"Upload failed: {str(e)}"
                    })

            # Show upload results and update UI
            root.after(0, lambda: show_folder_upload_results(uploaded_files, failed_files, progress_window))

        # Start upload in background thread
        thread = threading.Thread(target=upload_in_background)
        thread.daemon = True
        thread.start()

    except Exception as e:
        messagebox.showerror("Error", f"Failed to process folder: {e}")


def show_folder_upload_results(uploaded_files, failed_files, progress_window):
    """Show results of folder upload and update UI."""
    progress_window.destroy()

    if failed_files:
        failed_msg = "\n".join([f"• {f['filename']}: {f['error']}" for f in failed_files[:5]])
        if len(failed_files) > 5:
            failed_msg += f"\n... and {len(failed_files) - 5} more files"
        messagebox.showwarning("Upload Partially Failed",
                              f"Successfully uploaded: {len(uploaded_files)} files\n"
                              f"Failed to upload: {len(failed_files)} files\n\n"
                              f"Failed files:\n{failed_msg}")

    if not uploaded_files:
        messagebox.showerror("Upload Failed", "No files were successfully uploaded.")
        return

    # Show file selection for processing
    selection_window = tk.Toplevel(root)
    selection_window.title("Select File to Process")
    selection_window.geometry("700x450")
    selection_window.transient(root)
    selection_window.grab_set()

    # Add instruction label
    instruction_label = tk.Label(selection_window, text=f"Successfully uploaded {len(uploaded_files)} files.\n\nSelect a file to process:")
    instruction_label.pack(pady=10)

    # Create listbox with scrollbar
    list_frame = tk.Frame(selection_window)
    list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    scrollbar = tk.Scrollbar(list_frame)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    file_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
    file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.config(command=file_listbox.yview)

    # Add files to listbox
    for file_info in uploaded_files:
        filename = file_info['original_filename']
        # Get file size if possible
        try:
            file_size = os.path.getsize(file_info['original_path']) / (1024 * 1024)  # Size in MB
            file_listbox.insert(tk.END, f"{filename} ({file_size:.1f} MB)")
        except:
            file_listbox.insert(tk.END, f"{filename}")

    # Bind double-click to select and process
    def on_double_click(event=None):
        if event is None:
            return
        selection_index = file_listbox.curselection()
        if selection_index:
            file_info = uploaded_files[selection_index[0]]
            selection_window.destroy()
            update_input_after_upload(file_info['server_path'], None, file_info['original_filename'])

    file_listbox.bind('<Double-1>', on_double_click)

    # Add buttons
    button_frame = tk.Frame(selection_window)
    button_frame.pack(pady=10)

    def select_and_process():
        selection_index = file_listbox.curselection()
        if selection_index:
            file_info = uploaded_files[selection_index[0]]
            selection_window.destroy()
            update_input_after_upload(file_info['server_path'], None, file_info['original_filename'])
        else:
            messagebox.showwarning("No Selection", "Please select a file to process.")

    tk.Button(button_frame, text="Process Selected", command=select_and_process).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Cancel", command=selection_window.destroy).pack(side=tk.LEFT, padx=5)

    # Add note
    note_label = tk.Label(selection_window, text="Tip: Double-click a file to select it for processing", fg="gray")
    note_label.pack(pady=5)

    # Auto-select first file
    if uploaded_files:
        file_listbox.selection_set(0)
        file_listbox.activate(0)
        file_listbox.see(0)

    # Generate unique output path for batch processing
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_output_path = f"{CHAT_OUTPUT_DIR}/batch_upload_{timestamp}"
    pdf_output_path_entry.delete(0, tk.END)
    pdf_output_path_entry.insert(0, batch_output_path)


def update_ui_after_folder_upload(server_folder_name, server_folder_path, uploaded_files, failed_files, progress_window):
    """Update UI after folder upload completion."""
    progress_window.destroy()

    if failed_files:
        failed_msg = "\n".join([f"• {f['filename']}: {f['error']}" for f in failed_files[:5]])
        if len(failed_files) > 5:
            failed_msg += f"\n... and {len(failed_files) - 5} more files"
        messagebox.showwarning("Upload Partially Failed",
                              f"Successfully uploaded: {len(uploaded_files)} files\n"
                              f"Failed to upload: {len(failed_files)} files\n\n"
                              f"Failed files:\n{failed_msg}")

    if not uploaded_files:
        messagebox.showerror("Upload Failed", "No files were successfully uploaded.")
        return

    # Update input path with the actual server folder path
    pdf_input_path_entry.delete(0, tk.END)
    pdf_input_path_entry.insert(0, server_folder_path)

    # Generate unique output path for batch processing
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_output_path = f"{CHAT_OUTPUT_DIR}/{server_folder_name}_{timestamp}"
    pdf_output_path_entry.delete(0, tk.END)
    pdf_output_path_entry.insert(0, batch_output_path)

    # Show success message
    messagebox.showinfo("Upload Complete",
                       f"✅ Successfully uploaded {len(uploaded_files)} files to server!\n\n"
                       f"Input path: {server_folder_path}\n"
                       f"Output path: {batch_output_path}\n\n"
                       f"Click 'DeepSeek OCR!' to process all files.")


def update_input_after_upload(server_file_path, progress_window, original_filename=None):
    """Update the input path entry after successful upload."""
    progress_window.destroy()
    pdf_input_path_entry.delete(0, tk.END)
    pdf_input_path_entry.insert(0, server_file_path)

    # Auto-generate unique output path after successful upload based on filename
    unique_path = generate_unique_output_path(original_filename)
    pdf_output_path_entry.delete(0, tk.END)
    pdf_output_path_entry.insert(0, unique_path)

    messagebox.showinfo("Upload Success", f"File uploaded successfully to server!\nPath: {server_file_path}\n\nUnique output path generated:\n{unique_path}")


def show_upload_error(error_msg, progress_window):
    """Show upload error message."""
    progress_window.destroy()
    messagebox.showerror("Upload Error", f"Failed to upload file to server: {error_msg}")


def download_results():
    """Download the processed results as a zip file from the server."""
    output_path = pdf_output_path_entry.get().strip()

    if not output_path:
        messagebox.showwarning("Warning", "Output folder path is not set.")
        return

    # Confirm with user before downloading
    result = messagebox.askyesno(
        "Confirm Download",
        f"Download all results from server folder:\n{output_path}\n\nThis may take a while if there are many files."
    )

    if not result:
        return

    try:
        # Show progress dialog
        progress_window = tk.Toplevel(root)
        progress_window.title("Downloading...")
        progress_window.geometry("350x120")
        progress_window.transient(root)
        progress_window.grab_set()

        label = tk.Label(progress_window, text="Downloading and compressing results...")
        label.pack(pady=10)

        progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
        progress_bar.pack(pady=10, padx=20, fill='x')
        progress_bar.start(10)

        status_label = tk.Label(progress_window, text="Connecting to server...")
        status_label.pack(pady=(0, 10))

        def download_in_background():
            try:
                # Update status
                root.after(0, lambda: status_label.config(text="Connecting to server..."))

                # Prepare the download URL with proper encoding for Chinese characters
                import urllib.parse
                # Use safe encoding that preserves Chinese characters
                encoded_path = urllib.parse.quote(output_path, safe='')
                download_url = f"http://jiang3090_4.xungejiang.com:8000/ocr/download_results?folder_path={encoded_path}"

                # Generate zip filename based on output folder name
                folder_name = os.path.basename(output_path.rstrip('/'))
                if not folder_name:
                    folder_name = "ocr_results"

                # Create safe zip filename (remove problematic characters for Windows)
                safe_folder_name = re.sub(r'[<>:"/\\|?*]', '_', folder_name)
                zip_filename = f"{safe_folder_name}_results.zip"

                # Update status
                root.after(0, lambda: status_label.config(text="Downloading from server..."))

                response = requests.get(download_url, timeout=300)  # 5 minutes timeout for large files

                if response.status_code == 200:
                    # Update status
                    root.after(0, lambda: status_label.config(text="Preparing to save..."))

                    # Ask user where to save the zip file
                    save_path = filedialog.asksaveasfilename(
                        title="Save Results",
                        initialfile=zip_filename,
                        defaultextension=".zip",
                        filetypes=[("Zip files", "*.zip"), ("All files", "*.*")]
                    )

                    if save_path:
                        # Update status
                        root.after(0, lambda: status_label.config(text="Saving to local file..."))

                        with open(save_path, 'wb') as f:
                            f.write(response.content)

                        # Update UI in main thread
                        file_size_mb = len(response.content) / (1024 * 1024)
                        success_msg = f"Results downloaded successfully!\nSaved to: {save_path}\nFile size: {file_size_mb:.2f} MB"
                        root.after(0, lambda: show_download_success(success_msg, progress_window))
                    else:
                        # User cancelled save dialog
                        root.after(0, lambda: progress_window.destroy())
                else:
                    if response.status_code == 404:
                        error_msg = f"No results found in the output folder.\nThe folder may not exist yet or may be empty.\n\nPath: {output_path}"
                    else:
                        error_msg = f"Server returned status code: {response.status_code}\n{response.text}"
                    root.after(0, lambda: show_download_error(error_msg, progress_window))

            except Exception as download_error:
                error_msg = f"Download failed:\n{str(download_error)}"
                root.after(0, lambda err=error_msg: show_download_error(err, progress_window))

        # Start download in background thread
        thread = threading.Thread(target=download_in_background)
        thread.daemon = True
        thread.start()

    except Exception as download_start_error:
        messagebox.showerror("Download Error", f"Failed to start download: {download_start_error}")


def show_download_success(message, progress_window):
    """Show download success message."""
    progress_window.destroy()
    messagebox.showinfo("Download Success", message)


def show_download_error(error_msg, progress_window):
    """Show download error message."""
    progress_window.destroy()
    messagebox.showerror("Download Error", error_msg)


# ---------- PDF DOCUMENT PROCESSING ----------
def rename_files_in_path(path):
    """
    Renames files with whitespace in their names at the given path.
    If path is a directory, scans all files within it.
    If path is a file, checks and renames only that file.
    Returns the potentially new path of the file, or the original directory path.
    """
    # if not os.path.exists(path):
    #     messagebox.showwarning("Warning", f"Input path does not exist: {path}")
    #     return path

    try:
        if os.path.isdir(path):
            # It's a directory, scan and rename files inside
            for filename in os.listdir(path):
                if re.search(r'\s', filename):
                    old_file_path = os.path.join(path, filename)
                    new_filename = re.sub(r'\s+', '-', filename)
                    new_file_path = os.path.join(path, new_filename)

                    if os.path.exists(new_file_path):
                        print(f"Skipping rename: target '{new_file_path}' already exists.")
                        continue

                    os.rename(old_file_path, new_file_path)
            return path  # Return original directory path

        elif os.path.isfile(path):
            # It's a single file
            directory, filename = os.path.split(path)
            if re.search(r'\s', filename):
                new_filename = re.sub(r'\s+', '-', filename)
                new_path = os.path.join(directory, new_filename)

                if os.path.exists(new_path):
                    print(f"Skipping rename: target '{new_path}' already exists.")
                    return path  # Return original path if target exists

                os.rename(path, new_path)
                return new_path  # Return the NEW path
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred during file renaming: {e}")
        return path

    return path  # Return original path if no changes were needed


def browse_input_file():
    file_path = filedialog.askopenfilename(
        title="Select a PDF or Image File",
        filetypes=[
            ("Processable Files", "*.pdf *.png *.jpg *.jpeg *.bmp *.webp"),
            ("PDF Files", "*.pdf"),
            ("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp")
        ]
    )
    if file_path:
        upload_file_to_server(file_path)


def browse_input_folder():
    """Select folder, upload all files to server, and show server path."""
    import glob

    folder_path = filedialog.askdirectory(title="Select a Folder with PDFs/Images")
    if not folder_path:
        return

    # Find all PDF and image files in the folder
    file_patterns = ['*.pdf', '*.PDF', '*.png', '*.PNG', '*.jpg', '*.JPG', '*.jpeg', '*.JPEG', '*.bmp', '*.BMP', '*.webp', '*.WEBP']
    files = []
    for pattern in file_patterns:
        files.extend(glob.glob(os.path.join(folder_path, pattern)))

    if not files:
        messagebox.showwarning("No Files Found", f"No supported files found in:\n{folder_path}")
        return

    # Show upload progress dialog
    progress_window = tk.Toplevel(root)
    progress_window.title("Uploading Files...")
    progress_window.geometry("400x150")
    progress_window.transient(root)
    progress_window.grab_set()

    label = tk.Label(progress_window, text=f"Uploading {len(files)} files...")
    label.pack(pady=10)

    progress_bar = ttk.Progressbar(progress_window, mode='determinate', maximum=len(files))
    progress_bar.pack(pady=10, padx=20, fill='x')

    status_label = tk.Label(progress_window, text="Starting upload...")
    status_label.pack(pady=(0, 10))

    uploaded_files = []
    failed_files = []

    def upload_in_background():
        # Create server folder name
        import time
        timestamp = int(time.time())
        folder_name = os.path.basename(folder_path.rstrip('/'))
        safe_folder_name = re.sub(r'[^\w\-_]', '_', folder_name)[:30].strip('_')
        if not safe_folder_name:
            safe_folder_name = "upload"
        server_folder_name = f"{timestamp}_{safe_folder_name}"

        # Create folder on server first
        try:
            root.after(0, lambda: status_label.config(text="Creating server folder..."))

            folder_response = requests.post(
                "http://jiang3090_4.xungejiang.com:8000/ocr/create_folder",
                data={'folder_name': server_folder_name},
                timeout=30
            )
            folder_response.raise_for_status()
            folder_result = folder_response.json()
            server_folder_path = folder_result.get('folder_path', '')

        except Exception as e:
            root.after(0, lambda: update_ui_after_folder_upload(server_folder_name, '',
                             [{'filename': 'folder_creation', 'error': f"Failed to create server folder: {str(e)}"}],
                             progress_window))
            return

        # Upload all files to the new folder
        for i, file_path in enumerate(files):
            try:
                root.after(0, lambda idx=i+1, total=len(files), fname=os.path.basename(file_path):
                          status_label.config(text=f"Uploading {idx}/{total}: {fname}"))
                root.after(0, lambda idx=i: progress_bar.config(value=idx))

                # Upload file to specific folder
                filename = os.path.basename(file_path)
                with open(file_path, 'rb') as f:
                    files_data = {'file': (filename, f, 'application/octet-stream')}
                    data = {'folder_path': server_folder_path}
                    response = requests.post("http://jiang3090_4.xungejiang.com:8000/ocr/upload_file_to_folder",
                                           files=files_data, data=data, timeout=120)

                response.raise_for_status()
                result = response.json()
                uploaded_files.append(result.get('file_path', ''))

            except Exception as e:
                failed_files.append({
                    'filename': os.path.basename(file_path),
                    'error': f"Upload failed: {str(e)}"
                })

        # Update UI with server path
        root.after(0, lambda: update_ui_after_folder_upload(server_folder_name, server_folder_path, uploaded_files, failed_files, progress_window))

    # Start upload in background thread
    thread = threading.Thread(target=upload_in_background)
    thread.daemon = True
    thread.start()


def browse_output_folder():
    # Generate unique server output path
    update_output_path_to_unique()
    current_path = pdf_output_path_entry.get()
    messagebox.showinfo("Info", f"Output folder set to unique path:\n{current_path}")


def run_pdf_processing():
    """Prepares and runs the PDF processing via API after sanitizing filenames."""
    input_path_raw = pdf_input_path_entry.get().strip()
    output_path = pdf_output_path_entry.get().strip()

    if not input_path_raw or not output_path:
        messagebox.showwarning("Warning", "Please provide both input path and output folder path.")
        return

    # --- Automatically rename files before processing ---
    input_path = rename_files_in_path(input_path_raw)
    # Update the UI entry with the potentially new path
    pdf_input_path_entry.delete(0, tk.END)
    pdf_input_path_entry.insert(0, input_path)
    # --- End of auto-rename logic ---

    start_page_str = pdf_start_page_entry.get().strip()
    end_page_str = pdf_end_page_entry.get().strip()
    prefix_str = pdf_prefix_entry.get().strip()

    try:
        prefix = int(prefix_str) if prefix_str else 0
        first_page = int(start_page_str) + prefix if start_page_str else None
        last_page = int(end_page_str) + prefix if end_page_str else None
    except ValueError:
        messagebox.showwarning("Warning", "Page numbers and prefix must be integers.")
        return

    ocr_button.config(state=tk.DISABLED, text="Processing...")
    thread = threading.Thread(target=api_call_pdf_processing, args=(input_path, output_path, first_page, last_page))
    thread.start()


def api_call_pdf_processing(input_path, output_path, first_page, last_page):
    """Calls the /ocr/process_path endpoint and monitors completion."""
    try:
        payload = {
            "input_path": input_path,
            "output_path": output_path,
            "config": {
                "pdf_config": {
                    "first_page": first_page,
                    "last_page": last_page
                }
            }
        }
        response = requests.post("http://jiang3090_4.xungejiang.com:8000/ocr/process_path", json=payload, timeout=20)
        response.raise_for_status()

        res_json = response.json()
        root.after(0, lambda: messagebox.showinfo("Processing Started",
                                                  f"OCR processing has started on the server.\n\nInput: {res_json.get('input_path')}\nOutput: {res_json.get('output_path')}\n\nYou'll be notified when processing is complete."))

        # Start monitoring thread to check when processing is complete
        monitor_thread = threading.Thread(target=monitor_processing_completion, args=(output_path,))
        monitor_thread.daemon = True
        monitor_thread.start()

    except requests.exceptions.RequestException as e:
        root.after(0, lambda: messagebox.showerror("Error",
                                                   f"API request failed: {e}\n\nIs the server running?"))
    except Exception as e:
        root.after(0, lambda: messagebox.showerror("Error", f"An error occurred during PDF processing: {e}"))
    finally:
        root.after(0, lambda: ocr_button.config(state=tk.NORMAL, text="DeepSeek OCR!"))


def monitor_processing_completion(output_path):
    """Monitor the output folder and notify when processing is complete."""
    import time
    import urllib.parse

    max_wait_time = 600  # Maximum wait time: 10 minutes
    check_interval = 2   # Check every 2 seconds
    elapsed_time = 0

    while elapsed_time < max_wait_time:
        try:
            # Check if the output folder exists and has files
            encoded_path = urllib.parse.quote(output_path, safe='')
            check_url = f"http://jiang3090_4.xungejiang.com:8000/ocr/download_results?folder_path={encoded_path}"

            response = requests.get(check_url, timeout=10)

            if response.status_code == 200:
                # Processing is complete - show success notification
                root.after(0, lambda: show_processing_complete_notification(output_path))
                return
            elif response.status_code == 404:
                # Still processing
                pass
            else:
                # Other error
                root.after(0, lambda: messagebox.showwarning("Processing Status",
                                                           f"Server returned status: {response.status_code}"))
                return

        except Exception:
            # Network error or other issue, continue checking
            pass

        time.sleep(check_interval)
        elapsed_time += check_interval

    # Timeout reached
    root.after(0, lambda: messagebox.showwarning("Processing Timeout",
                                               "OCR processing is taking longer than expected. Please check the server logs."))


def show_processing_complete_notification(output_path):
    """Show notification when processing is complete."""
    result = messagebox.askyesno(
        "Processing Complete!",
        f"✅ OCR processing has finished successfully!\n\nOutput folder: {output_path}\n\nWould you like to download the results now?"
    )

    if result:
        # Auto-start download
        download_results()


# Server output directory constant (same as in api_vllm.py)
CHAT_OUTPUT_DIR = "/home/jiang/project/DeepSeek-OCR/DeepSeek-OCR-master/DeepSeek-OCR-vllm/OCR"

def show_batch_success(progress_window, save_path, file_size_mb, processed_files, failed_files):
    """Show batch processing success message"""
    progress_window.destroy()

    success_dialog = tk.Toplevel(root)
    success_dialog.title("Batch Processing Complete")
    success_dialog.geometry("500x300")
    success_dialog.resizable(False, False)

    # 居中显示
    success_dialog.transient(root)
    success_dialog.grab_set()

    frame = ttk.Frame(success_dialog, padding="20")
    frame.pack(fill=tk.BOTH, expand=True)

    # 成功图标和标题
    icon_label = ttk.Label(frame, text="✅", font=("Arial", 24))
    icon_label.pack(pady=(0, 10))

    title_label = ttk.Label(frame, text="批量处理完成!", font=("Arial", 16, "bold"))
    title_label.pack(pady=(0, 15))

    # 处理结果统计
    stats_text = f"成功处理: {len(processed_files)} 个文件\n"
    if failed_files:
        stats_text += f"处理失败: {len(failed_files)} 个文件"
    stats_label = ttk.Label(frame, text=stats_text, font=("Arial", 12))
    stats_label.pack(pady=(0, 10))

    # 文件保存信息
    save_info = f"结果已保存到:\n{save_path}\n\n文件大小: {file_size_mb:.1f} MB"
    save_label = ttk.Label(frame, text=save_info, font=("Arial", 10), wraplength=450)
    save_label.pack(pady=(0, 15))

    # 详细信息按钮（如果有失败的文件）
    button_frame = ttk.Frame(frame)
    button_frame.pack(fill=tk.X, pady=(10, 0))

    def show_details():
        details_window = tk.Toplevel(success_dialog)
        details_window.title("处理详情")
        details_window.geometry("600x400")
        details_window.transient(root)

        # 创建滚动文本框
        text_frame = ttk.Frame(details_window, padding="10")
        text_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        details_text = tk.Text(text_frame, yscrollcommand=scrollbar.set, wrap=tk.WORD)
        details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=details_text.yview)

        # 添加详细信息
        details_text.insert(tk.END, "=== 批量处理详情 ===\n\n")

        if processed_files:
            details_text.insert(tk.END, f"✅ 成功处理的文件 ({len(processed_files)} 个):\n")
            for i, file_info in enumerate(processed_files, 1):
                details_text.insert(tk.END, f"  {i}. {file_info['original_filename']}\n")
            details_text.insert(tk.END, "\n")

        if failed_files:
            details_text.insert(tk.END, f"❌ 处理失败的文件 ({len(failed_files)} 个):\n")
            for i, file_info in enumerate(failed_files, 1):
                details_text.insert(tk.END, f"  {i}. {file_info['filename']}: {file_info['error']}\n")

        details_text.config(state=tk.DISABLED)

    if failed_files:
        details_button = ttk.Button(button_frame, text="查看详情", command=show_details)
        details_button.pack(side=tk.LEFT, padx=(0, 10))

    # 关闭按钮
    close_button = ttk.Button(button_frame, text="关闭", command=success_dialog.destroy, width=10)
    close_button.pack(side=tk.RIGHT)

    # 打开文件夹按钮
    def open_folder():
        import subprocess
        import platform
        folder_path = os.path.dirname(save_path)
        try:
            if platform.system() == "Windows":
                os.startfile(folder_path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", folder_path])
            else:  # Linux
                subprocess.run(["xdg-open", folder_path])
        except Exception as e:
            messagebox.showerror("Error", f"无法打开文件夹: {e}")

    open_button = ttk.Button(button_frame, text="打开文件夹", command=open_folder)
    open_button.pack(side=tk.RIGHT, padx=(0, 10))

def show_batch_error(progress_window, error_message):
    """Show batch processing error message"""
    progress_window.destroy()
    error_dialog = tk.Toplevel(root)
    error_dialog.title("批量处理错误")
    error_dialog.geometry("450x150")
    error_dialog.resizable(False, False)

    # 居中显示
    error_dialog.transient(root)
    error_dialog.grab_set()

    frame = ttk.Frame(error_dialog, padding="20")
    frame.pack(fill=tk.BOTH, expand=True)

    # 错误图标和文字
    icon_label = ttk.Label(frame, text="❌", font=("Arial", 20))
    icon_label.pack(pady=(0, 10))

    error_label = ttk.Label(frame, text=f"批量处理失败:\n{error_message}",
                           font=("Arial", 12), foreground="darkred", wraplength=400)
    error_label.pack(pady=(0, 20))

    # 确定按钮
    ok_button = ttk.Button(frame, text="确定", command=error_dialog.destroy, width=10)
    ok_button.pack()


# ---------- OCR DISPATCHER ----------
def dispatch_ocr_action():
    """Checks the active tab and calls the appropriate OCR function."""
    selected_tab = notebook.tab(notebook.select(), "text")
    if selected_tab == "Image":
        run_image_ocr()
    elif selected_tab == "PDF":
        run_pdf_processing()


# ---------- UI SETUP ----------
root = tk.Tk()
root.title("OCR and LaTeX Converter v2.0")
root.geometry("900x800")

default_font = tkFont.Font(family="Consolas", size=12)
root.option_add("*Font", default_font)

main_frame = Frame(root)
main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# ==========================================
#               LEFT PANEL
# ==========================================
left_frame = Frame(main_frame, width=450)
left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
left_frame.pack_propagate(False)

# --- Notebook for Tabs ---
notebook = ttk.Notebook(left_frame)
notebook.pack(fill=tk.BOTH, expand=True)

# --- IMAGE TAB ---
image_tab_frame = Frame(notebook)
notebook.add(image_tab_frame, text="Image")

if platform.system() == "Darwin":  # macOS
    image_label = Label(image_tab_frame, text="Click here\n\nCommand+V to \n\npaste image", relief=tk.RIDGE, bd=2,
                        justify="center", anchor="center")
else:
    image_label = Label(image_tab_frame, text="Click here\n\nCtrl+V to \n\npaste image", relief=tk.RIDGE, bd=2,
                        justify="center", anchor="center")

# image_label = Label(image_tab_frame, text="Click here\n\nCtrl+V to \n\npaste image", relief=tk.RIDGE, bd=2,
#                     justify="center", anchor="center")
image_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
# image_label.bind("<Control-v>", lambda e: paste_image())
# image_label.bind("<Control-V>", lambda e: paste_image())

if platform.system() == "Darwin":  # macOS
    # 使用 Command+V
    image_label.bind("<Command-v>", lambda e: paste_image())
    image_label.bind("<Command-V>", lambda e: paste_image())
else:
    # 其他系统使用 Control+V
    image_label.bind("<Control-v>", lambda e: paste_image())
    image_label.bind("<Control-V>", lambda e: paste_image())

image_label.bind("<Button-1>", lambda e: e.widget.focus_set())

# --- PDF TAB ---
pdf_tab_frame = Frame(notebook)
notebook.add(pdf_tab_frame, text="PDF")

# Use a main frame with padding that will contain the grid
pdf_controls_frame = Frame(pdf_tab_frame)
pdf_controls_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=20)

# Configure grid columns. A single column that will expand.
pdf_controls_frame.columnconfigure(0, weight=1)

# --- Input Path ---
Label(pdf_controls_frame, text="Input Path (Files uploaded to server):").grid(row=0, column=0, sticky="w", pady=(5, 0))

input_frame = Frame(pdf_controls_frame)
input_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
input_frame.columnconfigure(0, weight=1)  # Entry inside this frame should expand

pdf_input_path_entry = Entry(input_frame)
pdf_input_path_entry.grid(row=0, column=0, sticky="ew")

# Frame for buttons to keep them together
input_btn_frame = Frame(input_frame)
input_btn_frame.grid(row=0, column=1, sticky="e", padx=(5, 0))
Button(input_btn_frame, text="File", command=browse_input_file).pack(side=tk.LEFT)
Button(input_btn_frame, text="Folder", command=browse_input_folder).pack(side=tk.LEFT, padx=(2, 0))

# --- Output Path ---
Label(pdf_controls_frame, text="Server Output Folder (Unique path per session):").grid(row=2, column=0, sticky="w", pady=(5, 0))

output_frame = Frame(pdf_controls_frame)
output_frame.grid(row=3, column=0, sticky="ew", pady=(0, 10))
output_frame.columnconfigure(0, weight=1)  # Entry inside this frame should expand

pdf_output_path_entry = Entry(output_frame)
pdf_output_path_entry.grid(row=0, column=0, sticky="ew")

# Frame for output buttons
output_btn_frame = Frame(output_frame)
output_btn_frame.grid(row=0, column=1, sticky="e", padx=(5, 0))
Button(output_btn_frame, text="New Path", command=browse_output_folder).pack(side=tk.LEFT)
Button(output_btn_frame, text="Download Results", command=download_results).pack(side=tk.LEFT, padx=(2, 0))

# --- Page Range ---
Label(pdf_controls_frame, text="Page Range (opt):").grid(row=4, column=0, sticky="w", pady=(5, 0))

page_frame = Frame(pdf_controls_frame)
page_frame.grid(row=5, column=0, sticky="w", pady=(0, 10))

# Prefix
Label(page_frame, text="Prefix:").grid(row=0, column=0, sticky="w", pady=(0, 2))
pdf_prefix_entry = Entry(page_frame, width=10)
pdf_prefix_entry.insert(0, "0")  # Default value
pdf_prefix_entry.grid(row=0, column=1, sticky="w", padx=(5, 0), pady=(0, 2))

# Start
Label(page_frame, text="Start:").grid(row=1, column=0, sticky="w", pady=(0, 2))
pdf_start_page_entry = Entry(page_frame, width=10)
pdf_start_page_entry.grid(row=1, column=1, sticky="w", padx=(5, 0), pady=(0, 2))

# End
Label(page_frame, text="End:").grid(row=2, column=0, sticky="w", pady=(0, 2))
pdf_end_page_entry = Entry(page_frame, width=10)
pdf_end_page_entry.grid(row=2, column=1, sticky="w", padx=(5, 0), pady=(0, 2))

# --- Unified OCR Button ---
ocr_button = Button(left_frame, text="DeepSeek OCR!", command=dispatch_ocr_action, height=2, bg="#D0E0FF")
ocr_button.pack(fill=tk.X, pady=3)

# ==========================================
#               RIGHT PANEL
# ==========================================
right_frame = Frame(main_frame, width=450)
right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
right_frame.pack_propagate(False)

# --- Prompt Area ---
Label(right_frame, text="Prompt (for Image OCR):").pack(anchor="w")
prompt_text = Text(right_frame, height=2)
prompt_text.pack(fill=tk.X)
prompt_text.insert("1.0", "<|grounding|>Convert the document to markdown.")
prompt_text.bind("<Control-a>", select_all)

# --- Input Area ---
Label(right_frame, text="Input / OCR Result:").pack(anchor="w", pady=(10, 0))
input_text = Text(right_frame, height=2)
input_text.pack(fill=tk.BOTH, expand=True)
input_text.bind("<Control-a>", select_all)

# --- Output Area ---
Label(right_frame, text="Converted LaTeX:").pack(anchor="w", pady=(10, 0))
output_text = Text(right_frame, height=2)
output_text.pack(fill=tk.BOTH, expand=True)
output_text.bind("<Control-a>", select_all)

# --- Bottom Buttons ---
bottom_button_frame = Frame(right_frame)
bottom_button_frame.pack(fill=tk.X, pady=5)
Button(bottom_button_frame, text="Clear Input", command=clear_input).pack(side=tk.LEFT)
Button(bottom_button_frame, text="Convert", command=convert_action).pack(side=tk.LEFT, padx=5)
Button(bottom_button_frame, text="Copy Result", command=copy_to_clipboard).pack(side=tk.RIGHT)

# Initialize with unique server output path
update_output_path_to_unique()

root.mainloop()