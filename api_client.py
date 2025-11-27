"""
API client module for handling server communication.
"""
import requests
import urllib.parse
from typing import Dict, List, Optional, Tuple, Any
import json

from app_config import SERVER_BASE_URL, API_ENDPOINTS, TIMEOUTS, OCR_MODEL


class APIClient:
    """
    Handles all API communication with the OCR server.
    """

    def __init__(self, base_url: str = SERVER_BASE_URL):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        # Set reasonable timeouts for all requests
        self.session.timeout = TIMEOUTS["api_request"]

    def _get_url(self, endpoint: str) -> str:
        """Get full URL for an endpoint."""
        return f"{self.base_url}{API_ENDPOINTS[endpoint]}"

    def perform_ocr(self, image_data_uri: str, prompt: str) -> Tuple[Optional[str], str]:
        """
        Perform OCR on an image using the DeepSeek OCR API.

        Args:
            image_data_uri (str): Base64 encoded image data URI
            prompt (str): OCR prompt

        Returns:
            Tuple[Optional[str], str]: (ocr_result, error_message)
        """
        try:
            payload = {
                "model": OCR_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": image_data_uri}}
                        ]
                    }
                ],
                "stream": False
            }

            response = self.session.post(
                self._get_url("chat_completions"),
                json=payload,
                timeout=TIMEOUTS["api_request"]
            )
            response.raise_for_status()

            result = response.json()
            ocr_text = result['choices'][0]['message']['content']
            return ocr_text, ""

        except requests.exceptions.RequestException as e:
            error_msg = f"API request failed: {e}\n\nIs the server running?"
            return None, error_msg
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            error_msg = f"Invalid response format: {e}"
            return None, error_msg
        except Exception as e:
            error_msg = f"An error occurred during OCR: {e}"
            return None, error_msg

    def upload_file(self, file_path: str, original_filename: str) -> Tuple[Optional[str], str]:
        """
        Upload a file to the server.

        Args:
            file_path (str): Local path to the file
            original_filename (str): Original filename

        Returns:
            Tuple[Optional[str], str]: (server_path, error_message)
        """
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (original_filename, f, 'application/octet-stream')}
                response = self.session.post(
                    self._get_url("upload_file"),
                    files=files,
                    timeout=TIMEOUTS["upload"]
                )

            response.raise_for_status()
            result = response.json()
            return result.get('file_path', ''), ""

        except requests.exceptions.RequestException as e:
            return None, f"Upload failed: {e}"
        except FileNotFoundError:
            return None, f"File not found: {file_path}"
        except Exception as e:
            return None, f"Upload error: {e}"

    def upload_file_to_folder(self, file_path: str, filename: str, folder_path: str) -> Tuple[Optional[str], str]:
        """
        Upload a file to a specific folder on the server.

        Args:
            file_path (str): Local path to the file
            filename (str): Name of the file
            folder_path (str): Server folder path

        Returns:
            Tuple[Optional[str], str]: (server_path, error_message)
        """
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (filename, f, 'application/octet-stream')}
                data = {'folder_path': folder_path}
                response = self.session.post(
                    self._get_url("upload_file_to_folder"),
                    files=files,
                    data=data,
                    timeout=TIMEOUTS["upload"]
                )

            response.raise_for_status()
            result = response.json()
            return result.get('file_path', ''), ""

        except requests.exceptions.RequestException as e:
            return None, f"Upload to folder failed: {e}"
        except Exception as e:
            return None, f"Upload to folder error: {e}"

    def create_folder(self, folder_name: str) -> Tuple[Optional[str], str]:
        """
        Create a folder on the server.

        Args:
            folder_name (str): Name of the folder to create

        Returns:
            Tuple[Optional[str], str]: (folder_path, error_message)
        """
        try:
            data = {'folder_name': folder_name}
            response = self.session.post(
                self._get_url("create_folder"),
                data=data,
                timeout=TIMEOUTS["folder_creation"]
            )

            response.raise_for_status()
            result = response.json()
            return result.get('folder_path', ''), ""

        except requests.exceptions.RequestException as e:
            return None, f"Failed to create folder: {e}"
        except Exception as e:
            return None, f"Folder creation error: {e}"

    def process_pdf(self, input_path: str, output_path: str, first_page: Optional[int] = None,
                   last_page: Optional[int] = None) -> Tuple[Optional[Dict], str]:
        """
        Start PDF processing on the server.

        Args:
            input_path (str): Input file/folder path on server
            output_path (str): Output folder path on server
            first_page (Optional[int]): First page to process
            last_page (Optional[int]): Last page to process

        Returns:
            Tuple[Optional[Dict], str]: (response_data, error_message)
        """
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

            response = self.session.post(
                self._get_url("process_path"),
                json=payload,
                timeout=TIMEOUTS["file_processing"]
            )

            response.raise_for_status()
            return response.json(), ""

        except requests.exceptions.RequestException as e:
            error_msg = f"PDF processing request failed: {e}\n\nIs the server running?"
            return None, error_msg
        except Exception as e:
            error_msg = f"PDF processing error: {e}"
            return None, error_msg

    def check_processing_status(self, output_path: str) -> Tuple[bool, str]:
        """
        Check if processing is complete by trying to download results.

        Args:
            output_path (str): Output folder path to check

        Returns:
            Tuple[bool, str]: (is_complete, error_message)
        """
        try:
            encoded_path = urllib.parse.quote(output_path, safe='')
            download_url = f"{self._get_url('download_results')}?folder_path={encoded_path}"

            response = self.session.get(download_url, timeout=10)

            if response.status_code == 200:
                return True, ""
            elif response.status_code == 404:
                return False, ""
            else:
                return False, f"Server returned status code: {response.status_code}"

        except requests.exceptions.RequestException:
            return False, ""
        except Exception as e:
            return False, f"Status check error: {e}"

    def download_results(self, output_path: str) -> Tuple[Optional[bytes], str]:
        """
        Download processed results as a zip file.

        Args:
            output_path (str): Output folder path to download

        Returns:
            Tuple[Optional[bytes], str]: (zip_data, error_message)
        """
        try:
            encoded_path = urllib.parse.quote(output_path, safe='')
            download_url = f"{self._get_url('download_results')}?folder_path={encoded_path}"

            response = self.session.get(download_url, timeout=TIMEOUTS["download"])

            if response.status_code == 200:
                return response.content, ""
            elif response.status_code == 404:
                return None, f"No results found in the output folder.\nThe folder may not exist yet or may be empty.\n\nPath: {output_path}"
            else:
                return None, f"Server returned status code: {response.status_code}\n{response.text}"

        except requests.exceptions.RequestException as e:
            return None, f"Download failed: {e}"
        except Exception as e:
            return None, f"Download error: {e}"

    def test_connection(self) -> Tuple[bool, str]:
        """
        Test connection to the server.

        Returns:
            Tuple[bool, str]: (is_connected, error_message)
        """
        try:
            # Try to access a simple endpoint to test connectivity
            response = self.session.get(f"{self.base_url}/", timeout=5)
            return True, ""
        except requests.exceptions.RequestException as e:
            return False, f"Cannot connect to server: {e}"
        except Exception as e:
            return False, f"Connection test error: {e}"