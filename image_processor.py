"""
Image processing module for OCR functionality.
"""
import base64
import io
from PIL import Image, ImageTk, ImageGrab
from typing import Optional, Callable, Tuple


class ImageProcessor:
    """
    Handles image operations for OCR processing including clipboard operations
    and image preparation for API calls.
    """

    def __init__(self):
        self.pasted_image: Optional[Image.Image] = None
        self.photo: Optional[ImageTk.PhotoImage] = None

    def paste_image_from_clipboard(self) -> Tuple[bool, str]:
        """
        Paste an image from the clipboard.

        Returns:
            Tuple[bool, str]: (success, error_message)
        """
        try:
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                self.pasted_image = img
                return True, ""
            elif img:
                return False, "Clipboard does not contain an image."
            else:
                return False, "No image found on clipboard."
        except Exception as e:
            return False, f"Failed to paste image: {e}"

    def get_display_image(self, max_width: int, max_height: int) -> Optional[ImageTk.PhotoImage]:
        """
        Get a display-sized version of the pasted image.

        Args:
            max_width (int): Maximum width for display
            max_height (int): Maximum height for display

        Returns:
            Optional[ImageTk.PhotoImage]: Image ready for Tkinter display
        """
        if not self.pasted_image:
            return None

        try:
            display_img = self.pasted_image.copy()
            display_img.thumbnail((max_width, max_height))
            self.photo = ImageTk.PhotoImage(display_img)
            return self.photo
        except Exception as e:
            print(f"Error creating display image: {e}")
            return None

    def prepare_image_for_api(self, image: Optional[Image.Image] = None) -> Tuple[Optional[str], str]:
        """
        Convert image to base64 string for API transmission.

        Args:
            image (Optional[Image.Image]): Image to convert, uses pasted_image if None

        Returns:
            Tuple[Optional[str], str]: (base64_string, error_message)
        """
        if image is None:
            image = self.pasted_image

        if image is None:
            return None, "No image available for processing."

        try:
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Save to bytes buffer
            buffered = io.BytesIO()
            image.save(buffered, format="JPEG", quality=95)

            # Encode to base64
            img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
            data_uri = f"data:image/jpeg;base64,{img_str}"

            return data_uri, ""

        except Exception as e:
            return None, f"Failed to prepare image for API: {e}"

    def has_image(self) -> bool:
        """Check if an image is loaded."""
        return self.pasted_image is not None

    def clear_image(self):
        """Clear the current image."""
        self.pasted_image = None
        self.photo = None

    def get_image_info(self) -> dict:
        """
        Get information about the current image.

        Returns:
            dict: Image information including size, mode, and format
        """
        if not self.pasted_image:
            return {}

        return {
            'width': self.pasted_image.width,
            'height': self.pasted_image.height,
            'mode': self.pasted_image.mode,
            'format': self.pasted_image.format or 'Unknown'
        }

    def validate_image(self, image: Image.Image) -> Tuple[bool, str]:
        """
        Validate if an image is suitable for OCR processing.

        Args:
            image (Image.Image): Image to validate

        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        if not isinstance(image, Image.Image):
            return False, "Invalid image object."

        # Check image size
        if image.width < 10 or image.height < 10:
            return False, "Image is too small for processing."

        if image.width > 10000 or image.height > 10000:
            return False, "Image is too large for processing."

        return True, ""

    def resize_image_if_needed(self, image: Image.Image, max_size: int = 2048) -> Image.Image:
        """
        Resize image if it's too large for processing.

        Args:
            image (Image.Image): Image to resize
            max_size (int): Maximum dimension size

        Returns:
            Image.Image: Possibly resized image
        """
        if image.width <= max_size and image.height <= max_size:
            return image

        # Calculate new size maintaining aspect ratio
        ratio = min(max_size / image.width, max_size / image.height)
        new_width = int(image.width * ratio)
        new_height = int(image.height * ratio)

        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)