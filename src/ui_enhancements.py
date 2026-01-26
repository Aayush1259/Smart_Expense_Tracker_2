"""
UI Enhancement Module

Provides modern UI/UX improvements including:
- Toast notifications
- Loading indicators
- Smooth animations
- Progress bars
- Empty state handlers
- Input validation feedback
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional, Any
import threading
import time


class ToastNotification:
    """Modern toast notification system for user feedback."""
    
    def __init__(self, parent: tk.Widget):
        self.parent = parent
        self.toast_window = None
        self.auto_dismiss_id = None
    
    def show(self, message: str, duration: int = 3000, 
             toast_type: str = "info") -> None:
        """
        Show a toast notification.
        
        Args:
            message: Text to display
            duration: Display time in milliseconds
            toast_type: "success", "error", "warning", "info"
        """
        # Dismiss existing toast
        if self.toast_window:
            self.dismiss()
        
        # Color scheme based on type
        colors = {
            "success": {"bg": "#52C41A", "fg": "white"},
            "error": {"bg": "#FF4D4F", "fg": "white"},
            "warning": {"bg": "#FAAD14", "fg": "white"},
            "info": {"bg": "#13C2C2", "fg": "white"}
        }
        scheme = colors.get(toast_type, colors["info"])
        
        # Icons
        icons = {
            "success": "✓",
            "error": "✗",
            "warning": "⚠",
            "info": "ℹ"
        }
        icon = icons.get(toast_type, "ℹ")
        
        # Create toast window
        self.toast_window = tk.Toplevel(self.parent)
        self.toast_window.wm_overrideredirect(True)
        
        # Position at bottom center of parent
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()
        
        # Calculate position
        x = parent_x + (parent_width // 2)
        y = parent_y + parent_height - 80
        
        self.toast_window.wm_geometry(f"+{x}+{y}")
        
        # Shadow frame
        shadow = tk.Frame(self.toast_window, bg="#000000")
        shadow.pack(fill=tk.BOTH, expand=True, padx=3, pady=3)
        
        # Content frame
        content = tk.Frame(shadow, bg=scheme["bg"])
        content.pack(fill=tk.BOTH, expand=True)
        
        # Icon and message
        msg_frame = tk.Frame(content, bg=scheme["bg"])
        msg_frame.pack(padx=20, pady=12)
        
        tk.Label(msg_frame, text=icon, font=("Segoe UI", 16), 
                fg=scheme["fg"], bg=scheme["bg"]).pack(side=tk.LEFT, padx=(0, 10))
        
        tk.Label(msg_frame, text=message, font=("Segoe UI", 11), 
                fg=scheme["fg"], bg=scheme["bg"]).pack(side=tk.LEFT)
        
        # Fade-in animation
        self.toast_window.attributes('-alpha', 0.0)
        self._fade_in()
        
        # Center the window after it's created
        self.toast_window.update_idletasks()
        width = self.toast_window.winfo_width()
        x = parent_x + (parent_width // 2) - (width // 2)
        self.toast_window.wm_geometry(f"+{x}+{y}")
        
        # Auto dismiss
        self.auto_dismiss_id = self.parent.after(duration, self.dismiss)
    
    def _fade_in(self, alpha: float = 0.0) -> None:
        """Smooth fade-in animation."""
        if not self.toast_window:
            return
        alpha += 0.1
        if alpha <= 1.0:
            self.toast_window.attributes('-alpha', alpha)
            self.parent.after(20, lambda: self._fade_in(alpha))
    
    def dismiss(self) -> None:
        """Dismiss the toast with fade-out."""
        if self.toast_window:
            if self.auto_dismiss_id:
                self.parent.after_cancel(self.auto_dismiss_id)
            self._fade_out()
    
    def _fade_out(self, alpha: float = 1.0) -> None:
        """Smooth fade-out animation."""
        if not self.toast_window:
            return
        alpha -= 0.1
        if alpha >= 0.0:
            self.toast_window.attributes('-alpha', alpha)
            self.parent.after(20, lambda: self._fade_out(alpha))
        else:
            self.toast_window.destroy()
            self.toast_window = None


class LoadingIndicator:
    """Modern loading spinner with overlay."""
    
    def __init__(self, parent: tk.Widget, message: str = "Loading..."):
        self.parent = parent
        self.message = message
        self.overlay = None
        self.spinner_label = None
        self.animation_id = None
        self.spinner_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self.spinner_index = 0
    
    def show(self) -> None:
        """Display the loading overlay."""
        if self.overlay:
            return
        
        # Semi-transparent overlay
        self.overlay = tk.Frame(self.parent, bg="#000000")
        self.overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.overlay.attributes = lambda key, val: None  # Dummy for Windows
        
        # Try to set transparency (may not work on all systems)
        try:
            self.overlay.master.attributes('-alpha', 0.95)
        except:
            pass
        
        # Loading card
        card = tk.Frame(self.overlay, bg="white", relief=tk.FLAT, bd=0)
        card.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Shadow
        shadow = tk.Frame(card, bg="#e0e0e0")
        shadow.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        content = tk.Frame(shadow, bg="white")
        content.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)
        
        # Spinner
        self.spinner_label = tk.Label(content, text=self.spinner_chars[0], 
                                     font=("Segoe UI", 32), fg="#4A90E2", bg="white")
        self.spinner_label.pack(pady=(0, 10))
        
        # Message
        tk.Label(content, text=self.message, font=("Segoe UI", 12), 
                fg="#666666", bg="white").pack()
        
        # Start animation
        self._animate_spinner()
        
        # Force update
        self.parent.update_idletasks()
    
    def _animate_spinner(self) -> None:
        """Animate the spinner."""
        if not self.spinner_label:
            return
        
        self.spinner_index = (self.spinner_index + 1) % len(self.spinner_chars)
        self.spinner_label.config(text=self.spinner_chars[self.spinner_index])
        self.animation_id = self.parent.after(100, self._animate_spinner)
    
    def hide(self) -> None:
        """Hide the loading overlay."""
        if self.animation_id:
            self.parent.after_cancel(self.animation_id)
            self.animation_id = None
        
        if self.overlay:
            self.overlay.destroy()
            self.overlay = None
            self.spinner_label = None


class ProgressBar:
    """Modern progress bar with percentage display."""
    
    def __init__(self, parent: tk.Widget, title: str = "Processing"):
        self.parent = parent
        self.title = title
        self.window = None
        self.progress_bar = None
        self.percentage_label = None
    
    def show(self) -> None:
        """Display the progress window."""
        if self.window:
            return
        
        # Create window
        self.window = tk.Toplevel(self.parent)
        self.window.title(self.title)
        self.window.transient(self.parent)
        self.window.grab_set()
        
        # Position center
        window_width = 400
        window_height = 150
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() // 2) - (window_width // 2)
        y = self.parent.winfo_rooty() + (self.parent.winfo_height() // 2) - (window_height // 2)
        self.window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # Content
        content = tk.Frame(self.window, bg="white", padx=30, pady=30)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Title
        tk.Label(content, text=self.title, font=("Segoe UI", 12, "bold"), 
                fg="#333333", bg="white").pack(pady=(0, 20))
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(content, mode='determinate', 
                                           length=340, maximum=100)
        self.progress_bar.pack(pady=(0, 10))
        
        # Percentage label
        self.percentage_label = tk.Label(content, text="0%", 
                                        font=("Segoe UI", 10), 
                                        fg="#666666", bg="white")
        self.percentage_label.pack()
    
    def update(self, value: int, message: str = "") -> None:
        """Update progress value (0-100)."""
        if not self.progress_bar:
            return
        
        self.progress_bar['value'] = value
        self.percentage_label.config(text=f"{value}% {message}")
        self.window.update_idletasks()
    
    def close(self) -> None:
        """Close the progress window."""
        if self.window:
            self.window.grab_release()
            self.window.destroy()
            self.window = None


class ValidationFeedback:
    """Real-time input validation with visual feedback."""
    
    @staticmethod
    def validate_number(entry: tk.Entry, allow_negative: bool = False, 
                       allow_decimal: bool = True) -> bool:
        """Validate numeric input with visual feedback."""
        value = entry.get().strip()
        
        if not value:
            entry.config(bg="white", relief=tk.FLAT)
            return True
        
        try:
            num = float(value) if allow_decimal else int(value)
            if not allow_negative and num < 0:
                entry.config(bg="#FFE6E6", relief=tk.SOLID)
                return False
            entry.config(bg="#E6FFE6", relief=tk.FLAT)
            return True
        except ValueError:
            entry.config(bg="#FFE6E6", relief=tk.SOLID)
            return False
    
    @staticmethod
    def validate_required(entry: tk.Entry) -> bool:
        """Validate required field."""
        value = entry.get().strip()
        if not value:
            entry.config(bg="#FFE6E6", relief=tk.SOLID)
            return False
        entry.config(bg="#E6FFE6", relief=tk.FLAT)
        return True
    
    @staticmethod
    def clear_validation(entry: tk.Entry) -> None:
        """Clear validation styling."""
        entry.config(bg="white", relief=tk.FLAT)


class EmptyState:
    """Beautiful empty state display."""
    
    @staticmethod
    def show(parent: tk.Widget, icon: str = "📊", title: str = "No Data", 
             message: str = "No data to display", 
             action_text: Optional[str] = None,
             action_callback: Optional[Callable] = None) -> tk.Frame:
        """
        Display an empty state message.
        
        Returns:
            Frame containing the empty state (for removal later)
        """
        frame = tk.Frame(parent, bg="white")
        frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Icon
        tk.Label(frame, text=icon, font=("Segoe UI", 64), 
                bg="white", fg="#CCCCCC").pack(pady=(0, 20))
        
        # Title
        tk.Label(frame, text=title, font=("Segoe UI", 16, "bold"), 
                bg="white", fg="#666666").pack(pady=(0, 10))
        
        # Message
        tk.Label(frame, text=message, font=("Segoe UI", 11), 
                bg="white", fg="#999999", wraplength=300, justify=tk.CENTER).pack(pady=(0, 20))
        
        # Action button
        if action_text and action_callback:
            btn = tk.Label(frame, text=action_text, font=("Segoe UI", 11, "bold"),
                          bg="#4A90E2", fg="white", cursor="hand2", 
                          padx=20, pady=10)
            btn.pack()
            btn.bind("<Button-1>", lambda e: action_callback())
            
            def on_enter(e):
                btn.config(bg="#3A7FC2")
            def on_leave(e):
                btn.config(bg="#4A90E2")
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
        
        return frame


class SmoothScroll:
    """Smooth scrolling behavior."""
    
    @staticmethod
    def setup(canvas: tk.Canvas) -> None:
        """Setup smooth scrolling for a canvas."""
        def smooth_scroll(event):
            # Determine scroll direction
            if event.num == 5 or event.delta < 0:
                delta = 1
            elif event.num == 4 or event.delta > 0:
                delta = -1
            else:
                delta = 0
            
            # Smooth scroll animation
            for i in range(5):
                canvas.yview_scroll(delta, "units")
                canvas.update_idletasks()
                time.sleep(0.01)
        
        canvas.bind_all("<MouseWheel>", smooth_scroll)
        canvas.bind_all("<Button-4>", smooth_scroll)
        canvas.bind_all("<Button-5>", smooth_scroll)


class FadeAnimation:
    """Fade-in/out animations for widgets."""
    
    @staticmethod
    def fade_in(widget: tk.Widget, duration: int = 300, callback: Optional[Callable] = None) -> None:
        """Fade in a widget."""
        steps = 10
        step_duration = duration // steps
        
        def animate(step=0):
            if step <= steps:
                alpha = step / steps
                # Simulate fade by adjusting colors (full transparency not supported in Tkinter)
                widget.update_idletasks()
                widget.after(step_duration, lambda: animate(step + 1))
            elif callback:
                callback()
        
        animate()
    
    @staticmethod
    def fade_out(widget: tk.Widget, duration: int = 300, callback: Optional[Callable] = None) -> None:
        """Fade out a widget."""
        steps = 10
        step_duration = duration // steps
        
        def animate(step=steps):
            if step >= 0:
                widget.update_idletasks()
                widget.after(step_duration, lambda: animate(step - 1))
            else:
                if callback:
                    callback()
                widget.destroy()
        
        animate()
