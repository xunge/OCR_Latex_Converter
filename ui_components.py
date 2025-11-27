"""
UI components module for reusable interface elements.
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Callable, List, Dict
import platform
import os

from app_config import APP_TITLE, WINDOW_GEOMETRY, DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE, BUTTON_COLOR, get_paste_shortcut, get_paste_keybind


class ProgressDialog:
    """Reusable progress dialog for long-running operations."""

    def __init__(self, parent, title: str, message: str, determinate: bool = False, maximum: int = 100):
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("400x150")
        self.window.transient(parent)
        self.window.grab_set()

        # Main frame
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # Message label
        self.message_label = ttk.Label(frame, text=message)
        self.message_label.pack(pady=10)

        # Progress bar
        mode = 'determinate' if determinate else 'indeterminate'
        self.progress_bar = ttk.Progressbar(frame, mode=mode, maximum=maximum)
        self.progress_bar.pack(pady=10, padx=20, fill='x')

        if not determinate:
            self.progress_bar.start(10)

        # Status label (optional)
        self.status_label = ttk.Label(frame, text="")
        self.status_label.pack(pady=(0, 10))

    def update_progress(self, value: int, status: str = ""):
        """Update progress and status."""
        self.progress_bar.config(value=value)
        if status:
            self.status_label.config(text=status)

    def update_message(self, message: str):
        """Update the main message."""
        self.message_label.config(text=message)

    def close(self):
        """Close the dialog."""
        self.window.destroy()


class FileSelectionDialog:
    """Dialog for selecting files from a list of uploaded files."""

    def __init__(self, parent, title: str, files: List[Dict], message: str = ""):
        self.selected_file = None
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("700x450")
        self.window.transient(parent)
        self.window.grab_set()

        # Main frame
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # Message label
        if message:
            msg_label = ttk.Label(frame, text=message)
            msg_label.pack(pady=10)

        # Listbox with scrollbar
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)

        # Add files to listbox
        for file_info in files:
            display_text = file_info['original_filename']
            if 'size_mb' in file_info:
                display_text += f" ({file_info['size_mb']:.1f} MB)"
            self.listbox.insert(tk.END, display_text)

        # Bind double-click
        self.listbox.bind('<Double-1>', lambda e: self.select_and_close())

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(pady=10)

        ttk.Button(button_frame, text="Select", command=self.select_and_close).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.window.destroy).pack(side=tk.LEFT, padx=5)

        # Auto-select first file
        if files:
            self.listbox.selection_set(0)
            self.listbox.activate(0)
            self.listbox.see(0)

    def select_and_close(self):
        """Select the current file and close dialog."""
        selection = self.listbox.curselection()
        if selection:
            self.selected_file = selection[0]
        self.window.destroy()

    def get_selection(self) -> Optional[int]:
        """Get the selected file index."""
        return self.selected_file


class SuccessDialog:
    """Reusable success dialog with custom options."""

    def __init__(self, parent, title: str, message: str, show_details: bool = False,
                 details_callback: Optional[Callable] = None, show_open_folder: bool = False,
                 folder_path: Optional[str] = None):
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.resizable(True, True)
        self.window.transient(parent)
        self.window.grab_set()

        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # Success icon and title
        icon_label = ttk.Label(frame, text="✅", font=("Arial", 24))
        icon_label.pack(pady=(0, 10))

        title_label = ttk.Label(frame, text=title, font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 15))

        # Message
        msg_label = ttk.Label(frame, text=message, font=("Arial", 12), wraplength=450)
        msg_label.pack(pady=(0, 15))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))

        if show_details and details_callback:
            ttk.Button(button_frame, text="View Details", command=details_callback).pack(side=tk.LEFT, padx=(0, 10))

        if show_open_folder and folder_path:
            ttk.Button(button_frame, text="Open Folder",
                      command=lambda: self._open_folder(folder_path)).pack(side=tk.RIGHT, padx=(0, 10))

        ttk.Button(button_frame, text="Close", command=self.window.destroy, width=10).pack(side=tk.RIGHT)

    def _open_folder(self, folder_path: str):
        """Open folder in system file manager."""
        import subprocess
        try:
            folder_path = os.path.dirname(folder_path) if os.path.isfile(folder_path) else folder_path
            if platform.system() == "Windows":
                os.startfile(folder_path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", folder_path])
            else:  # Linux
                subprocess.run(["xdg-open", folder_path])
        except Exception as e:
            messagebox.showerror("Error", f"Cannot open folder: {e}")

        # Auto-size the dialog based on content
        self.window.update_idletasks()  # Update all pending geometry changes
        width = self.window.winfo_reqwidth()  # Get required width
        height = self.window.winfo_reqheight()  # Get required height

        # Set minimum size to prevent too small dialog
        min_width = max(width, 350)
        min_height = max(height, 150)

        # Set window size and prevent resizing smaller than needed
        self.window.geometry(f"{min_width}x{min_height}")
        self.window.minsize(min_width, min_height)
        self.window.maxsize(min_width + 100, min_height + 100)  # Allow some flexibility


class ErrorDialog:
    """Reusable error dialog."""

    def __init__(self, parent, title: str, message: str):
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("450x150")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()

        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # Error icon and message
        icon_label = ttk.Label(frame, text="❌", font=("Arial", 20))
        icon_label.pack(pady=(0, 10))

        error_label = ttk.Label(frame, text=message, font=("Arial", 12),
                               foreground="darkred", wraplength=400)
        error_label.pack(pady=(0, 20))

        # OK button
        ttk.Button(frame, text="OK", command=self.window.destroy, width=10).pack()


class ImagePasteWidget:
    """Widget for image paste functionality."""

    def __init__(self, parent, paste_callback: Callable, width: int = 450, height: int = 300):
        self.paste_callback = paste_callback
        self.frame = ttk.Frame(parent)

        # Create label for image display
        self.image_label = tk.Label(
            self.frame,
            text=f"Click here\n\n{get_paste_shortcut()} to paste image",
            relief=tk.RIDGE,
            bd=2,
            justify="center",
            anchor="center"
        )
        self.image_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Bind paste events
        for keybind in get_paste_keybind():
            self.image_label.bind(keybind, lambda e: paste_callback())
        self.image_label.bind("<Button-1>", lambda e: e.widget.focus_set())

    def update_image(self, photo_image):
        """Update the displayed image."""
        self.image_label.config(image=photo_image, text="")
        self.image_label.image = photo_image

    def clear_image(self):
        """Clear the displayed image."""
        self.image_label.config(image="", text=f"Click here\n\n{get_paste_shortcut()} to paste image")
        self.image_label.image = None

    def get_frame(self):
        """Get the containing frame."""
        return self.frame


class TextWidgetWithControls:
    """Text widget with copy, select all, and clear functionality."""

    def __init__(self, parent, label_text: str, height: int = 2):
        self.frame = ttk.Frame(parent)

        # Label
        self.label = ttk.Label(self.frame, text=label_text)
        self.label.pack(anchor="w", pady=(10, 0) if label_text else 0)

        # Text widget
        self.text = tk.Text(self.frame, height=height, wrap=tk.WORD)
        self.text.pack(fill=tk.BOTH, expand=True)

        # Bind Ctrl+A for select all
        self.text.bind("<Control-a>", lambda e: self._select_all())

    def _select_all(self):
        """Select all text."""
        self.text.tag_add("sel", "1.0", "end")
        return 'break'

    def get_text(self) -> str:
        """Get all text from the widget."""
        return self.text.get("1.0", tk.END).strip()

    def set_text(self, text: str):
        """Set text in the widget."""
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, text)
        self.text.see("1.0")

    def clear_text(self):
        """Clear all text."""
        self.text.delete("1.0", tk.END)

    def get_widget(self):
        """Get the frame containing all controls."""
        return self.frame

    def get_frame(self):
        """Get the frame containing all controls (alias for get_widget)."""
        return self.frame

    def get_file_button(self):
        """Get the file button (may be None if file_dialog=False)."""
        return self.file_button if hasattr(self, 'file_button') else None

    def get_folder_button(self):
        """Get the folder button."""
        return self.folder_button if hasattr(self, 'folder_button') else None


class PathSelectorWidget:
    """Widget for file/folder path selection with buttons."""

    def __init__(self, parent, label_text: str, file_dialog: bool = True):
        self.frame = ttk.Frame(parent)
        self.file_dialog = file_dialog

        # Label
        ttk.Label(self.frame, text=label_text).grid(row=0, column=0, sticky="w", pady=(5, 0))

        # Entry and buttons container
        input_frame = ttk.Frame(self.frame)
        input_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        input_frame.columnconfigure(0, weight=1)

        # Entry field
        self.entry = ttk.Entry(input_frame, state="normal")
        self.entry.grid(row=0, column=0, sticky="ew")
        # Ensure the entry is editable and focusable
        self.entry.config(takefocus=True)

        # Button frame
        self.button_frame = ttk.Frame(input_frame)
        self.button_frame.grid(row=0, column=1, sticky="e", padx=(5, 0))

        if file_dialog:
            self.file_button = ttk.Button(self.button_frame, text="File", command=self._browse_file)
            self.file_button.grid(row=0, column=0, padx=(0, 2))
            self.folder_button = ttk.Button(self.button_frame, text="Folder", command=self._browse_folder)
            self.folder_button.grid(row=0, column=1, padx=(2, 0))
        else:
            self.file_button = None
            self.folder_button = None

        self.frame.columnconfigure(0, weight=1)

    def _browse_file(self):
        """Browse for a file."""
        file_types = [
            ("Processable Files", "*.pdf *.png *.jpg *.jpeg *.bmp *.webp"),
            ("PDF Files", "*.pdf"),
            ("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp")
        ]
        file_path = filedialog.askopenfilename(title="Select a file", filetypes=file_types)
        if file_path:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, file_path)

    def _browse_folder(self):
        """Browse for a folder."""
        folder_path = filedialog.askdirectory(title="Select a folder")
        if folder_path:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, folder_path)

    def get_path(self) -> str:
        """Get the current path."""
        return self.entry.get().strip()

    def set_path(self, path: str):
        """Set the path."""
        self.entry.delete(0, tk.END)
        self.entry.insert(0, path)

    def get_widget(self):
        """Get the frame containing all controls."""
        return self.frame

    def get_frame(self):
        """Get the frame containing all controls (alias for get_widget)."""
        return self.frame

    def get_file_button(self):
        """Get the file button (may be None if file_dialog=False)."""
        return self.file_button if hasattr(self, 'file_button') else None

    def get_folder_button(self):
        """Get the folder button."""
        return self.folder_button if hasattr(self, 'folder_button') else None