"""
OCR and LaTeX Converter v2.0 - Main Application
A modular desktop application for OCR processing and LaTeX conversion.
"""
import tkinter as tk
from tkinter import messagebox, Frame, Label, Button, filedialog, Entry
from tkinter import ttk
import tkinter.font as tkFont
import threading
import os

# Import our modular components
from app_config import (
    APP_TITLE, WINDOW_GEOMETRY, DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE,
    BUTTON_COLOR, DEFAULT_PROMPT
)
from core import convert_latex, validate_text_input
from image_processor import ImageProcessor
from api_client import APIClient
from file_processor import FileProcessor
from ui_components import (
    ProgressDialog, FileSelectionDialog, SuccessDialog, ErrorDialog,
    ImagePasteWidget, TextWidgetWithControls, PathSelectorWidget
)


class OCRApp:
    """Main application class for OCR and LaTeX Converter."""

    def __init__(self):
        # Initialize components
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry(WINDOW_GEOMETRY)

        # Set default font
        default_font = tkFont.Font(family=DEFAULT_FONT_FAMILY, size=DEFAULT_FONT_SIZE)
        self.root.option_add("*Font", default_font)

        # Initialize backend components
        self.api_client = APIClient()
        self.file_processor = FileProcessor(self.api_client)
        self.image_processor = ImageProcessor()

        # UI components
        self.ocr_button = None
        self.input_text_widget = None
        self.output_text_widget = None
        self.prompt_text_widget = None
        self.input_path_widget = None
        self.output_path_widget = None
        self.page_prefix_entry = None
        self.page_start_entry = None
        self.page_end_entry = None
        self.notebook = None

        # Setup UI
        self.setup_ui()

    def setup_ui(self):
        """Setup the main user interface."""
        main_frame = Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Create left and right panels
        self.setup_left_panel(main_frame)
        self.setup_right_panel(main_frame)

        # Initialize output path
        self.update_output_path()

    def setup_left_panel(self, parent):
        """Setup the left panel with input controls."""
        left_frame = Frame(parent, width=450)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        left_frame.pack_propagate(False)

        # Create notebook for tabs
        self.notebook = ttk.Notebook(left_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Image tab
        self.setup_image_tab()

        # PDF tab
        self.setup_pdf_tab()

        # Unified OCR button
        self.ocr_button = Button(
            left_frame,
            text="DeepSeek OCR!",
            command=self.dispatch_ocr_action,
            height=2,
            bg=BUTTON_COLOR
        )
        self.ocr_button.pack(fill=tk.X, pady=3)

    def setup_image_tab(self):
        """Setup the image processing tab."""
        image_tab = Frame(self.notebook)
        self.notebook.add(image_tab, text="Image")

        # Image paste widget
        self.image_paste_widget = ImagePasteWidget(
            image_tab,
            self.paste_image,
            width=450,
            height=300
        )
        self.image_paste_widget.get_frame().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def setup_pdf_tab(self):
        """Setup the PDF processing tab."""
        pdf_tab = Frame(self.notebook)
        self.notebook.add(pdf_tab, text="PDF")

        # PDF controls frame
        pdf_controls_frame = Frame(pdf_tab)
        pdf_controls_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=20)
        pdf_controls_frame.columnconfigure(0, weight=1)

        # Input path selector
        self.input_path_widget = PathSelectorWidget(
            pdf_controls_frame,
            "Input Path:",
            file_dialog=True
        )
        self.input_path_widget.get_widget().grid(row=0, column=0, sticky="ew", pady=(0, 10))

        # Output path selector
        self.output_path_widget = PathSelectorWidget(
            pdf_controls_frame,
            "Server Output Folder:",
            file_dialog=False
        )
        output_frame = self.output_path_widget.get_widget()
        output_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        # Add download button to the input frame (same level as the entry field)
        input_frame = self.output_path_widget.get_frame().winfo_children()[1]  # input_frame
        download_btn = ttk.Button(
            input_frame,
            text="Download Results",
            command=self.download_results
        )
        download_btn.grid(row=0, column=2, padx=(5, 0))

        # Page range controls
        Label(pdf_controls_frame, text="Page Range (opt):").grid(
            row=2, column=0, sticky="w", pady=(5, 0)
        )

        page_frame = Frame(pdf_controls_frame)
        page_frame.grid(row=3, column=0, sticky="w", pady=(0, 10))

        # Prefix
        Label(page_frame, text="Prefix:").grid(row=0, column=0, sticky="w", pady=(0, 2))
        self.page_prefix_entry = Entry(page_frame, width=10)
        self.page_prefix_entry.insert(0, "0")
        self.page_prefix_entry.grid(row=0, column=1, sticky="w", padx=(5, 0), pady=(0, 2))

        # Start page
        Label(page_frame, text="Start:").grid(row=1, column=0, sticky="w", pady=(0, 2))
        self.page_start_entry = Entry(page_frame, width=10)
        self.page_start_entry.grid(row=1, column=1, sticky="w", padx=(5, 0), pady=(0, 2))

        # End page
        Label(page_frame, text="End:").grid(row=2, column=0, sticky="w", pady=(0, 2))
        self.page_end_entry = Entry(page_frame, width=10)
        self.page_end_entry.grid(row=2, column=1, sticky="w", padx=(5, 0), pady=(0, 2))

    def setup_right_panel(self, parent):
        """Setup the right panel with text areas."""
        right_frame = Frame(parent, width=450)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        right_frame.pack_propagate(False)

        # Prompt area
        self.prompt_text_widget = TextWidgetWithControls(
            right_frame, "Prompt (for Image OCR):", height=2
        )
        self.prompt_text_widget.get_frame().pack(fill=tk.X)
        self.prompt_text_widget.set_text(DEFAULT_PROMPT)

        # Input area
        self.input_text_widget = TextWidgetWithControls(
            right_frame, "Input / OCR Result:", height=8
        )
        self.input_text_widget.get_frame().pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # Output area
        self.output_text_widget = TextWidgetWithControls(
            right_frame, "Converted LaTeX:", height=8
        )
        self.output_text_widget.get_frame().pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # Bottom buttons
        self.setup_bottom_buttons(right_frame)

    def setup_bottom_buttons(self, parent):
        """Setup bottom action buttons."""
        button_frame = Frame(parent)
        button_frame.pack(fill=tk.X, pady=5)

        Button(button_frame, text="Clear Input", command=self.clear_input).pack(side=tk.LEFT)
        Button(button_frame, text="Convert", command=self.convert_text).pack(side=tk.LEFT, padx=5)
        Button(button_frame, text="Copy Result", command=self.copy_to_clipboard).pack(side=tk.RIGHT)

    # ========== ACTION HANDLERS ==========

    def dispatch_ocr_action(self):
        """Dispatch OCR action based on active tab."""
        selected_tab = self.notebook.tab(self.notebook.select(), "text")
        if selected_tab == "Image":
            self.run_image_ocr()
        elif selected_tab == "PDF":
            self.run_pdf_processing()

    def paste_image(self):
        """Handle image paste action."""
        success, error = self.image_processor.paste_image_from_clipboard()

        if not success:
            messagebox.showerror("Error", error)
            return

        if self.image_processor.has_image():
            # Update display
            photo = self.image_processor.get_display_image(
                self.image_paste_widget.image_label.winfo_width() - 10,
                self.image_paste_widget.image_label.winfo_height() - 10
            )
            if photo:
                self.image_paste_widget.update_image(photo)
        else:
            messagebox.showwarning("Warning", "No image found on clipboard.")

    def run_image_ocr(self):
        """Run OCR on the pasted image."""
        if not self.image_processor.has_image():
            messagebox.showwarning("Warning", "Please paste an image first.")
            return

        prompt = self.prompt_text_widget.get_text()
        if not prompt:
            prompt = DEFAULT_PROMPT

        # Show processing state
        self.ocr_button.config(state=tk.DISABLED, text="Processing...")

        # Start OCR in background
        thread = threading.Thread(target=self.process_image_ocr, args=(prompt,))
        thread.daemon = True
        thread.start()

    def process_image_ocr(self, prompt):
        """Process image OCR in background thread."""
        try:
            # Prepare image for API
            image_data_uri, error = self.image_processor.prepare_image_for_api()
            if error:
                self.root.after(0, lambda: self.show_error("OCR Error", error))
                return

            # Perform OCR
            ocr_result, error = self.api_client.perform_ocr(image_data_uri, prompt)
            if error:
                self.root.after(0, lambda: self.show_error("OCR Error", error))
                return

            # Update UI with result
            self.root.after(0, lambda: self.update_ocr_result(ocr_result))

        except Exception as e:
            self.root.after(0, lambda: self.show_error("OCR Error", f"An error occurred: {e}"))
        finally:
            self.root.after(0, lambda: self.ocr_button.config(state=tk.NORMAL, text="DeepSeek OCR!"))

    def update_ocr_result(self, text):
        """Update UI with OCR result and trigger conversion."""
        self.input_text_widget.set_text(text)
        self.convert_text()

    def run_pdf_processing(self):
        """Run PDF processing."""
        input_path = self.input_path_widget.get_path()
        output_path = self.output_path_widget.get_path()

        if not input_path or not output_path:
            messagebox.showwarning("Warning", "Please provide both input path and output folder path.")
            return

        # Validate and parse page numbers
        start_page = self.page_start_entry.get().strip()
        end_page = self.page_end_entry.get().strip()
        prefix = self.page_prefix_entry.get().strip()

        first_page, last_page, _, error = self.file_processor.validate_page_numbers(
            start_page, end_page, prefix
        )

        if error:
            messagebox.showwarning("Warning", error)
            return

        # Show processing state
        self.ocr_button.config(state=tk.DISABLED, text="Processing...")

        # Start processing in background
        thread = threading.Thread(
            target=self.process_pdf,
            args=(input_path, output_path, first_page, last_page)
        )
        thread.daemon = True
        thread.start()

    def process_pdf(self, input_path, output_path, first_page, last_page):
        """Process PDF in background thread."""
        try:
            success, message = self.file_processor.process_pdf(
                input_path, output_path, first_page, last_page
            )

            if not success:
                self.root.after(0, lambda: self.show_error("PDF Processing Error", message))
                return

            # Show success message
            self.root.after(0, lambda: messagebox.showinfo("Processing Started", message))

            # Start monitoring completion
            self.file_processor.check_processing_completion(
                output_path,
                lambda success, error: self.on_processing_complete(success, error, output_path)
            )

        except Exception as e:
            self.root.after(0, lambda: self.show_error("PDF Processing Error", f"An error occurred: {e}"))
        finally:
            self.root.after(0, lambda: self.ocr_button.config(state=tk.NORMAL, text="DeepSeek OCR!"))

    def on_processing_complete(self, success, error, output_path):
        """Handle processing completion."""
        if success:
            result = messagebox.askyesno(
                "Processing Complete!",
                f"✅ OCR processing has finished successfully!\n\nOutput folder: {output_path}\n\nWould you like to download the results now?"
            )
            if result:
                self.download_results()
        else:
            messagebox.showwarning("Processing Status", error or "Processing failed.")

    def download_results(self):
        """Download processed results."""
        output_path = self.output_path_widget.get_path()

        if not output_path:
            messagebox.showwarning("Warning", "Output folder path is not set.")
            return

        # Confirm download
        result = messagebox.askyesno(
            "Confirm Download",
            f"Download all results from server folder:\n{output_path}\n\nThis may take a while if there are many files."
        )

        if not result:
            return

        # Generate default filename
        folder_name = os.path.basename(output_path.rstrip('/'))
        if not folder_name:
            folder_name = "ocr_results"
        import re
        safe_folder_name = re.sub(r'[<>:"/\\|?*]', '_', folder_name)
        default_filename = f"{safe_folder_name}_results.zip"

        # Ask where to save
        save_path = filedialog.asksaveasfilename(
            title="Save Results",
            initialfile=default_filename,
            defaultextension=".zip",
            filetypes=[("Zip files", "*.zip"), ("All files", "*.*")]
        )

        if not save_path:
            return

        # Show progress dialog
        progress_dialog = ProgressDialog(
            self.root,
            "Downloading...",
            "Downloading and compressing results..."
        )

        # Start download in background
        thread = threading.Thread(
            target=self.download_in_background,
            args=(output_path, save_path, progress_dialog)
        )
        thread.daemon = True
        thread.start()

    def download_in_background(self, output_path, save_path, progress_dialog):
        """Download results in background thread."""
        try:
            progress_dialog.update_message("Connecting to server...")

            success, message = self.file_processor.download_results(output_path, save_path)

            if success:
                self.root.after(0, lambda: self.show_download_success(message, progress_dialog))
            else:
                self.root.after(0, lambda: self.show_download_error(message, progress_dialog))

        except Exception as e:
            self.root.after(0, lambda: self.show_download_error(f"Download error: {e}", progress_dialog))

    def show_download_success(self, message, progress_dialog):
        """Show download success dialog."""
        progress_dialog.close()
        SuccessDialog(self.root, "Download Success", message, show_open_folder=True, folder_path=message.split("Saved to: ")[1].split("\n")[0])

    def show_download_error(self, error, progress_dialog):
        """Show download error dialog."""
        progress_dialog.close()
        ErrorDialog(self.root, "Download Error", error)

    def convert_text(self):
        """Convert input text to LaTeX."""
        input_text = self.input_text_widget.get_text()

        if not input_text:
            messagebox.showwarning("Warning", "Please input some text to convert.")
            return

        # Validate input
        is_valid, error = validate_text_input(input_text)
        if not is_valid:
            messagebox.showwarning("Warning", error)
            return

        # Convert text
        converted_text = convert_latex(input_text)
        self.output_text_widget.set_text(converted_text)

    def clear_input(self):
        """Clear input text."""
        self.input_text_widget.clear_text()

    def copy_to_clipboard(self):
        """Copy output text to clipboard."""
        result_text = self.output_text_widget.get_text()

        if result_text:
            self.root.clipboard_clear()
            self.root.clipboard_append(result_text)
            messagebox.showinfo("Success", "Result copied to clipboard!")
        else:
            messagebox.showwarning("Warning", "No text to copy.")

    def update_output_path(self):
        """Update output path with unique path."""
        unique_path = self.file_processor.generate_unique_output_path()
        self.output_path_widget.set_path(unique_path)

    def show_error(self, title, message):
        """Show error dialog."""
        ErrorDialog(self.root, title, message)

    # ========== FILE UPLOAD HANDLERS ==========

    def handle_file_upload(self, file_path):
        """Handle single file upload."""
        if not file_path:
            return

        progress_dialog = ProgressDialog(
            self.root,
            "Uploading...",
            "Uploading file to server..."
        )

        def upload_in_background():
            try:
                server_path, error = self.file_processor.upload_single_file(
                    file_path,
                    lambda msg: progress_dialog.update_message(msg)
                )

                progress_dialog.close()

                if error:
                    ErrorDialog(self.root, "Upload Error", error)
                else:
                    # Update UI
                    self.input_path_widget.set_path(server_path)
                    self.update_output_path()

                    SuccessDialog(
                        self.root,
                        "Upload Success",
                        f"File uploaded successfully!\nPath: {server_path}"
                    )

            except Exception as e:
                progress_dialog.close()
                ErrorDialog(self.root, "Upload Error", f"Upload failed: {e}")

        thread = threading.Thread(target=upload_in_background)
        thread.daemon = True
        thread.start()

    def handle_folder_upload(self, folder_path):
        """Handle folder upload."""
        if not folder_path:
            return

        files = self.file_processor.find_supported_files(folder_path)

        if not files:
            messagebox.showwarning("No Files Found", f"No supported files found in:\n{folder_path}")
            return

        progress_dialog = ProgressDialog(
            self.root,
            "Uploading Files...",
            f"Uploading {len(files)} files...",
            determinate=True,
            maximum=len(files)
        )

        def upload_in_background():
            try:
                uploaded_files, failed_files, server_folder_path = self.file_processor.upload_folder(
                    folder_path,
                    lambda msg: progress_dialog.update_message(msg)
                )

                progress_dialog.close()

                if failed_files and not uploaded_files:
                    ErrorDialog(self.root, "Upload Failed", "No files were successfully uploaded.")
                else:
                    # Update UI
                    self.input_path_widget.set_path(server_folder_path)
                    self.update_output_path()

                    if failed_files:
                        # Show partial success dialog
                        error_msg = "\n".join([f"• {f['filename']}: {f['error']}" for f in failed_files[:5]])
                        if len(failed_files) > 5:
                            error_msg += f"\n... and {len(failed_files) - 5} more files"

                        ErrorDialog(
                            self.root,
                            "Upload Partially Failed",
                            f"Successfully uploaded: {len(uploaded_files)} files\n"
                            f"Failed to upload: {len(failed_files)} files\n\n"
                            f"Failed files:\n{error_msg}"
                        )
                    else:
                        SuccessDialog(
                            self.root,
                            "Upload Complete",
                            f"✅ Successfully uploaded {len(uploaded_files)} files!"
                        )

            except Exception as e:
                progress_dialog.close()
                ErrorDialog(self.root, "Upload Error", f"Upload failed: {e}")

        thread = threading.Thread(target=upload_in_background)
        thread.daemon = True
        thread.start()

    # ========== MAIN LOOP ==========

    def run(self):
        """Start the application."""
        # Bind file dialog callbacks using the new button reference methods
        file_btn = self.input_path_widget.get_file_button()
        if file_btn:
            file_btn.config(command=lambda: self.handle_file_upload(
                filedialog.askopenfilename(
                    title="Select a PDF or Image File",
                    filetypes=[
                        ("Processable Files", "*.pdf *.png *.jpg *.jpeg *.bmp *.webp"),
                        ("PDF Files", "*.pdf"),
                        ("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp")
                    ]
                )
            ))

        folder_btn = self.input_path_widget.get_folder_button()
        if folder_btn:
            folder_btn.config(command=lambda: self.handle_folder_upload(
                filedialog.askdirectory(title="Select a Folder with PDFs/Images")
            ))

        # Output path widget no longer needs folder button binding since we use a custom download button
        # The update_output_path functionality is handled automatically in initialization

        # Start main loop
        self.root.mainloop()


if __name__ == "__main__":
    app = OCRApp()
    app.run()