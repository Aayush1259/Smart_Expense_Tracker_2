"""
Modern UI Theme & Design System

Provides modern, cohesive styling for the Expense Tracker application.
Includes color schemes, typography, spacing, and component styling.
"""

import tkinter as tk
from tkinter import ttk
from typing import Tuple


class ModernTheme:
    """Modern design system with color schemes and typography."""
    
    # Color Palettes
    LIGHT_THEME = {
        # Primary Colors
        "primary": "#2340E0",         # Modern Blue
        "primary_dark": "#172A96",    # Dark Blue
        "primary_light": "#E8ECFF",   # Light Blue
        
        # Secondary Colors
        "secondary": "#0A7350",       # Emerald Green
        "secondary_dark": "#047857",  # Dark Green
        "secondary_light": "#D1FAE5", # Light Green
        
        # Accent Colors
        "accent": "#9A5B00",          # Amber
        "danger": "#BF2A2A",          # Red
        "success": "#0A7350",         # Green
        "warning": "#9A5B00",         # Amber
        "info": "#2340E0",            # Blue
        
        # Neutral Colors
        "bg_primary": "#FFFFFF",      # White
        "bg_secondary": "#F1F3F9",    # Light Gray
        "bg_tertiary": "#E8ECFF",     # Lighter Gray
        "text_primary": "#14182B",    # Dark Gray
        "text_secondary": "#5A6078",  # Medium Gray
        "text_tertiary": "#6B7189",   # Light Gray
        "border": "#E3E6EF",          # Border Gray
        
        # Special
        "shadow": "#00000010",
        "hover_bg": "#E8ECFF",
    }
    
    DARK_THEME = {
        # Primary Colors
        "primary": "#60A5FA",         # Light Blue
        "primary_dark": "#3B82F6",    # Blue
        "primary_light": "#1E40AF",   # Dark Blue
        
        # Secondary Colors
        "secondary": "#34D399",       # Light Green
        "secondary_dark": "#10B981",  # Green
        "secondary_light": "#059669", # Dark Green
        
        # Accent Colors
        "accent": "#FBBF24",          # Light Amber
        "danger": "#F87171",          # Light Red
        "success": "#34D399",         # Light Green
        "warning": "#FBBF24",         # Light Amber
        "info": "#60A5FA",            # Light Blue
        
        # Neutral Colors
        "bg_primary": "#111827",      # Very Dark Gray
        "bg_secondary": "#1F2937",    # Dark Gray
        "bg_tertiary": "#374151",     # Medium Dark Gray
        "text_primary": "#F9FAFB",    # White
        "text_secondary": "#D1D5DB",  # Light Gray
        "text_tertiary": "#9CA3AF",   # Medium Gray
        "border": "#4B5563",          # Border Gray
        
        # Special
        "shadow": "#00000040",
        "hover_bg": "#1F2937",
    }
    
    # Typography
    FONTS = {
        # Headers
        "h1": ("Segoe UI", 28, "bold"),
        "h2": ("Segoe UI", 24, "bold"),
        "h3": ("Segoe UI", 20, "bold"),
        "h4": ("Segoe UI", 16, "bold"),
        "h5": ("Segoe UI", 14, "bold"),
        "h6": ("Segoe UI", 12, "bold"),
        
        # Body
        "body_lg": ("Segoe UI", 12, "normal"),
        "body_md": ("Segoe UI", 11, "normal"),
        "body_sm": ("Segoe UI", 10, "normal"),
        
        # Special
        "button": ("Segoe UI", 11, "bold"),
        "input": ("Segoe UI", 11, "normal"),
        "label": ("Segoe UI", 10, "bold"),
        "mono": ("Courier New", 10, "normal"),
    }
    
    # Spacing (in pixels)
    SPACING = {
        "xs": 2,      # Extra small
        "sm": 4,      # Small
        "md": 8,      # Medium
        "lg": 12,     # Large
        "xl": 16,     # Extra large
        "2xl": 24,    # 2x Extra large
        "3xl": 32,    # 3x Extra large
    }
    
    # Border Radius (for rounded corners)
    RADIUS = {
        "sm": 4,
        "md": 8,
        "lg": 12,
    }
    
    # Shadows
    SHADOWS = {
        "sm": "0 1px 2px 0 rgba(0, 0, 0, 0.05)",
        "md": "0 4px 6px -1px rgba(0, 0, 0, 0.1)",
        "lg": "0 10px 15px -3px rgba(0, 0, 0, 0.1)",
    }


class ThemeManager:
    """Manages theme application and switching."""
    
    def __init__(self, style: ttk.Style, theme_name: str = "light"):
        """
        Initialize theme manager.
        
        Args:
            style: ttk.Style instance
            theme_name: "light" or "dark"
        """
        self.style = style
        self.theme_name = theme_name
        self.current_palette = ModernTheme.LIGHT_THEME if theme_name == "light" else ModernTheme.DARK_THEME
        self._apply_theme()
    
    def _apply_theme(self) -> None:
        """Apply the current theme to ttk widgets."""
        palette = self.current_palette
        fonts = ModernTheme.FONTS
        
        # Frame styles
        self.style.configure(
            "TFrame",
            background=palette["bg_primary"],
            borderwidth=0
        )
        
        # Label styles
        self.style.configure(
            "TLabel",
            background=palette["bg_primary"],
            foreground=palette["text_primary"],
            font=fonts["body_md"]
        )
        
        # Header label style
        self.style.configure(
            "Header.TLabel",
            background=palette["bg_primary"],
            foreground=palette["primary"],
            font=fonts["h3"]
        )
        
        # Subheader label style
        self.style.configure(
            "Subheader.TLabel",
            background=palette["bg_primary"],
            foreground=palette["text_primary"],
            font=fonts["h5"]
        )
        
        # Button styles
        self.style.configure(
            "TButton",
            font=fonts["button"],
            padding=10,
            relief="flat",
            borderwidth=0,
            background=palette["primary"],
            foreground=palette["bg_primary"],
        )
        
        self.style.map(
            "TButton",
            background=[
                ("active", palette["primary_dark"]),
                ("pressed", palette["primary_dark"]),
                ("disabled", palette["bg_tertiary"]),
            ],
            foreground=[
                ("disabled", palette["text_tertiary"]),
            ]
        )

        # The lists keep the clam grey without this.
        self.style.map("TCombobox", fieldbackground=[("readonly", palette["bg_secondary"])],
                       foreground=[("readonly", palette["text_primary"])])
        for name in ("TCheckbutton", "TLabelframe", "TLabelframe.Label"):
            self.style.configure(name, background=palette["bg_primary"], foreground=palette["text_primary"], font=fonts["body_sm"])
        
        # Secondary button style
        self.style.configure(
            "Secondary.TButton",
            font=fonts["button"],
            padding=10,
            relief="solid",
            borderwidth=1,
            background=palette["bg_secondary"],
            foreground=palette["text_primary"],
        )
        
        self.style.map(
            "Secondary.TButton",
            background=[
                ("active", palette["bg_tertiary"]),
                ("pressed", palette["bg_tertiary"]),
            ]
        )
        
        # Danger button style
        self.style.configure(
            "Danger.TButton",
            font=fonts["button"],
            padding=10,
            relief="flat",
            borderwidth=0,
            background=palette["danger"],
            foreground=palette["bg_primary"],
        )
        
        self.style.map(
            "Danger.TButton",
            background=[
                ("active", "#DC2626"),
                ("pressed", "#DC2626"),
            ]
        )
        
        # Entry styles
        self.style.configure(
            "TEntry",
            font=fonts["input"],
            padding=5,
            fieldbackground=palette["bg_secondary"],
            foreground=palette["text_primary"],
            borderwidth=1,
            relief="solid",
        )
        
        # Combobox styles
        self.style.configure(
            "TCombobox",
            font=fonts["input"],
            padding=5,
            fieldbackground=palette["bg_secondary"],
            foreground=palette["text_primary"],
            borderwidth=1,
            relief="solid",
        )
        
        # Treeview styles
        self.style.configure(
            "Treeview",
            background=palette["bg_secondary"],
            foreground=palette["text_primary"],
            fieldbackground=palette["bg_secondary"],
            font=fonts["body_sm"],
            rowheight=28,
            borderwidth=1,
        )
        
        self.style.configure(
            "Treeview.Heading",
            background=palette["bg_tertiary"],
            foreground=palette["text_primary"],
            font=fonts["label"],
            borderwidth=1,
        )
        
        # Notebook (Tab) styles
        self.style.configure(
            "TNotebook",
            background=palette["bg_primary"],
            borderwidth=0,
        )
        
        self.style.configure(
            "TNotebook.Tab",
            font=fonts["body_md"],
            padding=[12, 8],
            background=palette["bg_secondary"],
            foreground=palette["text_secondary"],
        )
        
        self.style.map(
            "TNotebook.Tab",
            background=[
                ("selected", palette["bg_primary"]),
            ],
            foreground=[
                ("selected", palette["primary"]),
            ]
        )
        
        # Spinbox styles
        self.style.configure(
            "TSpinbox",
            font=fonts["input"],
            padding=5,
            fieldbackground=palette["bg_secondary"],
            foreground=palette["text_primary"],
            borderwidth=1,
            relief="solid",
        )
    
    def switch_theme(self, theme_name: str) -> None:
        """
        Switch to a different theme.
        
        Args:
            theme_name: "light" or "dark"
        """
        self.theme_name = theme_name
        self.current_palette = ModernTheme.LIGHT_THEME if theme_name == "light" else ModernTheme.DARK_THEME
        self._apply_theme()
    
    def get_color(self, color_name: str) -> str:
        """
        Get a color from the current theme.
        
        Args:
            color_name: Color key (e.g., "primary", "danger")
        
        Returns:
            Hex color code
        """
        return self.current_palette.get(color_name, "#000000")
    
    def get_font(self, font_name: str) -> Tuple:
        """
        Get a font specification.
        
        Args:
            font_name: Font key (e.g., "h1", "body_md")
        
        Returns:
            Font tuple (family, size, weight)
        """
        return ModernTheme.FONTS.get(font_name, ("Segoe UI", 11, "normal"))


class ModernComponents:
    """Helper class for creating modern UI components."""
    
    @staticmethod
    def create_section_label(parent: tk.Widget, text: str, theme: ThemeManager) -> tk.Label:
        """
        Create a modern section label.
        
        Args:
            parent: Parent widget
            text: Label text
            theme: ThemeManager instance
        
        Returns:
            tk.Label widget
        """
        label = tk.Label(
            parent,
            text=text,
            font=theme.get_font("h5"),
            fg=theme.get_color("primary"),
            bg=theme.get_color("bg_primary"),
        )
        return label
    
    @staticmethod
    def create_input_frame(parent: tk.Widget, theme: ThemeManager, bg: str = None) -> tk.Frame:
        """
        Create a modern input frame.
        
        Args:
            parent: Parent widget
            theme: ThemeManager instance
            bg: Background color (optional)
        
        Returns:
            tk.Frame widget
        """
        frame = tk.Frame(
            parent,
            bg=bg or theme.get_color("bg_secondary"),
            highlightthickness=1,
            highlightbackground=theme.get_color("border"),
            highlightcolor=theme.get_color("primary"),
        )
        return frame
    
    @staticmethod
    def create_card(parent: tk.Widget, theme: ThemeManager, title: str = None) -> Tuple[tk.Frame, tk.Frame]:
        """
        Create a modern card/panel.
        
        Args:
            parent: Parent widget
            theme: ThemeManager instance
            title: Card title (optional)
        
        Returns:
            Tuple of (outer_frame, content_frame)
        """
        outer = tk.Frame(
            parent,
            bg=theme.get_color("bg_secondary"),
            highlightthickness=1,
            highlightbackground=theme.get_color("border"),
        )
        
        if title:
            title_label = tk.Label(
                outer,
                text=title,
                font=theme.get_font("h5"),
                fg=theme.get_color("primary"),
                bg=theme.get_color("bg_secondary"),
                anchor="w",
                padx=ModernTheme.SPACING["lg"],
                pady=ModernTheme.SPACING["md"],
            )
            title_label.pack(fill="x", side="top")
            
            # Divider
            divider = tk.Frame(
                outer,
                bg=theme.get_color("border"),
                height=1
            )
            divider.pack(fill="x")
        
        content = tk.Frame(
            outer,
            bg=theme.get_color("bg_secondary"),
        )
        content.pack(fill="both", expand=True, padx=ModernTheme.SPACING["lg"], pady=ModernTheme.SPACING["lg"])
        
        return outer, content
    
    @staticmethod
    def create_button_group(parent: tk.Widget, theme: ThemeManager) -> tk.Frame:
        """
        Create a modern button group frame.
        
        Args:
            parent: Parent widget
            theme: ThemeManager instance
        
        Returns:
            tk.Frame widget
        """
        frame = tk.Frame(
            parent,
            bg=theme.get_color("bg_primary"),
        )
        return frame


class ModernColorScheme:
    """Pre-defined modern color schemes."""
    
    BLUE = {
        "primary": "#3B82F6",
        "accent": "#0EA5E9",
        "success": "#10B981",
        "danger": "#EF4444",
    }
    
    PURPLE = {
        "primary": "#8B5CF6",
        "accent": "#A78BFA",
        "success": "#10B981",
        "danger": "#EF4444",
    }
    
    GREEN = {
        "primary": "#10B981",
        "accent": "#34D399",
        "success": "#10B981",
        "danger": "#EF4444",
    }
    
    ORANGE = {
        "primary": "#F97316",
        "accent": "#FB923C",
        "success": "#10B981",
        "danger": "#EF4444",
    }
