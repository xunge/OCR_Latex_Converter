"""
File processing module for handling file operations, uploads, and PDF processing.
"""
import os
import re
import glob
import datetime
import time
from typing import List, Dict, Tuple, Optional, Callable

from app_config import OUTPUT_BASE_DIR, FILE_PATTERNS
from api_client import APIClient


class FileProcessor:
    """
    Handles file operations including uploads, path generation, and PDF processing.
    """

    def __init__(self, api_client: APIClient):
        self.api_client = api_client

    def generate_unique_output_path(self, filename: Optional[str] = None) -> str:
        """
        Generate a unique output path based on current timestamp and optional filename.

        Args:
            filename (Optional[str]): Original filename for reference

        Returns:
            str: Unique output path
        """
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

        unique_output_path = os.path.join(OUTPUT_BASE_DIR, clean_name)
        return unique_output_path

    def find_supported_files(self, folder_path: str) -> List[str]:
        """
        Find all supported files in a folder.

        Args:
            folder_path (str): Path to the folder to search

        Returns:
            List[str]: List of file paths
        """
        files = []
        for pattern in FILE_PATTERNS:
            files.extend(glob.glob(os.path.join(folder_path, pattern)))
        return files

    def rename_files_with_whitespace(self, path: str) -> str:
        """
        Rename files with whitespace in their names to use hyphens instead.

        Args:
            path (str): Path to file or directory

        Returns:
            str: Potentially new path
        """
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
            print(f"Error during file renaming: {e}")

        return path  # Return original path if no changes were needed

    def upload_single_file(self, file_path: str, progress_callback: Optional[Callable] = None) -> Tuple[Optional[str], str]:
        """
        Upload a single file to the server.

        Args:
            file_path (str): Local file path
            progress_callback (Optional[Callable]): Callback for progress updates

        Returns:
            Tuple[Optional[str], str]: (server_path, error_message)
        """
        if not os.path.exists(file_path):
            return None, f"File not found: {file_path}"

        original_filename = os.path.basename(file_path)

        try:
            if progress_callback:
                progress_callback(f"Uploading {original_filename}...")

            server_path, error = self.api_client.upload_file(file_path, original_filename)

            if error:
                return None, error

            if progress_callback:
                progress_callback(f"Successfully uploaded {original_filename}")

            return server_path, ""

        except Exception as e:
            return None, f"Upload failed: {e}"

    def upload_folder(self, folder_path: str, progress_callback: Optional[Callable] = None) -> Tuple[List[str], List[Dict], str]:
        """
        Upload all supported files from a folder to a newly created server folder.

        Args:
            folder_path (str): Local folder path
            progress_callback (Optional[Callable]): Callback for progress updates

        Returns:
            Tuple[List[str], List[Dict], str]: (uploaded_files, failed_files, server_folder_path)
        """
        files = self.find_supported_files(folder_path)

        if not files:
            return [], [], ""

        # Create server folder name
        timestamp = int(time.time())
        folder_name = os.path.basename(folder_path.rstrip('/'))
        safe_folder_name = re.sub(r'[^\w\-_]', '_', folder_name)[:30].strip('_')
        if not safe_folder_name:
            safe_folder_name = "upload"
        server_folder_name = f"{timestamp}_{safe_folder_name}"

        # Create folder on server first
        server_folder_path, error = self.api_client.create_folder(server_folder_name)
        if error:
            return [], [], f"Failed to create server folder: {error}"

        uploaded_files = []
        failed_files = []

        # Upload all files to the new folder
        for i, file_path in enumerate(files):
            try:
                if progress_callback:
                    filename = os.path.basename(file_path)
                    progress_callback(f"Uploading {i+1}/{len(files)}: {filename}")

                filename = os.path.basename(file_path)
                server_path, error = self.api_client.upload_file_to_folder(file_path, filename, server_folder_path)

                if error:
                    failed_files.append({
                        'filename': filename,
                        'error': error
                    })
                else:
                    uploaded_files.append(server_path)

            except Exception as e:
                failed_files.append({
                    'filename': os.path.basename(file_path),
                    'error': f"Upload failed: {str(e)}"
                })

        return uploaded_files, failed_files, server_folder_path

    def process_pdf(self, input_path: str, output_path: str, first_page: Optional[int] = None,
                   last_page: Optional[int] = None) -> Tuple[bool, str]:
        """
        Start PDF processing on the server.

        Args:
            input_path (str): Input file/folder path on server
            output_path (str): Output folder path on server
            first_page (Optional[int]): First page to process
            last_page (Optional[int]): Last page to process

        Returns:
            Tuple[bool, str]: (success, error_message)
        """
        try:
            # Rename files with whitespace before processing
            input_path = self.rename_files_with_whitespace(input_path)

            response_data, error = self.api_client.process_pdf(input_path, output_path, first_page, last_page)

            if error:
                return False, error

            return True, f"OCR processing has started on the server.\n\nInput: {response_data.get('input_path')}\nOutput: {response_data.get('output_path')}"

        except Exception as e:
            return False, f"PDF processing error: {e}"

    def check_processing_completion(self, output_path: str, callback: Callable) -> None:
        """
        Monitor processing completion in a separate thread.

        Args:
            output_path (str): Output folder path to monitor
            callback (Callable): Callback function when processing is complete
        """
        import threading

        def monitor():
            max_wait_time = 600  # Maximum wait time: 10 minutes
            check_interval = 2   # Check every 2 seconds
            elapsed_time = 0

            while elapsed_time < max_wait_time:
                try:
                    is_complete, error = self.api_client.check_processing_status(output_path)

                    if is_complete:
                        callback(True, "")
                        return
                    elif error:
                        callback(False, error)
                        return

                except Exception:
                    pass  # Continue checking

                time.sleep(check_interval)
                elapsed_time += check_interval

            # Timeout reached
            callback(False, "OCR processing is taking longer than expected. Please check the server logs.")

        # Start monitoring in background thread
        monitor_thread = threading.Thread(target=monitor)
        monitor_thread.daemon = True
        monitor_thread.start()

    def download_results(self, output_path: str, save_path: str) -> Tuple[bool, str]:
        """
        Download processed results and save to local file.

        Args:
            output_path (str): Output folder path on server
            save_path (str): Local path to save the zip file

        Returns:
            Tuple[bool, str]: (success, error_message)
        """
        try:
            zip_data, error = self.api_client.download_results(output_path)

            if error:
                return False, error

            if not zip_data:
                return False, "No data received from server."

            with open(save_path, 'wb') as f:
                f.write(zip_data)

            file_size_mb = len(zip_data) / (1024 * 1024)
            return True, f"Results downloaded successfully!\nSaved to: {save_path}\nFile size: {file_size_mb:.2f} MB"

        except Exception as e:
            return False, f"Download error: {e}"

    def validate_page_numbers(self, start_page: str, end_page: str, prefix: str) -> Tuple[Optional[int], Optional[int], Optional[int], str]:
        """
        Validate and convert page number strings to integers.

        Args:
            start_page (str): Start page string
            end_page (str): End page string
            prefix (str): Prefix string

        Returns:
            Tuple[Optional[int], Optional[int], Optional[int], str]: (first_page, last_page, prefix_int, error_message)
        """
        try:
            prefix_int = int(prefix) if prefix else 0
            first_page = int(start_page) + prefix_int if start_page else None
            last_page = int(end_page) + prefix_int if end_page else None
            return first_page, last_page, prefix_int, ""
        except ValueError:
            return None, None, None, "Page numbers and prefix must be integers."

    def get_file_info(self, file_path: str) -> Dict:
        """
        Get information about a file.

        Args:
            file_path (str): Path to the file

        Returns:
            Dict: File information
        """
        try:
            stat = os.stat(file_path)
            return {
                'filename': os.path.basename(file_path),
                'size_mb': stat.st_size / (1024 * 1024),
                'modified': datetime.datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
                'exists': True
            }
        except Exception:
            return {
                'filename': os.path.basename(file_path),
                'size_mb': 0,
                'modified': 'Unknown',
                'exists': False
            }