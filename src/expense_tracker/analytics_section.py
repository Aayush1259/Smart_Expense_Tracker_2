"""
Analytics Section Module

"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from tkcalendar import DateEntry
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
import pandas as pd
import seaborn as sns
from typing import Any, Tuple, Optional
import logging
from datetime import date, timedelta

from .ml import (
    forecast_expenses_enhanced, forecast_expenses_daily_enhanced,
    goal_based_budget_recommendation, smart_expense_insights, spending_categories, balance_trend,
    detect_subscriptions, vendor_insights, detect_recent_anomalies,
    budget_levers, category_health_scores, what_if_projection,
    cashflow_calendar, refresh_insights_bundle, forecast_summary,
    mark_anomaly_expected, goals_projection, vendor_spike_alerts,
    audit_receipt_fields, load_debts, save_debts, debt_helper_summary,
    suggest_category_with_uncertainty, update_category_feedback
)
from .utils import parse_dates
from .modern_theme import ThemeManager, ModernTheme
from .receipt_capture import process_receipt
from .budget_manager import BudgetManager
from .ui_enhancements import ToastNotification, LoadingIndicator, EmptyState

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')

class ToolTip:
    """Tooltip widget for better UX."""
    def __init__(self, widget: tk.Widget, text: str, delay: int = 500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip_window = None
        self.timer_id = None
        widget.bind("<Enter>", self._on_enter)
        widget.bind("<Leave>", self._on_leave)
    
    def _on_enter(self, event=None):
        self.timer_id = self.widget.after(self.delay, self._show_tip)
    
    def _on_leave(self, event=None):
        if self.timer_id:
            self.widget.after_cancel(self.timer_id)
            self.timer_id = None
        self._hide_tip()
    
    def _show_tip(self):
        if self.tip_window:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                        background="#2C3E50", foreground="white",
                        relief=tk.FLAT, borderwidth=0, font=("Segoe UI", 9),
                        padx=10, pady=6)
        label.pack()
    
    def _hide_tip(self):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None

ALL_CATEGORIES = [
    "Food", "Transport", "Housing", "Utilities", "Entertainment",
    "Healthcare", "Education", "Shopping", "Insurance", "Other"
]

CATEGORY_COLORS = {
    "Food": "#FF5733",         
    "Transport": "#FFC300",    
    "Housing": "#C70039",      
    "Utilities": "#900C3F",    
    "Entertainment": "#581845",
    "Healthcare": "#28B463",   
    "Education": "#1F618D",    
    "Shopping": "#D4AC0D",     
    "Insurance": "#7D3C98",    
    "Other": "#566573"         
}

class AnalyticsFrame(ttk.Frame):
    def __init__(self, parent: tk.Widget, db: Any, theme_manager: ThemeManager = None, *args, **kwargs) -> None:
        """Initialize the AnalyticsFrame with modern theming and scrollable canvas."""
        super().__init__(parent, padding="0", *args, **kwargs)
        self.db = db
        self.panel_badges = {}
        self.theme_manager = theme_manager or ThemeManager(ttk.Style(), "light")
        self.current_canvas: Optional[FigureCanvasTkAgg] = None
        self.current_figure: Optional[plt.Figure] = None
        self.budget_manager = BudgetManager()
        self.toast = ToastNotification(self.winfo_toplevel())
        self.current_figure: Optional[plt.Figure] = None
        self.budget_manager = BudgetManager()
        
        # Create scrollable canvas container
        palette = self.theme_manager.current_palette
        
        # Create canvas and scrollbar
        self.scroll_canvas = tk.Canvas(self, bg=palette["bg_primary"], highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.scroll_canvas.yview)
        
        # Create scrollable frame inside canvas
        self.scrollable_frame = ttk.Frame(self.scroll_canvas, padding="10")
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))
        )
        
        self.canvas_window = self.scroll_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.scroll_canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Pack scrollbar and canvas
        self.scrollbar.pack(side="right", fill="y")
        self.scroll_canvas.pack(side="left", fill="both", expand=True)
        
        # Bind mousewheel for smooth scrolling (only when mouse is over the canvas)
        self.scroll_canvas.bind("<Enter>", self._bind_mousewheel)
        self.scroll_canvas.bind("<Leave>", self._unbind_mousewheel)
        
        # Bind canvas resize to adjust scrollable frame width
        self.scroll_canvas.bind('<Configure>', self._on_canvas_configure)
        
        self.create_widgets()
    
    def _bind_mousewheel(self, event):
        """Bind mousewheel when mouse enters the canvas."""
        self.scroll_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.scroll_canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.scroll_canvas.bind_all("<Button-5>", self._on_mousewheel)
    
    def _unbind_mousewheel(self, event):
        """Unbind mousewheel when mouse leaves the canvas."""
        self.scroll_canvas.unbind_all("<MouseWheel>")
        self.scroll_canvas.unbind_all("<Button-4>")
        self.scroll_canvas.unbind_all("<Button-5>")
    
    def _on_mousewheel(self, event):
        """Handle mousewheel scrolling with improved responsiveness."""
        # Increase scroll speed for better UX
        scroll_amount = 3  # units to scroll per wheel tick
        
        if event.num == 5 or event.delta < 0:
            # Scroll down
            self.scroll_canvas.yview_scroll(scroll_amount, "units")
        elif event.num == 4 or event.delta > 0:
            # Scroll up
            self.scroll_canvas.yview_scroll(-scroll_amount, "units")
    
    def _on_canvas_configure(self, event):
        """Adjust the width of the scrollable frame to match canvas width."""
        canvas_width = event.width
        self.scroll_canvas.itemconfig(self.canvas_window, width=canvas_width)
    
    def _show_loading(self, message: str = "Loading..."):
        """Show loading indicator."""
        palette = self.theme_manager.current_palette
        if hasattr(self, '_loading_label'):
            self._loading_label.config(text=f"⏳ {message}")
        else:
            self._loading_label = tk.Label(self.scrollable_frame, text=f"⏳ {message}",
                                          font=("Segoe UI", 10, "italic"),
                                          fg=palette["text_secondary"],
                                          bg=palette["bg_primary"])
            self._loading_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        self.scrollable_frame.update_idletasks()
    
    def _hide_loading(self):
        """Hide loading indicator."""
        if hasattr(self, '_loading_label'):
            self._loading_label.place_forget()

    def _darken_color(self, hex_color: str, factor: float = 0.8) -> str:
        """Darken a hex color for hover effects."""
        try:
            hex_color = hex_color.lstrip('#')
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            r, g, b = int(r * factor), int(g * factor), int(b * factor)
            return f'#{r:02x}{g:02x}{b:02x}'
        except:
            return hex_color

    def create_widgets(self) -> None:
        """Create and layout UI widgets for filtering, analysis, and charts with modern styling."""
        palette = self.theme_manager.current_palette
        fonts = ModernTheme.FONTS
        
        # Modern Summary Banner with gradient effect
        summary_outer = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        summary_outer.pack(fill=tk.X, pady=(0, 20), padx=16)
        
        # Shadow layer
        summary_shadow = tk.Frame(summary_outer, bg=palette["border"])
        summary_shadow.pack(fill=tk.X, padx=2, pady=2)
        
        summary_card = tk.Frame(summary_shadow, bg=palette["primary"])
        summary_card.pack(fill=tk.X)
        
        # Header with icon
        summary_header = tk.Frame(summary_card, bg=palette["primary"])
        summary_header.pack(fill=tk.X, padx=20, pady=(16, 8))
        
        tk.Label(summary_header, text="💼 Financial Overview", 
                font=("Segoe UI", 14, "bold"), fg="white", 
                bg=palette["primary"]).pack(side=tk.LEFT)
        
        # Summary content
        self.summary_label = tk.Label(
            summary_card, text="", font=("Segoe UI", 11), fg="white",
            bg=palette["primary"], anchor=tk.W, justify=tk.LEFT, wraplength=440
        )
        self.summary_label.pack(fill=tk.X, padx=20, pady=(0, 16))

        # Modern Filter Card
        filter_outer = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        filter_outer.pack(fill=tk.X, pady=(0, 20), padx=16)
        
        # Shadow layer
        filter_shadow = tk.Frame(filter_outer, bg=palette["border"])
        filter_shadow.pack(fill=tk.X, padx=1, pady=1)
        
        filter_card = tk.Frame(filter_shadow, bg=palette["bg_secondary"])
        filter_card.pack(fill=tk.X)
        
        # Header with icon
        filter_header = tk.Frame(filter_card, bg=palette["bg_secondary"])
        filter_header.pack(fill=tk.X, padx=20, pady=(18, 12))
        
        tk.Label(filter_header, text="🔍 Filters & Date Range", 
                font=("Segoe UI", 13, "bold"),
                fg=palette["primary"], bg=palette["bg_secondary"]).pack(side=tk.LEFT)
        
        # Filter content
        filter_content = tk.Frame(filter_card, bg=palette["bg_secondary"])
        filter_content.pack(fill=tk.X, padx=20, pady=(0, 18))
        
        self._create_date_range_widgets(filter_content)
        self._create_category_selection(filter_content)

        # Modern Analysis Controls Card
        analysis_outer = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        analysis_outer.pack(fill=tk.X, pady=(0, 20), padx=16)
        
        # Shadow layer
        analysis_shadow = tk.Frame(analysis_outer, bg=palette["border"])
        analysis_shadow.pack(fill=tk.X, padx=1, pady=1)
        
        analysis_card = tk.Frame(analysis_shadow, bg=palette["bg_secondary"])
        analysis_card.pack(fill=tk.X)
        
        analysis_inner = tk.Frame(analysis_card, bg=palette["bg_secondary"])
        analysis_inner.pack(fill=tk.X, padx=20, pady=18)
        
        # Left section - Analysis Type
        left_section = tk.Frame(analysis_inner, bg=palette["bg_secondary"])
        left_section.pack(side=tk.LEFT, fill=tk.Y)
        
        tk.Label(left_section, text="📊 Analysis Type", 
                font=("Segoe UI", 11, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, pady=(0, 8))
        
        self.analysis_type = tk.StringVar(value="Monthly")
        radio_frame = tk.Frame(left_section, bg=palette["bg_secondary"])
        radio_frame.pack(anchor=tk.W)
        
        for opt in ["Weekly", "Monthly", "Yearly"]:
            ttk.Radiobutton(radio_frame, text=opt, variable=self.analysis_type, 
                          value=opt).pack(side=tk.LEFT, padx=(0, 12))
        
        # Right section - Analyze Button with modern styling
        btn_container = tk.Frame(analysis_inner, bg=palette["bg_secondary"])
        btn_container.pack(side=tk.RIGHT, padx=8)
        
        # Button shadow
        btn_shadow = tk.Frame(btn_container, bg=palette["primary_dark"])
        btn_shadow.pack(padx=2, pady=2)
        
        analyze_btn = tk.Label(btn_shadow, text="▶ Analyze Data", 
                              font=("Segoe UI", 12, "bold"),
                              fg="white", bg=palette["success"], 
                              cursor="hand2", padx=32, pady=12)
        analyze_btn.pack()
        
        def analyze_click_handler(e):
            # Flash effect
            analyze_btn.config(bg="white", fg=palette["success"])
            analyze_btn.after(100, lambda: analyze_btn.config(bg=palette["success"], fg="white"))
            analyze_btn.after(120, self.show_analysis)
        
        analyze_btn.bind("<Button-1>", analyze_click_handler)
        
        def on_enter(e):
            analyze_btn.config(bg=self._darken_color(palette["success"], 0.9))
            btn_shadow.config(bg=palette["primary_dark"])
        def on_leave(e):
            analyze_btn.config(bg=palette["success"])
            btn_shadow.config(bg=palette["primary_dark"])
        
        analyze_btn.bind("<Enter>", on_enter)
        analyze_btn.bind("<Leave>", on_leave)

        # Modern Forecast Controls Card
        control_outer = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        control_outer.pack(fill=tk.X, pady=(0, 20), padx=16)
        
        # Shadow layer
        control_shadow = tk.Frame(control_outer, bg=palette["border"])
        control_shadow.pack(fill=tk.X, padx=1, pady=1)
        
        control_card = tk.Frame(control_shadow, bg=palette["bg_secondary"])
        control_card.pack(fill=tk.X)
        
        control_inner = tk.Frame(control_card, bg=palette["bg_secondary"])
        control_inner.pack(fill=tk.X, padx=20, pady=18)
        
        # Grid layout for controls
        control_grid = tk.Frame(control_inner, bg=palette["bg_secondary"])
        control_grid.pack(fill=tk.X)
        
        # Forecast Horizon section
        horizon_section = tk.Frame(control_grid, bg=palette["bg_secondary"])
        horizon_section.grid(row=0, column=0, sticky="w", padx=(0, 30))
        
        tk.Label(horizon_section, text="📅 Forecast Horizon", 
                font=("Segoe UI", 10, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, pady=(0, 6))
        
        horizon_inputs = tk.Frame(horizon_section, bg=palette["bg_secondary"])
        horizon_inputs.pack(anchor=tk.W)
        
        self.forecast_horizon = ttk.Combobox(horizon_inputs, values=[1, 3, 6, 9, 12], width=6)
        self.forecast_horizon.set(3)
        self.forecast_horizon.pack(side=tk.LEFT, padx=(0, 6))

        self.horizon_unit = ttk.Combobox(horizon_inputs, values=["Months", "Days"], 
                                        width=9, state="readonly")
        self.horizon_unit.set("Months")
        self.horizon_unit.bind("<<ComboboxSelected>>", lambda e: self._update_horizon_options())
        self.horizon_unit.pack(side=tk.LEFT)
        ToolTip(self.forecast_horizon, "Select number of periods to forecast")
        ToolTip(self.horizon_unit, "Choose time unit: Months or Days")
        
        # Savings Goal section
        goal_section = tk.Frame(control_grid, bg=palette["bg_secondary"])
        goal_section.grid(row=0, column=1, sticky="w", padx=(0, 30))
        
        tk.Label(goal_section, text="🎯 Monthly Savings Goal", 
                font=("Segoe UI", 10, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, pady=(0, 6))
        
        self.savings_goal_var = tk.StringVar(value="0")
        self.savings_goal_entry = ttk.Entry(goal_section, textvariable=self.savings_goal_var, 
                                           width=15, font=fonts["input"])
        self.savings_goal_entry.pack(anchor=tk.W)
        ToolTip(self.savings_goal_entry, "Enter monthly savings target for goal-based budgets")

        # Modern Insight Banner
        insight_outer = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        insight_outer.pack(fill=tk.X, pady=(0, 20), padx=16)
        
        # Shadow layer
        insight_shadow = tk.Frame(insight_outer, bg=palette["border"])
        insight_shadow.pack(fill=tk.X, padx=2, pady=2)
        
        insight_card = tk.Frame(insight_shadow, bg=palette["info"])
        insight_card.pack(fill=tk.X)
        
        # Icon and header
        insight_header = tk.Frame(insight_card, bg=palette["info"])
        insight_header.pack(fill=tk.X, padx=20, pady=(14, 8))
        
        tk.Label(insight_header, text="💡 Smart Insights", 
                font=("Segoe UI", 11, "bold"),
                fg="white", bg=palette["info"]).pack(side=tk.LEFT)
        
        self.forecast_insight = tk.Label(insight_card, text="", 
                                        font=("Segoe UI", 10), 
                                        fg="white", bg=palette["info"], 
                                        anchor=tk.W, justify=tk.LEFT, wraplength=700)
        self.forecast_insight.pack(fill=tk.X, padx=20, pady=(0, 14))

        # Modern AI Dashboard with clean layout
        ai_container = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        ai_container.pack(fill=tk.BOTH, expand=True, pady=10, padx=16)
        
        # Elegant header
        header_frame = tk.Frame(ai_container, bg=palette["bg_primary"])
        header_frame.pack(fill=tk.X, pady=(0, 16))
        
        tk.Label(header_frame, text="Analytics", 
                font=("Segoe UI", 18, "bold"), fg=palette["primary"], 
                bg=palette["bg_primary"]).pack(anchor=tk.W)
        
        tk.Label(header_frame, text="Smart insights from machine learning", 
                font=("Segoe UI", 10), fg=palette["text_secondary"], 
                bg=palette["bg_primary"]).pack(anchor=tk.W, pady=(2, 0))
        
        # Grid container with proper constraints
        ai_grid = tk.Frame(ai_container, bg=palette["bg_primary"])
        ai_grid.pack(fill=tk.BOTH, expand=True)
        
        # Streamlined feature list  
        ai_buttons = [
            ("📈 Forecast", self.show_forecast, palette["danger"], 
             "Next months"),
            ("📊 Compare", self.show_comparative_analytics, palette["warning"],
             "Track trends"),
            ("💚 Health", self.show_financial_health_card, palette["success"],
             "Wellness check"),
            ("⚡ Anomalies", self.show_anomalies, palette["danger"],
             "Unusual spending"),
            ("💰 Budget", self.show_budget_planner, palette["warning"],
             "Spending limits"),
            ("🎯 Savings", self.show_savings_goals, palette["success"],
             "Track goals")
        ]
        
        row = 0
        col = 0
        max_cols = 2
        
        for text, command, color, description in ai_buttons:
            # Modern card container
            card_frame = tk.Frame(ai_grid, bg=palette["bg_primary"])
            card_frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            
            # Shadow layer for depth
            shadow = tk.Frame(card_frame, bg="#ddd")
            shadow.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
            
            # Main card
            card = tk.Frame(shadow, bg=color, cursor="hand2")
            card.pack(fill=tk.BOTH, expand=True)
            
            # Content area
            content = tk.Frame(card, bg=color)
            content.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)
            
            # Title - shortened for space
            title = tk.Label(content, text=text, font=("Segoe UI", 12, "bold"),
                           fg="white", bg=color, cursor="hand2", anchor=tk.W)
            title.pack(fill=tk.X, pady=(0, 3))
            
            # Description with proper wrapping
            desc = tk.Label(content, text=description, font=("Segoe UI", 9),
                          fg="white", bg=color, cursor="hand2", anchor=tk.W,
                          wraplength=160, justify=tk.LEFT)
            desc.pack(fill=tk.X)
            
            # Click handler with smooth animation
            def make_handler(cmd, c=card, cont=content, t=title, d=desc, orig=color):
                def handler(e):
                    c.config(bg="white")
                    cont.config(bg="white")
                    t.config(bg="white", fg=orig)
                    d.config(bg="white", fg=orig)
                    c.after(100, lambda: [
                        c.config(bg=orig), cont.config(bg=orig),
                        t.config(bg=orig, fg="white"), d.config(bg=orig, fg="white")
                    ])
                    c.after(120, cmd)
                return handler
            
            # Bind click events
            for w in [card, content, title, desc]:
                w.bind("<Button-1>", make_handler(command))
            
            # Hover effect
            def on_enter(e, c=card, cont=content, t=title, d=desc, orig=color):
                dark = self._darken_color(orig, 0.9)
                c.config(bg=dark)
                cont.config(bg=dark)
                t.config(bg=dark)
                d.config(bg=dark)
            
            def on_leave(e, c=card, cont=content, t=title, d=desc, orig=color):
                c.config(bg=orig)
                cont.config(bg=orig)
                t.config(bg=orig)
                d.config(bg=orig)
            
            for w in [card, content, title, desc]:
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Configure grid for responsive layout
        ai_grid.columnconfigure(0, weight=1, minsize=180)
        ai_grid.columnconfigure(1, weight=1, minsize=180)
        for i in range(row + 1):
            ai_grid.rowconfigure(i, weight=0, minsize=70)
        
        # Spacer
        tk.Frame(self.scrollable_frame, bg=palette["bg_primary"], height=20).pack()
        
        # More Tools section
        self._create_labs_section()
        
        # Divider
        tk.Frame(self.scrollable_frame, bg=palette["bg_primary"], height=20).pack()
        
        # Visualizations header
        viz_header = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        viz_header.pack(fill=tk.X, padx=16, pady=(0, 12))
        
        tk.Label(viz_header, text="📊 Data Visualizations", 
                font=("Segoe UI", 16, "bold"),
                fg=palette["primary"], bg=palette["bg_primary"]).pack(anchor=tk.W)
        
        self.canvas_frame = ttk.Frame(self.scrollable_frame)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=8)

        # Initialize Summary
        self.update_summary()

    def _add_panel(self, parent: ttk.Frame, name: str) -> tk.Frame:
        palette = self.theme_manager.current_palette
        
        # Outer container for spacing
        outer = tk.Frame(parent, bg=palette["bg_primary"], bd=0)
        outer.pack(fill=tk.X, padx=16, pady=10)
        
        # Card container with subtle shadow
        card = tk.Frame(outer, bg=palette["bg_secondary"], relief=tk.FLAT, bd=0)
        card.pack(fill=tk.BOTH, expand=True, padx=3, pady=3)
        
        # Inner padding frame
        inner = tk.Frame(card, bg=palette["bg_secondary"])
        inner.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        
        # Header with gradient-like background
        header = tk.Frame(inner, bg=palette["primary"], height=40)
        header.pack(fill=tk.X, pady=(0, 8))
        header.pack_propagate(False)
        
        # Title with icon
        icon_map = {"Insights": "💡", "Risks": "⚠️", "Vendors & Health": "📊", "Simulators": "🎯"}
        icon = icon_map.get(name, "📌")
        title = tk.Label(header, text=f"{icon}  {name}", font=("Segoe UI", 11, "bold"), 
                        fg=palette["bg_primary"], bg=palette["primary"])
        title.pack(side=tk.LEFT, padx=12, pady=8)
        
        # Badge with rounded appearance
        badge = tk.Label(header, text="OK", fg=palette["bg_primary"], bg=palette["success"], 
                        font=("Segoe UI", 9, "bold"), padx=10, pady=4)
        badge.pack(side=tk.RIGHT, padx=10, pady=6)
        
        # Toggle button with style
        toggle = tk.Label(header, text="▼", fg=palette["bg_primary"], bg=palette["primary"],
                         font=("Segoe UI", 10), cursor="hand2")
        toggle.pack(side=tk.RIGHT, padx=6)
        
        # Content area
        content = tk.Frame(inner, bg=palette["bg_secondary"])
        content.pack(fill=tk.X, padx=8, pady=(0, 8))

        def _toggle(event=None):
            if content.winfo_viewable():
                content.pack_forget()
                toggle.config(text="▶")
            else:
                content.pack(fill=tk.X, padx=8, pady=(0, 8))
                toggle.config(text="▼")

        toggle.bind("<Button-1>", _toggle)
        header.bind("<Button-1>", _toggle)
        self.panel_badges[name] = badge
        return content

    def _create_labs_section(self) -> None:
        """Create compact tools section."""
        palette = self.theme_manager.current_palette
        
        # Container
        tools_container = tk.Frame(self.scrollable_frame, bg=palette["bg_primary"])
        tools_container.pack(fill=tk.X, pady=10, padx=16)
        
        # Simple header
        header = tk.Frame(tools_container, bg=palette["bg_primary"])
        header.pack(fill=tk.X, pady=(0, 12))
        
        tk.Label(header, text="🔧 More Tools", 
                font=("Segoe UI", 16, "bold"), fg=palette["primary"], 
                bg=palette["bg_primary"]).pack(anchor=tk.W)
        
        tk.Label(header, text="Additional analysis features", 
                font=("Segoe UI", 10), fg=palette["text_secondary"], 
                bg=palette["bg_primary"]).pack(anchor=tk.W, pady=(2, 0))
        
        # Grid
        tools_grid = tk.Frame(tools_container, bg=palette["bg_primary"])
        tools_grid.pack(fill=tk.X)
        
        # Compact tool list
        tools = [
            ("💡 Insights", self.refresh_insights, palette["info"]),
            ("🔮 What-If", self.show_what_if, palette["warning"]),
            ("📅 Cashflow", self.show_cashflow_calendar, palette["primary"]),
            ("💳 Debt", self.show_debt_helper, palette["danger"]),
            ("🧾 Receipts", self.show_receipt_audit, palette["success"]),
            ("🏪 Vendors", self.show_vendors, palette["info"])
        ]
        
        row = 0
        col = 0
        max_cols = 3
        
        for text, command, color in tools:
            # Compact button
            btn_frame = tk.Frame(tools_grid, bg=palette["bg_primary"])
            btn_frame.grid(row=row, column=col, padx=6, pady=6, sticky="ew")
            
            shadow = tk.Frame(btn_frame, bg="#ddd")
            shadow.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
            
            btn = tk.Frame(shadow, bg=color, cursor="hand2")
            btn.pack(fill=tk.BOTH, expand=True)
            
            label = tk.Label(btn, text=text, font=("Segoe UI", 10, "bold"),
                           fg="white", bg=color, cursor="hand2", pady=10)
            label.pack(fill=tk.BOTH, expand=True)
            
            # Click handler
            def make_handler(cmd, b=btn, l=label, orig=color):
                def handler(e):
                    b.config(bg="white")
                    l.config(bg="white", fg=orig)
                    b.after(80, lambda: [b.config(bg=orig), l.config(bg=orig, fg="white")])
                    b.after(100, cmd)
                return handler
            
            for w in [btn, label]:
                w.bind("<Button-1>", make_handler(command))
            
            # Hover
            def on_enter(e, b=btn, l=label, orig=color):
                dark = self._darken_color(orig, 0.9)
                b.config(bg=dark)
                l.config(bg=dark)
            
            def on_leave(e, b=btn, l=label, orig=color):
                b.config(bg=orig)
                l.config(bg=orig)
            
            for w in [btn, label]:
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Configure grid
        for i in range(max_cols):
            tools_grid.columnconfigure(i, weight=1, minsize=110)

    def _create_button_grid(self, parent: tk.Frame, buttons: list) -> None:
        """Create a responsive grid of styled buttons with shadows."""
        palette = self.theme_manager.current_palette
        
        # Grid container
        grid = tk.Frame(parent, bg=palette["bg_secondary"])
        grid.pack(fill=tk.X, padx=6, pady=10)
        
        row = 0
        col = 0
        max_cols = 4
        
        for text, command in buttons:
            # Button with subtle shadow
            btn_outer = tk.Frame(grid, bg=palette["bg_primary"], relief=tk.FLAT, bd=0)
            btn_outer.grid(row=row, column=col, padx=10, pady=10, sticky="ew")
            
            # Styled button with softer border
            btn_frame = tk.Frame(btn_outer, bg=palette["primary"], relief=tk.FLAT, bd=0, cursor="hand2")
            btn_frame.pack(fill=tk.BOTH, expand=True, padx=3, pady=3)
            
            btn_label = tk.Label(btn_frame, text=text, font=("Segoe UI", 10, "bold"),
                               fg=palette["bg_primary"], bg=palette["primary"], cursor="hand2")
            btn_label.pack(padx=18, pady=11)
            
            # Bind click events with flash effect
            def make_handler(cmd, frame=btn_frame, label=btn_label):
                def handler(e):
                    # Quick flash effect
                    original_bg = frame.cget("bg")
                    frame.config(bg="#ffffff")
                    label.config(bg="#ffffff", fg=palette["primary"])
                    frame.after(80, lambda: [frame.config(bg=original_bg), label.config(bg=original_bg, fg=palette["bg_primary"])])
                    frame.after(100, cmd)
                return handler
            
            btn_frame.bind("<Button-1>", make_handler(command, btn_frame, btn_label))
            btn_label.bind("<Button-1>", make_handler(command, btn_frame, btn_label))
            
            # Hover effects
            def on_enter(e, frame=btn_frame, label=btn_label):
                frame.config(bg=palette["info"])
                label.config(bg=palette["info"])
            
            def on_leave(e, frame=btn_frame, label=btn_label):
                frame.config(bg=palette["primary"])
                label.config(bg=palette["primary"])
            
            btn_frame.bind("<Enter>", on_enter)
            btn_frame.bind("<Leave>", on_leave)
            btn_label.bind("<Enter>", on_enter)
            btn_label.bind("<Leave>", on_leave)
            
            # Add tooltips
            tooltip_map = {
                "🔄 Refresh": "Batch-run all insights at once",
                "💚 Health": "View category health scores A-F",
                "📅 Cashflow": "See spike days and subscription dates",
                "🎯 Goals": "Project month-end balance vs savings goal",
                "🔁 Subscriptions": "Find recurring subscriptions to optimize",
                "⚡ Anomalies": "Flag unusual expenses for review",
                "📈 Spikes": "Alert on vendor spending surges",
                "🏪 Vendors": "Top vendors by spend and growth",
                "🔮 What-If": "Simulate budget cuts and income changes",
                "💳 Debt Helper": "Compare avalanche vs snowball payoff",
                "🧾 Receipt Audit": "Review OCR accuracy and improve categorization"
            }
            if text in tooltip_map:
                ToolTip(btn_frame, tooltip_map[text])
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Configure grid weights
        for i in range(max_cols):
            grid.columnconfigure(i, weight=1)

    def _set_badge(self, panel: str, status: str, level: str = "ok") -> None:
        palette = self.theme_manager.current_palette
        badge = self.panel_badges.get(panel)
        if not badge:
            return
        # Pulse effect on update
        original_font = badge.cget("font")
        badge.config(font=("Segoe UI", 10, "bold"))
        self.after(150, lambda: badge.config(font=original_font))
        
        if level == "alert":
            badge.config(text=status, bg=palette["danger"], fg=palette["bg_primary"])
        elif level == "warn":
            badge.config(text=status, bg=palette["warning"], fg=palette["bg_primary"])
        else:
            badge.config(text=status, bg=palette["success"], fg=palette["bg_primary"])

    def _create_date_range_widgets(self, parent: tk.Frame) -> None:
        """Create modern date range selection widgets."""
        palette = self.theme_manager.current_palette
        
        # Date range section
        date_section = tk.Frame(parent, bg=palette["bg_secondary"])
        date_section.pack(fill=tk.X, pady=(0, 12))
        
        tk.Label(date_section, text="📅 Date Range", 
                font=("Segoe UI", 10, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, pady=(0, 8))
        
        # Date inputs container
        date_inputs = tk.Frame(date_section, bg=palette["bg_secondary"])
        date_inputs.pack(anchor=tk.W)
        
        tk.Label(date_inputs, text="From:", 
                font=("Segoe UI", 9),
                fg=palette["text_secondary"], bg=palette["bg_secondary"]).grid(row=0, column=0, padx=(0, 6), sticky="e")
        self.start_date = DateEntry(date_inputs, width=13, background=palette["bg_secondary"], 
                                    foreground=palette["text_primary"], date_pattern="yyyy-mm-dd")
        self.start_date.set_date(date.today() - timedelta(days=365))
        self.start_date.grid(row=0, column=1, padx=(0, 20))
        
        tk.Label(date_inputs, text="To:", 
                font=("Segoe UI", 9),
                fg=palette["text_secondary"], bg=palette["bg_secondary"]).grid(row=0, column=2, padx=(0, 6), sticky="e")
        self.end_date = DateEntry(date_inputs, width=13, background=palette["bg_secondary"], 
                                  foreground=palette["text_primary"], date_pattern="yyyy-mm-dd")
        self.end_date.grid(row=0, column=3)

    def _create_category_selection(self, parent: tk.Frame) -> None:
        """Create modern multi-select category widget."""
        palette = self.theme_manager.current_palette
        
        # Category section
        cat_section = tk.Frame(parent, bg=palette["bg_secondary"])
        cat_section.pack(fill=tk.X)
        
        tk.Label(cat_section, text="🏷️ Categories", 
                font=("Segoe UI", 10, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, pady=(0, 8))
        
        # Listbox with custom styling
        listbox_frame = tk.Frame(cat_section, bg=palette["bg_secondary"])
        listbox_frame.pack(fill=tk.X)
        
        self.category_listbox = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, 
                                          height=5, exportselection=False,
                                          bg=palette["bg_primary"], fg=palette["text_primary"],
                                          selectbackground=palette["primary"],
                                          selectforeground="white",
                                          relief=tk.FLAT, bd=1,
                                          highlightthickness=1,
                                          highlightcolor=palette["primary"],
                                          font=("Segoe UI", 9))
        for cat in ALL_CATEGORIES:
            self.category_listbox.insert(tk.END, cat)
        self.category_listbox.pack(fill=tk.X)

    def update_summary(self) -> None:
        """Update the summary label with overall expense insights."""
        try:
            data = pd.DataFrame(
                self.db.get_expenses(),
                columns=["id", "date", "amount", "category", "description"]
            )
            insights = smart_expense_insights(data)
            self.summary_label.config(text=f"Expense Insights: {insights}")
        except Exception as e:
            logging.error(f"Error updating summary: {e}")
            self.summary_label.config(text="Error loading insights")

    def show_analysis(self) -> None:
        """Retrieve and filter expense data, then display a bar chart and a pie chart."""
        try:
            # Show loading indicator
            loader = LoadingIndicator(self, "Analyzing expenses...")
            loader.show()
            
            data = pd.DataFrame(
                self.db.get_expenses(),
                columns=["id", "date", "amount", "category", "description"]
            )
            
            loader.hide()
            
            if data.empty:
                # Show empty state
                EmptyState.show(self.canvas_frame,
                              icon="📊",
                              title="No Expense Data",
                              message="Add some expenses to see analytics and insights",
                              action_text="Go to Entry",
                              action_callback=lambda: self.toast.show("Switch to 'Add Expense' tab", toast_type="info"))
                return
                return

            data = parse_dates(data, "date")
            data = self._apply_date_filter(data)
            if data.empty:
                messagebox.showinfo("No Data", "No expense data within the selected date range.")
                return

            data = self._apply_category_filter(data)
            if data.empty:
                messagebox.showinfo("No Data", "No expense data for the selected categories.")
                return

            self._clear_charts()
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6, 6.6))
            sns.set_style("whitegrid")
            palette = self.theme_manager.current_palette
            sns.set_palette([palette["danger"], palette["warning"], palette["info"]])
            data.set_index("date", inplace=True)

            freq, label = self._get_resample_params()
            df_resampled = data.resample(freq)[["amount"]].sum()
            self.plot_barchart(ax1, df_resampled, label)
            self.plot_pie_chart(ax2, data.reset_index())
            
            fig.tight_layout(pad=2.0)
            self.plot_canvas(fig)
        except Exception as e:
            logging.error(f"Error in show_analysis: {e}")
            messagebox.showerror("Analysis Error", f"Error generating analysis: {e}")

    def _apply_date_filter(self, data: pd.DataFrame) -> pd.DataFrame:
        """Filter the data by the selected date range."""
        try:
            start = pd.to_datetime(self.start_date.get_date())
            end = pd.to_datetime(self.end_date.get_date())
            return data[(data["date"] >= start) & (data["date"] <= end)]
        except Exception as e:
            logging.error(f"Error applying date filter: {e}")
            return data

    def _apply_category_filter(self, data: pd.DataFrame) -> pd.DataFrame:
        """Filter the data by the selected categories."""
        try:
            selected_indices = self.category_listbox.curselection()
            if selected_indices:
                selected_cats = [self.category_listbox.get(i) for i in selected_indices]
                data = data[data["category"].isin(selected_cats)]
            return data
        except Exception as e:
            logging.error(f"Error applying category filter: {e}")
            return data

    def _get_resample_params(self) -> Tuple[str, str]:
        """Return resampling parameters based on the analysis type."""
        freq = self.analysis_type.get()
        if freq == "Weekly":
            return "W-MON", "Weekly"
        elif freq == "Monthly":
            return "ME", "Monthly"
        else:
            return "YE", "Yearly"

    def _update_horizon_options(self) -> None:
        unit = self.horizon_unit.get()
        if unit == "Days":
            self.forecast_horizon["values"] = [7, 30, 90]
            if int(self.forecast_horizon.get() or 0) not in [7, 30, 90]:
                self.forecast_horizon.set(30)
        else:
            self.forecast_horizon["values"] = [1, 3, 6, 9, 12]
            if int(self.forecast_horizon.get() or 0) not in [1, 3, 6, 9, 12]:
                self.forecast_horizon.set(3)

    def plot_barchart(self, ax: Any, df: pd.DataFrame, label: str) -> None:
        """Plot a bar chart for aggregated expense amounts."""
        try:
            palette = self.theme_manager.current_palette
            if df.empty:
                ax.text(0.5, 0.5, "No data", ha="center", va="center", color=palette["primary"], fontsize=12)
                return

            # Text labels: on a date axis each bar is less than one day wide and cannot be seen.
            style = {"Weekly": "%d %b %y", "Monthly": "%b %y", "Yearly": "%Y"}[label]
            names = df.index.strftime(style)
            bars = ax.bar(names, df["amount"], color=palette["primary"], edgecolor='white', linewidth=1.5)
            ax.set_title(f"{label} Expense Trend", fontsize=14, fontweight="bold", color=palette["primary"], pad=15)
            ax.set_ylabel("Total Amount (₹)", fontsize=11, fontweight="bold")

            ax.set_xticks(range(0, len(names), len(names) // 12 + 1))

            # Rotate x-axis labels to prevent overlap
            for label in ax.get_xticklabels():
                label.set_rotation(45)
                label.set_ha('right')
                label.set_fontsize(9)

            # Add value labels on bars
            if len(df) <= 20:
                for bar in bars:
                    height = bar.get_height()
                    label_str = f'₹{height/1000:.1f}k' if height >= 1000 else f'₹{height:,.0f}'
                    ax.annotate(
                        label_str,
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', color=palette["text_primary"], fontsize=8, fontweight="bold"
                    )
            else:
                ax.text(0.5, 0.95, "Labels skipped (too many bars)",
                        ha='center', va='top', transform=ax.transAxes,
                        fontsize=9, color=palette["text_secondary"])

            ax.tick_params(axis="both", labelsize=9)
            ax.tick_params(axis="x", rotation=45)
            ax.grid(True, linestyle="--", alpha=0.4, axis='y')
            ax.set_axisbelow(True)
            
            # Ensure enough space for labels
            ax.margins(y=0.1)
        except Exception as e:
            logging.error(f"Error plotting bar chart: {e}")

    def plot_pie_chart(self, ax: Any, data: pd.DataFrame) -> None:
        """Plot a pie chart of expense distribution by category."""
        try:
            palette = self.theme_manager.current_palette
            cat_totals = data.groupby("category")["amount"].sum().sort_values(ascending=False)
            
            if cat_totals.empty:
                ax.text(0.5, 0.5, "No data", ha="center", va="center", color=palette["primary"], fontsize=12)
            else:
                colors = [CATEGORY_COLORS.get(cat, palette["info"]) for cat in cat_totals.index]
                explode = [0.05] * len(cat_totals)  # Slightly separate all slices
                
                # Create pie chart with better label positioning
                wedges, texts, autotexts = ax.pie(
                    cat_totals, 
                    labels=None,  # Don't show labels initially
                    autopct=lambda share: f'{share:.0f}%' if share >= 5 else '',  # small slices have no room
                    startangle=90, 
                    colors=colors, 
                    explode=explode,
                    textprops={
                        'fontsize': 9, 
                        'color': 'white',
                        'fontweight': 'bold',
                        'ha': 'center'
                    },
                    pctdistance=0.75,
                    wedgeprops={
                        'edgecolor': 'white',
                        'linewidth': 1.5
                    }
                )
                
                # Add legend for categories instead of overlapping labels
                ax.legend(
                    cat_totals.index,
                    loc='center left',
                    bbox_to_anchor=(0.98, 0.5),
                    fontsize=8,
                    frameon=False,
                )
                
                ax.set_anchor("W")  # leaves room for the legend
                ax.set_title("Expense Distribution by Category", fontsize=14, fontweight="bold", color=palette["primary"], pad=15)
                
        except Exception as e:
            logging.error(f"Error plotting pie chart: {e}")

    def show_forecast(self) -> None:
        """Display forecasted expense data with confidence bands."""
        try:
            self._show_loading("Generating forecast...")
            data = self._get_data()
            if data.empty:
                self._hide_loading()
                return

            try:
                horizon = int(self.forecast_horizon.get() or 3)
            except ValueError:
                horizon = 3
            unit = self.horizon_unit.get()
            if unit == "Days":
                horizons = sorted({7, 30, 90, horizon})
                results = forecast_expenses_daily_enhanced(data, horizons_days=horizons)
            else:
                horizons = sorted({1, 3, 6, horizon})
                results = forecast_expenses_enhanced(data, horizons=horizons)

            if not results:
                messagebox.showinfo(
                    "Forecast",
                    "Not enough history to forecast yet.\n\n"
                    "Monthly forecasts need at least 12 months of expenses, and daily "
                    "forecasts need at least 90 days. Until then, a trend would mostly be noise.",
                )
                return

            self._clear_charts()
            palette = self.theme_manager.current_palette
            fig, ax = plt.subplots(figsize=(10, 5))
            colors = [palette["danger"], palette["warning"], palette["info"], palette["primary"]]
            insight_text = ""
            for idx, h in enumerate(horizons):
                fdf = results.get(h)
                if fdf is None or fdf.empty:
                    continue
                color = colors[idx % len(colors)]
                ax.plot(fdf["date"], fdf["forecast"], marker='o', color=color, label=f"{h} {unit}", linewidth=2)
                if "lower" in fdf and "upper" in fdf:
                    ax.fill_between(fdf["date"], fdf["lower"], fdf["upper"], color=color, alpha=0.12)
                if h == horizon:
                    insight_text = forecast_summary(fdf)

            title_unit = "Day" if unit == "Days" else "Month"
            ax.set_title(f"Forecasts ({title_unit} Horizons)", fontsize=14, fontweight="bold", color=palette["danger"], pad=15)
            ax.set_xlabel("Forecast Date", fontsize=11, fontweight="bold")
            ax.set_ylabel("Forecast Amount (₹)", fontsize=11, fontweight="bold")
            
            # Better x-axis label handling
            locator = mdates.AutoDateLocator()
            formatter = mdates.ConciseDateFormatter(locator)
            ax.xaxis.set_major_locator(locator)
            ax.xaxis.set_major_formatter(formatter)
            
            # Rotate x-axis labels
            for label in ax.get_xticklabels():
                label.set_rotation(45)
                label.set_ha('right')
                label.set_fontsize(9)
            
            ax.tick_params(axis="both", labelsize=9)
            ax.grid(True, linestyle="--", alpha=0.4)
            ax.set_axisbelow(True)
            ax.legend(loc='upper left', fontsize=10, frameon=True, fancybox=True, shadow=True)
            
            # Adjust layout
            fig.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
            fig.tight_layout(pad=2.0)
            self.plot_canvas(fig)
            self.forecast_insight.config(text=insight_text)
            self._hide_loading()
        except Exception as e:
            self._hide_loading()
            logging.error(f"Error in show_forecast: {e}")
            messagebox.showerror("Forecast Error", f"Error generating forecast: {e}")

    def show_budget_recommendation(self) -> None:
        """Display goal-aware budget recommendations per category."""
        try:
            data = self._get_data()
            if data.empty:
                return

            try:
                goal_val = float(self.savings_goal_var.get() or 0)
            except ValueError:
                goal_val = 0.0

            recommendations = goal_based_budget_recommendation(data, savings_goal=goal_val)
            if not recommendations:
                messagebox.showinfo("Budget Recommendation", "Not enough data for recommendations.")
                return

            levers = budget_levers(data, savings_goal=goal_val)

            self._clear_charts()
            palette = self.theme_manager.current_palette
            fig, ax = plt.subplots(figsize=(10, 5))
            categories = list(recommendations.keys())
            budget_values = list(recommendations.values())
            bars = ax.bar(categories, budget_values, color=palette["warning"], edgecolor='white', linewidth=1.5)
            
            # Add value labels on bars
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'₹{height:,.0f}',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3), textcoords="offset points",
                           ha='center', va='bottom', fontsize=9, fontweight='bold')
            
            title = "Goal-Based Budget" if goal_val > 0 else "Budget Recommendations"
            ax.set_title(title, fontsize=14, fontweight="bold", color=palette["warning"], pad=15)
            ax.set_xlabel("Category", fontsize=11, fontweight="bold")
            ax.set_ylabel("Recommended Budget (₹)", fontsize=11, fontweight="bold")
            
            # Rotate category labels to prevent overlap
            for label in ax.get_xticklabels():
                label.set_rotation(45)
                label.set_ha('right')
                label.set_fontsize(9)
            
            ax.tick_params(axis="both", labelsize=9)
            ax.grid(True, linestyle="--", alpha=0.4, axis='y')
            ax.set_axisbelow(True)
            
            fig.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.20)
            fig.tight_layout(pad=2.0)
            self.plot_canvas(fig)

            if levers:
                lines = [f"{l['category']}: -{int(l['cut_pct']*100)}% → save ₹{l['savings']:.0f}" for l in levers[:5]]
                messagebox.showinfo("Levers", "\n".join(lines))
        except Exception as e:
            logging.error(f"Error in show_budget_recommendation: {e}")
            messagebox.showerror("Budget Error", f"Error generating recommendations: {e}")

    def show_spending_categories(self) -> None:
        """Display spending categorized as Must, Need, and Want."""
        try:
            data = self._get_data()
            if data.empty:
                return
            
            spending_data = spending_categories(data)
            palette = self.theme_manager.current_palette
            self._clear_charts()
            fig, ax = plt.subplots(figsize=(6, 3))
            categories = list(spending_data.keys())
            amounts = list(spending_data.values())
            colors = [CATEGORY_COLORS.get(cat, palette["info"]) for cat in categories]
            ax.bar(categories, amounts, color=colors)
            ax.set_title("Spending Categories", fontsize=14, fontweight="bold", color=palette["info"])
            ax.set_xlabel("Category", fontsize=12)
            ax.set_ylabel("Amount Spent (₹)", fontsize=12)
            ax.tick_params(axis="both", labelsize=10)
            self.plot_canvas(fig)
        except Exception as e:
            logging.error(f"Error in show_spending_categories: {e}")
            messagebox.showerror("Spending Error", f"Error generating chart: {e}")

    def show_balance_trend(self) -> None:
        """Display cumulative balance trend over time."""
        try:
            data = self._get_data()
            if data.empty:
                return
            
            trend_data = balance_trend(data)
            if trend_data is None or trend_data.empty:
                messagebox.showinfo("Trend", "No trend data available.")
                return
            
            self._clear_charts()
            palette = self.theme_manager.current_palette
            fig, ax = plt.subplots(figsize=(6, 3))
            ax.plot(trend_data["date"], trend_data["cumulative"], color=palette["success"], marker="o")
            ax.set_title("Balance Trend", fontsize=14, fontweight="bold", color=palette["success"])
            ax.set_xlabel("Date", fontsize=12)
            ax.set_ylabel("Cumulative Amount (₹)", fontsize=12)
            locator = mdates.AutoDateLocator()
            formatter = mdates.ConciseDateFormatter(locator)
            ax.xaxis.set_major_locator(locator)
            ax.xaxis.set_major_formatter(formatter)
            ax.tick_params(axis="both", labelsize=10)
            self.plot_canvas(fig)
        except Exception as e:
            logging.error(f"Error in show_balance_trend: {e}")
            messagebox.showerror("Trend Error", f"Error generating trend: {e}")

    def show_subscriptions(self) -> None:
        """Display detected recurring subscriptions in professional dialog."""
        try:
            palette = self.theme_manager.current_palette
            data = self._get_data(include_description=True)
            subs = detect_subscriptions(data)
            
            if not subs:
                messagebox.showinfo("Subscriptions", "✅ No recurring subscriptions detected.")
                self._set_badge("Risks", "OK", level="ok")
                return
            
            top = tk.Toplevel(self)
            top.title("🔁 Recurring Subscriptions")
            top.geometry("650x500")
            top.configure(bg=palette["bg_primary"])
            
            # Header
            header = tk.Frame(top, bg=palette["primary"], height=80)
            header.pack(fill=tk.X)
            header.pack_propagate(False)
            
            title = tk.Label(header, text="🔁 Recurring Subscriptions Detected", font=("Segoe UI", 16, "bold"),
                            fg=palette["bg_primary"], bg=palette["primary"])
            title.pack(pady=(15, 5))
            
            subtitle = tk.Label(header, text="Optimize your recurring expenses and cancel unused subscriptions",
                               font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["primary"])
            subtitle.pack()
            
            # Content
            content = tk.Frame(top, bg=palette["bg_primary"])
            content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
            
            # Info card
            info_card = tk.Frame(content, bg=palette["warning"])
            info_card.pack(fill=tk.X, pady=(0, 12))
            
            total_monthly = sum(s['avg_amount'] for s in subs)
            info_text = tk.Label(info_card, 
                                text=f"💡 Found {len(subs)} subscriptions • Total: ~₹{total_monthly:,.0f}/month",
                                font=("Segoe UI", 10, "bold"), fg=palette["bg_primary"], 
                                bg=palette["warning"], padx=12, pady=10)
            info_text.pack(fill=tk.X)
            
            # List with scrollbar
            list_frame = tk.Frame(content, bg=palette["bg_secondary"])
            list_frame.pack(fill=tk.BOTH, expand=True)
            
            scrollbar = ttk.Scrollbar(list_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            listbox = tk.Listbox(list_frame, font=("Consolas", 9), bg=palette["bg_secondary"],
                                fg=palette["text_primary"], selectbackground=palette["primary"],
                                yscrollcommand=scrollbar.set, relief=tk.FLAT, bd=0)
            listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
            scrollbar.config(command=listbox.yview)
            
            for s in subs:
                frequency = f"{int(s['median_gap_days'])} days"
                if s['median_gap_days'] >= 28 and s['median_gap_days'] <= 32:
                    frequency = "Monthly"
                elif s['median_gap_days'] >= 88 and s['median_gap_days'] <= 92:
                    frequency = "Quarterly"
                elif s['median_gap_days'] >= 360:
                    frequency = "Yearly"
                
                action_emoji = "⚠️" if s['avg_amount'] > 500 else "ℹ️"
                listbox.insert(tk.END, 
                    f"{action_emoji} {s['description']:30s} | ₹{s['avg_amount']:>8,.0f} | "
                    f"{frequency:12s} | {s['count']} times")
            
            self._set_badge("Risks", "Needs Review", level="warn")
            
        except Exception as e:
            logging.error(f"Error in show_subscriptions: {e}")
            messagebox.showerror("Subscriptions Error", f"Error detecting subscriptions: {e}")

    def show_vendors(self) -> None:
        """Display top vendor insights in professional dialog."""
        try:
            palette = self.theme_manager.current_palette
            data = self._get_data(include_description=True)
            vendors = vendor_insights(data)
            
            if not vendors:
                messagebox.showinfo("Vendors", "No vendor insights available.")
                return
            
            top = tk.Toplevel(self)
            top.title("🏪 Top Vendors Analysis")
            top.geometry("650x500")
            top.configure(bg=palette["bg_primary"])
            
            # Header
            header = tk.Frame(top, bg=palette["info"], height=80)
            header.pack(fill=tk.X)
            header.pack_propagate(False)
            
            title = tk.Label(header, text="🏪 Vendor Spending Analysis", font=("Segoe UI", 16, "bold"),
                            fg=palette["bg_primary"], bg=palette["info"])
            title.pack(pady=(15, 5))
            
            subtitle = tk.Label(header, text="Track where your money goes and identify spending trends",
                               font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["info"])
            subtitle.pack()
            
            # Content
            content = tk.Frame(top, bg=palette["bg_primary"])
            content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
            
            # List with scrollbar
            list_frame = tk.Frame(content, bg=palette["bg_secondary"])
            list_frame.pack(fill=tk.BOTH, expand=True)
            
            scrollbar = ttk.Scrollbar(list_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            listbox = tk.Listbox(list_frame, font=("Consolas", 9), bg=palette["bg_secondary"],
                                fg=palette["text_primary"], selectbackground=palette["primary"],
                                yscrollcommand=scrollbar.set, relief=tk.FLAT, bd=0)
            listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
            scrollbar.config(command=listbox.yview)
            
            listbox.insert(tk.END, "  Vendor Name                      Recent      Previous    Growth")
            listbox.insert(tk.END, "  " + "─" * 70)
            
            for v in vendors:
                growth = "∞" if v['prev_total'] == 0 else f"{v['growth_pct']:>6.1f}%"
                emoji = "📈" if v.get('growth_pct', 0) > 20 else "📊" if v.get('growth_pct', 0) > 0 else "📉"
                listbox.insert(tk.END, 
                    f"{emoji} {v['description']:30s} ₹{v['recent_total']:>8,.0f}  ₹{v['prev_total']:>8,.0f}  {growth}")
                    
        except Exception as e:
            logging.error(f"Error in show_vendors: {e}")
            messagebox.showerror("Vendors Error", f"Error generating vendor insights: {e}")

    def show_vendor_spikes(self) -> None:
        """Show vendor spike alerts."""
        try:
            data = self._get_data(include_description=True)
            alerts = vendor_spike_alerts(data)
            if not alerts:
                messagebox.showinfo("Vendor Spikes", "No spikes detected.")
                self._set_badge("Risks", "OK", level="ok")
                return
            lines = [f"{a['description']}: growth {a['growth_pct']:.1f}% (₹{a['recent_total']:.0f})" for a in alerts[:10]]
            messagebox.showwarning("Vendor Spikes", "\n".join(lines))
            self._set_badge("Risks", "Needs Attention", level="alert")
        except Exception as e:
            logging.error(f"Error showing vendor spikes: {e}")
            messagebox.showerror("Vendor Spike Error", f"Error detecting vendor spikes: {e}")

    def show_anomalies(self) -> None:
        """Display recent anomalies with rationale."""
        try:
            data = self._get_data()
            anomalies = detect_recent_anomalies(data)
            if not anomalies:
                messagebox.showinfo("Anomalies", "No anomalies detected recently.")
                return
            top = tk.Toplevel(self)
            top.title("Anomalies")
            top.geometry("520x320")
            listbox = tk.Listbox(top, selectmode=tk.MULTIPLE)
            listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
            for a in anomalies[:20]:
                listbox.insert(tk.END, f"{a['date'].date()} {a['category']}: ₹{a['amount']:.0f} ({a['reason']})")

            def mark_selected() -> None:
                sel = listbox.curselection()
                for idx in sel:
                    a = anomalies[idx]
                    mark_anomaly_expected(a["category"], a["date"], a["amount"])
                messagebox.showinfo("Anomalies", "Marked as expected. They will be hidden next time.")
                top.destroy()

            ttk.Button(top, text="Mark Selected as Expected", command=mark_selected).pack(pady=6)
            ttk.Button(top, text="Close", command=top.destroy).pack(pady=2)
            self._set_badge("Risks", "Review", level="warn")
        except Exception as e:
            logging.error(f"Error in show_anomalies: {e}")
            messagebox.showerror("Anomalies Error", f"Error detecting anomalies: {e}")

    def refresh_insights(self) -> None:
        """Batch-run insights and display a compact summary."""
        try:
            data = self._get_data(include_description=True)
            bundle = refresh_insights_bundle(data)
            lines = []
            lines.append(f"Subscriptions: {len(bundle.get('subscriptions', []))}")
            lines.append(f"Vendor spikes: {len(bundle.get('vendor_spikes', []))}")
            lines.append(f"Anomalies: {len(bundle.get('anomalies', []))}")
            lines.append(f"Health scores: {len(bundle.get('health', []))}")
            messagebox.showinfo("Insights", "\n".join(lines))
            if bundle.get('anomalies'):
                self._set_badge("Risks", "Needs Attention", level="alert")
            elif bundle.get('subscriptions'):
                self._set_badge("Risks", "Review", level="warn")
            else:
                self._set_badge("Risks", "OK", level="ok")
            if bundle.get('vendor_spikes'):
                self._set_badge("Vendors & Health", "Spikes", level="warn")
            else:
                self._set_badge("Vendors & Health", "OK", level="ok")
        except Exception as e:
            logging.error(f"Error refreshing insights: {e}")
            messagebox.showerror("Insights Error", f"Error refreshing insights: {e}")

    def show_health_scores(self) -> None:
        """Show category health grades."""
        try:
            data = self._get_data()
            scores = category_health_scores(data)
            if not scores:
                messagebox.showinfo("Health Scores", "No scores available.")
                return
            lines = []
            for s in scores[:10]:
                delta = f", weekly Δ ₹{s['weekly_delta']:.0f}" if s.get('weekly_delta') is not None else ""
                lines.append(f"{s['category']}: {s['grade']} (recent ₹{s['recent']:.0f}, avg ₹{s['avg']:.0f}{delta})")
            messagebox.showinfo("Health Scores", "\n".join(lines))
            self._set_badge("Vendors & Health", "OK", level="ok")
        except Exception as e:
            logging.error(f"Error showing health scores: {e}")
            messagebox.showerror("Health Scores Error", f"Error showing scores: {e}")

    def show_goals_projection(self) -> None:
        """Project month-end balance vs savings goal."""
        try:
            data = self._get_data()
            if data.empty:
                return
            try:
                goal_val = float(self.savings_goal_var.get() or 0)
            except ValueError:
                goal_val = 0
            if goal_val <= 0:
                messagebox.showinfo("Goal", "Enter a monthly savings goal first.")
                return
            proj = goals_projection(data, goal_val)
            if not proj:
                messagebox.showinfo("Goal", "Not enough data to project.")
                return
            msg = (f"Baseline spend: ₹{proj['baseline']:.0f}\n"
                   f"Target spend: ₹{proj['target_spend']:.0f}\n"
                   f"Projected balance (goal): ₹{proj['projected_balance']:.0f}")
            messagebox.showinfo("Goal Projection", msg)
        except Exception as e:
            logging.error(f"Error in goals projection: {e}")
            messagebox.showerror("Goal Error", f"Error projecting goal: {e}")

    def show_what_if(self) -> None:
        """What-If simulator with clear labels and instructions."""
        try:
            palette = self.theme_manager.current_palette
            data = self._get_data()
            if data.empty:
                messagebox.showinfo("What-If", "No expense data available.")
                return
            
            cats = sorted(data["category"].unique()) if "category" in data.columns else []
            if not cats:
                messagebox.showinfo("What-If", "No categories available.")
                return
            
            top = tk.Toplevel(self)
            top.title("🔮 What-If Budget Simulator")
            top.geometry("550x500")
            top.configure(bg=palette["bg_primary"])
            
            # Header
            header = tk.Frame(top, bg=palette["primary"], height=90)
            header.pack(fill=tk.X)
            header.pack_propagate(False)
            
            title = tk.Label(header, text="🔮 What-If Scenario Planner", font=("Segoe UI", 16, "bold"),
                            fg=palette["bg_primary"], bg=palette["primary"])
            title.pack(pady=(15, 5))
            
            subtitle = tk.Label(header, text="Simulate spending cuts or income changes to see their impact",
                               font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["primary"])
            subtitle.pack()
            
            # Content
            content = tk.Frame(top, bg=palette["bg_primary"])
            content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
            
            # Instructions
            inst_card = tk.Frame(content, bg=palette["info"])
            inst_card.pack(fill=tk.X, pady=(0, 16))
            
            inst_text = tk.Label(inst_card, 
                                text="ℹ️ Select a category to reduce spending and see how it affects your budget",
                                font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["info"],
                                anchor=tk.W, padx=12, pady=10)
            inst_text.pack(fill=tk.X)
            
            # Category selection
            cat_card = tk.Frame(content, bg=palette["bg_secondary"])
            cat_card.pack(fill=tk.X, pady=(0, 16))
            
            cat_inner = tk.Frame(cat_card, bg=palette["bg_secondary"])
            cat_inner.pack(fill=tk.X, padx=16, pady=16)
            
            tk.Label(cat_inner, text="📊 Category to Adjust:", font=("Segoe UI", 11, "bold"),
                    fg=palette["text_primary"], bg=palette["bg_secondary"], anchor=tk.W).pack(fill=tk.X, pady=(0, 8))
            
            tk.Label(cat_inner, text="Select which spending category you want to reduce:",
                    font=("Segoe UI", 9), fg=palette["text_secondary"], bg=palette["bg_secondary"],
                    anchor=tk.W).pack(fill=tk.X, pady=(0, 8))
            
            cat_var = tk.StringVar(value=cats[0])
            cat_combo = ttk.Combobox(cat_inner, values=cats, textvariable=cat_var, 
                                     state="readonly", font=("Segoe UI", 10), width=25)
            cat_combo.pack(anchor=tk.W)
            ToolTip(cat_combo, "Choose a category like Food, Transport, Entertainment, etc.")
            
            # Cut percentage
            cut_card = tk.Frame(content, bg=palette["bg_secondary"])
            cut_card.pack(fill=tk.X, pady=(0, 16))
            
            cut_inner = tk.Frame(cut_card, bg=palette["bg_secondary"])
            cut_inner.pack(fill=tk.X, padx=16, pady=16)
            
            tk.Label(cut_inner, text="✂️ Reduction Percentage:", font=("Segoe UI", 11, "bold"),
                    fg=palette["text_primary"], bg=palette["bg_secondary"], anchor=tk.W).pack(fill=tk.X, pady=(0, 8))
            
            tk.Label(cut_inner, text="How much do you want to cut spending in this category?",
                    font=("Segoe UI", 9), fg=palette["text_secondary"], bg=palette["bg_secondary"],
                    anchor=tk.W).pack(fill=tk.X, pady=(0, 8))
            
            cut_scale = tk.Scale(cut_inner, from_=0, to=50, orient=tk.HORIZONTAL, 
                                label="Percentage (%)", font=("Segoe UI", 9),
                                bg=palette["bg_secondary"], fg=palette["text_primary"],
                                highlightthickness=0, troughcolor=palette["bg_primary"])
            cut_scale.set(10)
            cut_scale.pack(fill=tk.X)
            ToolTip(cut_scale, "0% = no change, 50% = cut spending in half")
            
            # Income delta
            inc_card = tk.Frame(content, bg=palette["bg_secondary"])
            inc_card.pack(fill=tk.X, pady=(0, 16))
            
            inc_inner = tk.Frame(inc_card, bg=palette["bg_secondary"])
            inc_inner.pack(fill=tk.X, padx=16, pady=16)
            
            tk.Label(inc_inner, text="💵 Income Change:", font=("Segoe UI", 11, "bold"),
                    fg=palette["text_primary"], bg=palette["bg_secondary"], anchor=tk.W).pack(fill=tk.X, pady=(0, 8))
            
            tk.Label(inc_inner, text="Additional income or reduction (e.g., +5000 for bonus, -3000 for loss):",
                    font=("Segoe UI", 9), fg=palette["text_secondary"], bg=palette["bg_secondary"],
                    anchor=tk.W).pack(fill=tk.X, pady=(0, 8))
            
            inc_scale = tk.Scale(inc_inner, from_=-10000, to=10000, orient=tk.HORIZONTAL, 
                                resolution=500, label="Amount (₹)", font=("Segoe UI", 9),
                                bg=palette["bg_secondary"], fg=palette["text_primary"],
                                highlightthickness=0, troughcolor=palette["bg_primary"])
            inc_scale.set(0)
            inc_scale.pack(fill=tk.X)
            ToolTip(inc_scale, "Positive = extra income, Negative = income loss")
            
            # Results
            result_card = tk.Frame(content, bg=palette["bg_secondary"])
            result_card.pack(fill=tk.X, pady=(0, 16))
            
            result_lbl = tk.Label(result_card, text="", justify=tk.LEFT, font=("Segoe UI", 10),
                                 fg=palette["text_primary"], bg=palette["bg_secondary"])
            result_lbl.pack(padx=16, pady=16)

            def run_sim() -> None:
                adjustments = {cat_var.get(): cut_scale.get() / 100.0}
                result = what_if_projection(data, adjustments, income_delta=float(inc_scale.get()))
                
                if not result:
                    result_lbl.config(text="❌ Could not calculate projection")
                    return
                
                baseline = result['baseline']
                projected = result['projected']
                net_change = result['net']
                
                impact_emoji = "📈" if net_change > 0 else "📉" if net_change < 0 else "➡️"
                
                result_text = (
                    f"📊 Simulation Results:\n\n"
                    f"Current Spending: ₹{baseline:,.0f}\n"
                    f"After Changes: ₹{projected:,.0f}\n\n"
                    f"{impact_emoji} Net Impact: ₹{net_change:+,.0f}\n\n"
                    f"{'✅ You would save ₹' + f'{abs(net_change):,.0f}' if net_change > 0 else '⚠️ You would spend ₹' + f'{abs(net_change):,.0f}' + ' more' if net_change < 0 else '➡️ No change'}"
                )
                result_lbl.config(text=result_text)

            # Simulate button
            btn_outer = tk.Frame(content, bg=palette["bg_primary"])
            btn_outer.pack()
            
            sim_btn = tk.Label(btn_outer, text="🔍 Run Simulation", font=("Segoe UI", 11, "bold"),
                              fg=palette["bg_primary"], bg=palette["primary"], cursor="hand2")
            sim_btn.pack(padx=3, pady=3)
            sim_btn.config(padx=30, pady=12)
            sim_btn.bind("<Button-1>", lambda e: run_sim())
            ToolTip(sim_btn, "Calculate the impact of your changes")
            
        except Exception as e:
            logging.error(f"Error in what-if: {e}")
            messagebox.showerror("What-If Error", f"Error running simulation: {e}")

    def show_cashflow_calendar(self) -> None:
        """Show spike days and subscription hints."""
        try:
            data = self._get_data(include_description=True)
            events = cashflow_calendar(data)
            if not events:
                messagebox.showinfo("Cashflow", "No spike days detected.")
                return
            lines = []
            for ev in events[:10]:
                if ev.get("type") == "spike":
                    lines.append(f"Spike: {ev['date'].date()} ~ ₹{ev['amount']:.0f}")
                elif ev.get("type") == "risky_window":
                    lines.append(f"Risky window ending {ev['date'].date()}: ₹{ev['amount']:.0f} in 3 days")
                else:
                    lines.append(f"Subscription: ~₹{ev.get('amount',0):.0f} ({ev.get('description','')})")
            messagebox.showinfo("Cashflow", "\n".join(lines))
        except Exception as e:
            logging.error(f"Error in cashflow calendar: {e}")
            messagebox.showerror("Cashflow Error", f"Error showing cashflow: {e}")

    def show_budget_planner(self) -> None:
        """Budget Planner with category budgets and alerts."""
        palette = self.theme_manager.current_palette
        
        top = tk.Toplevel(self)
        top.title("💰 Budget Planner")
        top.geometry("800x650")
        top.configure(bg=palette["bg_primary"])
        
        # Header
        header = tk.Frame(top, bg=palette["primary"], height=80)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(header, text="💰 Budget Planner", font=("Segoe UI", 16, "bold"),
                fg=palette["bg_primary"], bg=palette["primary"]).pack(pady=(15, 5))
        
        tk.Label(header, text="Set budgets by category and track your spending with real-time alerts",
                font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["primary"]).pack()
        
        # Main content with scrollbar
        main_frame = tk.Frame(top, bg=palette["bg_primary"])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        
        # Get current expense data
        expenses = pd.DataFrame(self.db.get_expenses(), 
                               columns=["id", "date", "amount", "category", "description"])
        
        # Budget status
        status = self.budget_manager.check_budget_status(expenses)
        
        # Alerts section
        alerts_card = tk.Frame(main_frame, bg=palette["info"], bd=0)
        alerts_card.pack(fill=tk.X, pady=(0, 12))
        
        alerts_label = tk.Label(alerts_card, text="🔔 Budget Alerts", 
                               font=("Segoe UI", 11, "bold"),
                               fg=palette["bg_primary"], bg=palette["info"])
        alerts_label.pack(anchor=tk.W, padx=12, pady=8)
        
        alerts = self.budget_manager.generate_budget_alerts(expenses)
        if alerts:
            for alert in alerts[:5]:  # Show top 5 alerts
                color = {"danger": palette["danger"], "warning": palette["warning"], 
                        "info": palette["info"]}.get(alert["level"], palette["info"])
                alert_frame = tk.Frame(alerts_card, bg=color, bd=0)
                alert_frame.pack(fill=tk.X, padx=12, pady=2)
                tk.Label(alert_frame, text=alert["message"], font=("Segoe UI", 9),
                        fg=palette["bg_primary"], bg=color).pack(anchor=tk.W, padx=8, pady=4)
        else:
            tk.Label(alerts_card, text="✅ All budgets are on track!", 
                    font=("Segoe UI", 9), fg=palette["bg_primary"], 
                    bg=palette["info"]).pack(padx=12, pady=4)
        
        # Budget table with scroll
        table_frame = tk.Frame(main_frame, bg=palette["bg_secondary"], bd=0)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 12))
        
        tk.Label(table_frame, text="📊 Category Budgets", font=("Segoe UI", 11, "bold"),
                fg=palette["primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, padx=12, pady=8)
        
        # Canvas for scrolling
        canvas = tk.Canvas(table_frame, bg=palette["bg_secondary"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=palette["bg_secondary"])
        
        scrollable_frame.bind("<Configure>", 
                             lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Categories
        categories = ["Food", "Transport", "Housing", "Utilities", "Entertainment",
                     "Healthcare", "Education", "Shopping", "Insurance", "Other"]
        
        for i, category in enumerate(categories):
            cat_frame = tk.Frame(scrollable_frame, bg=palette["bg_primary"], bd=0)
            cat_frame.pack(fill=tk.X, padx=8, pady=6)
            
            # Category name
            tk.Label(cat_frame, text=category, font=("Segoe UI", 10, "bold"),
                    bg=palette["bg_primary"]).grid(row=0, column=0, sticky="w", padx=8)
            
            # Budget input
            budget_info = self.budget_manager.get_category_budget(category)
            current_budget = budget_info["amount"] if budget_info else 0
            
            tk.Label(cat_frame, text="Budget:", font=("Segoe UI", 9),
                    bg=palette["bg_primary"]).grid(row=0, column=1, padx=8)
            budget_var = tk.StringVar(value=str(int(current_budget)) if current_budget else "")
            budget_entry = ttk.Entry(cat_frame, textvariable=budget_var, width=10)
            budget_entry.grid(row=0, column=2, padx=4)
            
            # Status
            if category in status:
                info = status[category]
                status_text = f"Spent: ₹{info['spent']:.0f} ({info['percentage']:.0f}%) | Remaining: ₹{info['remaining']:.0f}"
                status_color = {
                    "exceeded": palette["danger"],
                    "critical": palette["warning"],
                    "warning": palette["info"],
                    "ok": palette["success"]
                }.get(info["status"], palette["text_secondary"])
                tk.Label(cat_frame, text=status_text, font=("Segoe UI", 9),
                        fg=status_color, bg=palette["bg_primary"]).grid(row=0, column=3, padx=12)
            
            # Save button
            def make_save_handler(cat=category, var=budget_var):
                def handler():
                    try:
                        amount = float(var.get())
                        if amount > 0:
                            self.budget_manager.set_category_budget(cat, amount)
                            messagebox.showinfo("Success", f"Budget set for {cat}: ₹{amount:.0f}")
                            self.show_budget_planner()  # Refresh
                            top.destroy()
                    except ValueError:
                        messagebox.showerror("Invalid", "Please enter a valid number")
                return handler
            
            tk.Button(cat_frame, text="Set", command=make_save_handler(),
                     bg=palette["primary"], fg="white", font=("Segoe UI", 9),
                     padx=10, pady=4, relief="flat", cursor="hand2").grid(row=0, column=4, padx=4)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Suggestions section
        suggestions = self.budget_manager.suggest_budget_adjustments(expenses)
        if suggestions:
            suggest_card = tk.Frame(main_frame, bg=palette["warning"], bd=0)
            suggest_card.pack(fill=tk.X, pady=(0, 8))
            
            tk.Label(suggest_card, text="💡 Suggested Adjustments", 
                    font=("Segoe UI", 10, "bold"),
                    fg=palette["bg_primary"], bg=palette["warning"]).pack(anchor=tk.W, padx=12, pady=6)
            
            for cat, sug in list(suggestions.items())[:3]:  # Top 3 suggestions
                sug_text = f"{cat}: {sug['reason']}"
                tk.Label(suggest_card, text=f"• {sug_text}", font=("Segoe UI", 9),
                        fg=palette["bg_primary"], bg=palette["warning"], 
                        wraplength=700).pack(anchor=tk.W, padx=20, pady=2)
        
        # Close button
        tk.Button(main_frame, text="Close", command=top.destroy,
                 bg=palette["bg_secondary"], fg=palette["text_primary"],
                 font=("Segoe UI", 10), padx=20, pady=8, relief="flat", 
                 cursor="hand2").pack(pady=8)

    def show_savings_goals(self) -> None:
        """Savings Goals Tracker with progress monitoring."""
        palette = self.theme_manager.current_palette
        
        top = tk.Toplevel(self)
        top.title("🎯 Savings Goals")
        top.geometry("750x600")
        top.configure(bg=palette["bg_primary"])
        
        # Header
        header = tk.Frame(top, bg=palette["success"], height=80)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(header, text="🎯 Savings Goals Tracker", font=("Segoe UI", 16, "bold"),
                fg=palette["bg_primary"], bg=palette["success"]).pack(pady=(15, 5))
        
        tk.Label(header, text="Set and track your savings goals with progress monitoring",
                font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["success"]).pack()
        
        # Main content
        main_frame = tk.Frame(top, bg=palette["bg_primary"])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        
        # Get all goals
        goals = self.budget_manager.get_all_goals()
        
        # Goals list
        if goals:
            for goal_id, progress in goals.items():
                if progress is None:
                    continue
                    
                goal_card = tk.Frame(main_frame, bg=palette["bg_secondary"], bd=0)
                goal_card.pack(fill=tk.X, pady=8)
                
                # Goal name and target
                tk.Label(goal_card, text=progress["name"], font=("Segoe UI", 12, "bold"),
                        fg=palette["primary"], bg=palette["bg_secondary"]).pack(anchor=tk.W, padx=12, pady=(8, 4))
                
                tk.Label(goal_card, text=f"Target: ₹{progress['target']:.0f} by {progress.get('days_remaining', 0)} days",
                        font=("Segoe UI", 9), fg=palette["text_secondary"], 
                        bg=palette["bg_secondary"]).pack(anchor=tk.W, padx=12)
                
                # Progress bar
                progress_frame = tk.Frame(goal_card, bg=palette["bg_primary"], height=30)
                progress_frame.pack(fill=tk.X, padx=12, pady=8)
                progress_frame.pack_propagate(False)
                
                percentage = min(100, progress["percentage"])
                filled_width = int(percentage * 6)  # Scale for visual
                
                tk.Frame(progress_frame, bg=palette["success"], 
                        width=filled_width).pack(side="left", fill="y")
                tk.Frame(progress_frame, bg=palette["bg_secondary"], 
                        width=600-filled_width).pack(side="left", fill="y", expand=True)
                
                # Progress text
                progress_text = f"₹{progress['current']:.0f} / ₹{progress['target']:.0f} ({percentage:.0f}%)"
                status_icon = "✅" if progress["on_track"] else "⚠️"
                tk.Label(goal_card, text=f"{status_icon} {progress_text}", 
                        font=("Segoe UI", 9, "bold"),
                        fg=palette["success"] if progress["on_track"] else palette["warning"],
                        bg=palette["bg_secondary"]).pack(anchor=tk.W, padx=12, pady=(0, 4))
                
                # Required monthly
                tk.Label(goal_card, text=f"Required: ₹{progress['required_monthly']:.0f}/month",
                        font=("Segoe UI", 9), fg=palette["text_secondary"],
                        bg=palette["bg_secondary"]).pack(anchor=tk.W, padx=12, pady=(0, 8))
                
                # Add contribution button
                btn_frame = tk.Frame(goal_card, bg=palette["bg_secondary"])
                btn_frame.pack(anchor=tk.W, padx=12, pady=(0, 8))
                
                def make_contribute_handler(gid=goal_id):
                    def handler():
                        amount_str = simpledialog.askstring("Contribution", 
                                                           f"Enter contribution amount for {progress['name']}:")
                        if amount_str:
                            try:
                                amount = float(amount_str)
                                if amount > 0:
                                    self.budget_manager.add_contribution(gid, amount)
                                    messagebox.showinfo("Success", f"Added ₹{amount:.0f} to goal!")
                                    self.show_savings_goals()  # Refresh
                                    top.destroy()
                            except ValueError:
                                messagebox.showerror("Invalid", "Please enter a valid number")
                    return handler
                
                tk.Button(btn_frame, text="+ Add Contribution", 
                         command=make_contribute_handler(),
                         bg=palette["success"], fg="white", font=("Segoe UI", 9),
                         padx=12, pady=6, relief="flat", cursor="hand2").pack(side="left", padx=(0, 8))
                
                def make_delete_handler(gid=goal_id):
                    def handler():
                        if messagebox.askyesno("Delete", "Delete this goal?"):
                            self.budget_manager.delete_goal(gid)
                            self.show_savings_goals()  # Refresh
                            top.destroy()
                    return handler
                
                tk.Button(btn_frame, text="Delete", command=make_delete_handler(),
                         bg=palette["danger"], fg="white", font=("Segoe UI", 9),
                         padx=12, pady=6, relief="flat", cursor="hand2").pack(side="left")
        else:
            tk.Label(main_frame, text="No savings goals yet. Add your first goal below!",
                    font=("Segoe UI", 11), fg=palette["text_secondary"],
                    bg=palette["bg_primary"]).pack(pady=40)
        
        # Add new goal section
        new_goal_card = tk.Frame(main_frame, bg=palette["info"], bd=0)
        new_goal_card.pack(fill=tk.X, pady=(16, 0))
        
        tk.Label(new_goal_card, text="➕ Add New Goal", font=("Segoe UI", 11, "bold"),
                fg=palette["bg_primary"], bg=palette["info"]).pack(anchor=tk.W, padx=12, pady=8)
        
        form_frame = tk.Frame(new_goal_card, bg=palette["info"])
        form_frame.pack(fill=tk.X, padx=12, pady=(0, 12))
        
        # Goal name
        tk.Label(form_frame, text="Goal Name:", font=("Segoe UI", 9),
                fg=palette["bg_primary"], bg=palette["info"]).grid(row=0, column=0, sticky="w", pady=4)
        name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=name_var, width=25).grid(row=0, column=1, padx=8, pady=4)
        
        # Target amount
        tk.Label(form_frame, text="Target Amount:", font=("Segoe UI", 9),
                fg=palette["bg_primary"], bg=palette["info"]).grid(row=1, column=0, sticky="w", pady=4)
        amount_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=amount_var, width=25).grid(row=1, column=1, padx=8, pady=4)
        
        # Target date
        tk.Label(form_frame, text="Target Date:", font=("Segoe UI", 9),
                fg=palette["bg_primary"], bg=palette["info"]).grid(row=2, column=0, sticky="w", pady=4)
        from datetime import datetime, timedelta
        date_var = tk.StringVar(value=(datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d"))
        ttk.Entry(form_frame, textvariable=date_var, width=25).grid(row=2, column=1, padx=8, pady=4)
        
        def add_goal():
            name = name_var.get().strip()
            amount_str = amount_var.get().strip()
            date_str = date_var.get().strip()
            
            if not name or not amount_str or not date_str:
                messagebox.showwarning("Validation", "All fields are required!")
                return
            
            try:
                amount = float(amount_str)
                if amount <= 0:
                    raise ValueError("Amount must be positive")
                
                # Validate date format
                datetime.strptime(date_str, "%Y-%m-%d")
                
                self.budget_manager.add_savings_goal(name, amount, date_str)
                messagebox.showinfo("Success", f"Goal '{name}' created!")
                self.show_savings_goals()  # Refresh
                top.destroy()
            except ValueError as e:
                messagebox.showerror("Invalid", f"Please check your inputs: {e}")
        
        tk.Button(form_frame, text="Create Goal", command=add_goal,
                 bg=palette["success"], fg="white", font=("Segoe UI", 9, "bold"),
                 padx=15, pady=6, relief="flat", cursor="hand2").grid(row=3, column=0, columnspan=2, pady=12)
        
        # Close button
        tk.Button(main_frame, text="Close", command=top.destroy,
                 bg=palette["bg_secondary"], fg=palette["text_primary"],
                 font=("Segoe UI", 10), padx=20, pady=8, relief="flat", 
                 cursor="hand2").pack(pady=8)

    def show_debt_helper(self) -> None:
        """Debt payoff helper with clear labels and instructions."""
        palette = self.theme_manager.current_palette
        debts = load_debts()
        
        top = tk.Toplevel(self)
        top.title("💳 Debt Payoff Calculator")
        top.geometry("650x550")
        top.configure(bg=palette["bg_primary"])
        
        # Header with instructions
        header = tk.Frame(top, bg=palette["primary"], height=80)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        title = tk.Label(header, text="💳 Debt Payoff Strategy", font=("Segoe UI", 16, "bold"),
                        fg=palette["bg_primary"], bg=palette["primary"])
        title.pack(pady=(15, 5))
        
        subtitle = tk.Label(header, text="Compare Avalanche vs Snowball methods to pay off your debts faster",
                           font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["primary"])
        subtitle.pack()
        
        # Main content
        content = tk.Frame(top, bg=palette["bg_primary"])
        content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        
        # Instruction card
        inst_card = tk.Frame(content, bg=palette["info"], bd=0)
        inst_card.pack(fill=tk.X, pady=(0, 12))
        
        inst_text = tk.Label(inst_card, text="ℹ️ Add your debts below with balance, interest rate, and minimum payment",
                            font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["info"], 
                            anchor=tk.W, padx=12, pady=8)
        inst_text.pack(fill=tk.X)
        
        # Debt list with header
        list_label = tk.Label(content, text="📋 Your Debts:", font=("Segoe UI", 11, "bold"),
                             fg=palette["text_primary"], bg=palette["bg_primary"], anchor=tk.W)
        list_label.pack(fill=tk.X, pady=(0, 6))
        
        list_frame = tk.Frame(content, bg=palette["bg_secondary"])
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 12))
        
        listbox = tk.Listbox(list_frame, font=("Consolas", 9), bg=palette["bg_secondary"],
                            fg=palette["text_primary"], selectbackground=palette["primary"],
                            relief=tk.FLAT, bd=0)
        listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        def refresh_list() -> None:
            listbox.delete(0, tk.END)
            if not debts:
                listbox.insert(tk.END, "  No debts added yet. Add one below!")
            for d in debts:
                listbox.insert(tk.END, 
                    f"  {d.get('name','Debt'):15s} | Bal: ₹{d.get('balance',0):>8,.0f} | "
                    f"APR: {d.get('apr',0):>5.1f}% | Min: ₹{d.get('min_payment',0):>6,.0f}")

        # Add debt form with clear labels
        form_label = tk.Label(content, text="➕ Add New Debt:", font=("Segoe UI", 11, "bold"),
                             fg=palette["text_primary"], bg=palette["bg_primary"], anchor=tk.W)
        form_label.pack(fill=tk.X, pady=(0, 6))
        
        form_card = tk.Frame(content, bg=palette["bg_secondary"], bd=0)
        form_card.pack(fill=tk.X, pady=(0, 12))
        
        form_inner = tk.Frame(form_card, bg=palette["bg_secondary"])
        form_inner.pack(fill=tk.X, padx=12, pady=12)
        
        # Form fields with labels and placeholders
        name_var = tk.StringVar()
        bal_var = tk.StringVar()
        apr_var = tk.StringVar()
        min_var = tk.StringVar()
        
        # Row 1: Name and Balance
        row1 = tk.Frame(form_inner, bg=palette["bg_secondary"])
        row1.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(row1, text="Debt Name:", font=("Segoe UI", 9, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(side=tk.LEFT, padx=(0, 6))
        name_entry = ttk.Entry(row1, textvariable=name_var, width=15, font=("Segoe UI", 9))
        name_entry.pack(side=tk.LEFT, padx=(0, 20))
        ToolTip(name_entry, "e.g., Credit Card, Car Loan, Personal Loan")
        
        tk.Label(row1, text="Balance (₹):", font=("Segoe UI", 9, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(side=tk.LEFT, padx=(0, 6))
        bal_entry = ttk.Entry(row1, textvariable=bal_var, width=12, font=("Segoe UI", 9))
        bal_entry.pack(side=tk.LEFT)
        ToolTip(bal_entry, "Total amount you owe (e.g., 50000)")
        
        # Row 2: APR and Min Payment
        row2 = tk.Frame(form_inner, bg=palette["bg_secondary"])
        row2.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(row2, text="Interest Rate (%):", font=("Segoe UI", 9, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(side=tk.LEFT, padx=(0, 6))
        apr_entry = ttk.Entry(row2, textvariable=apr_var, width=8, font=("Segoe UI", 9))
        apr_entry.pack(side=tk.LEFT, padx=(0, 20))
        ToolTip(apr_entry, "Annual percentage rate (e.g., 18.5)")
        
        tk.Label(row2, text="Min Payment (₹):", font=("Segoe UI", 9, "bold"),
                fg=palette["text_primary"], bg=palette["bg_secondary"]).pack(side=tk.LEFT, padx=(0, 6))
        min_entry = ttk.Entry(row2, textvariable=min_var, width=10, font=("Segoe UI", 9))
        min_entry.pack(side=tk.LEFT)
        ToolTip(min_entry, "Minimum monthly payment required (e.g., 2500)")

        def add_debt() -> None:
            try:
                name = name_var.get().strip()
                if not name:
                    messagebox.showwarning("Missing Field", "Please enter a debt name.")
                    return
                
                balance = float(bal_var.get() or 0)
                apr = float(apr_var.get() or 0)
                min_pay = float(min_var.get() or 0)
                
                if balance <= 0:
                    messagebox.showwarning("Invalid Balance", "Balance must be greater than 0.")
                    return
                
                debts.append({
                    "name": name,
                    "balance": balance,
                    "apr": apr,
                    "min_payment": min_pay,
                })
                refresh_list()
                save_debts(debts)
                
                # Clear fields
                name_var.set("")
                bal_var.set("")
                apr_var.set("")
                min_var.set("")
                messagebox.showinfo("Success", f"Added debt: {name}")
            except ValueError:
                messagebox.showerror("Invalid Input", "Please enter valid numbers for balance, interest rate, and minimum payment.")

        # Add button
        btn_frame = tk.Frame(form_inner, bg=palette["bg_secondary"])
        btn_frame.pack(fill=tk.X, pady=(0, 0))
        
        add_btn_outer = tk.Frame(btn_frame, bg=palette["bg_secondary"])
        add_btn_outer.pack(side=tk.LEFT)
        
        add_btn = tk.Label(add_btn_outer, text="➕ Add Debt", font=("Segoe UI", 10, "bold"),
                          fg=palette["bg_primary"], bg=palette["success"], cursor="hand2")
        add_btn.pack(padx=3, pady=3)
        add_btn.config(padx=20, pady=8)
        add_btn.bind("<Button-1>", lambda e: add_debt())
        ToolTip(add_btn, "Click to add this debt to the list")
        
        # Extra payment slider with label
        extra_label = tk.Label(content, text="💰 Extra Monthly Payment:", font=("Segoe UI", 11, "bold"),
                              fg=palette["text_primary"], bg=palette["bg_primary"], anchor=tk.W)
        extra_label.pack(fill=tk.X, pady=(0, 6))
        
        extra_card = tk.Frame(content, bg=palette["bg_secondary"])
        extra_card.pack(fill=tk.X, pady=(0, 12))
        
        extra_inner = tk.Frame(extra_card, bg=palette["bg_secondary"])
        extra_inner.pack(fill=tk.X, padx=12, pady=12)
        
        extra_info = tk.Label(extra_inner, text="ℹ️ Additional amount you can pay beyond minimums each month",
                             font=("Segoe UI", 8), fg=palette["text_secondary"], bg=palette["bg_secondary"], anchor=tk.W)
        extra_info.pack(fill=tk.X, pady=(0, 6))
        
        extra_scale = tk.Scale(extra_inner, from_=0, to=20000, orient=tk.HORIZONTAL, 
                              resolution=500, label="Amount (₹)", font=("Segoe UI", 9),
                              bg=palette["bg_secondary"], fg=palette["text_primary"],
                              highlightthickness=0, troughcolor=palette["bg_primary"])
        extra_scale.pack(fill=tk.X)
        
        # Results
        result_frame = tk.Frame(content, bg=palette["bg_secondary"])
        result_frame.pack(fill=tk.X, pady=(0, 8))
        
        result_lbl = tk.Label(result_frame, text="", justify=tk.LEFT, font=("Segoe UI", 10),
                             fg=palette["text_primary"], bg=palette["bg_secondary"])
        result_lbl.pack(padx=12, pady=12)

        def compute() -> None:
            if not debts:
                messagebox.showwarning("No Debts", "Please add at least one debt first.")
                return
            
            summary = debt_helper_summary(debts, extra_payment=float(extra_scale.get()))
            aval = summary.get("avalanche", {})
            snow = summary.get("snowball", {})
            
            result_text = (
                f"📊 Comparison Results:\n\n"
                f"🔴 Avalanche (Highest Interest First):\n"
                f"   • Time: {aval.get('months','?')} months ({aval.get('months',0)//12} years {aval.get('months',0)%12} months)\n"
                f"   • Total Interest: ₹{aval.get('total_interest',0):,.0f}\n\n"
                f"🔵 Snowball (Smallest Balance First):\n"
                f"   • Time: {snow.get('months','?')} months ({snow.get('months',0)//12} years {snow.get('months',0)%12} months)\n"
                f"   • Total Interest: ₹{snow.get('total_interest',0):,.0f}\n\n"
                f"💡 Recommendation: {'Avalanche saves more on interest!' if aval.get('total_interest',999999) < snow.get('total_interest',0) else 'Choose based on your preference'}"
            )
            result_lbl.config(text=result_text)

        # Compute button
        btn_outer = tk.Frame(content, bg=palette["bg_primary"])
        btn_outer.pack(pady=(0, 8))
        
        compute_btn = tk.Label(btn_outer, text="🔍 Calculate Payoff Strategy", font=("Segoe UI", 11, "bold"),
                              fg=palette["bg_primary"], bg=palette["primary"], cursor="hand2")
        compute_btn.pack(padx=3, pady=3)
        compute_btn.config(padx=30, pady=12)
        compute_btn.bind("<Button-1>", lambda e: compute())
        ToolTip(compute_btn, "Compare Avalanche vs Snowball payoff methods")
        
        refresh_list()

    def show_receipt_audit(self) -> None:
        """Audit receipt OCR with clear field labels and guidance."""
        palette = self.theme_manager.current_palette
        
        path = filedialog.askopenfilename(
            title="Select Receipt Image", 
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.bmp")]
        )
        if not path:
            return
        
        extracted = process_receipt(path)
        issues = audit_receipt_fields(extracted)
        
        top = tk.Toplevel(self)
        top.title("🧾 Receipt Audit & Verification")
        top.geometry("600x550")
        top.configure(bg=palette["bg_primary"])
        
        # Header
        header = tk.Frame(top, bg=palette["primary"], height=80)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        title = tk.Label(header, text="🧾 Receipt OCR Audit", font=("Segoe UI", 16, "bold"),
                        fg=palette["bg_primary"], bg=palette["primary"])
        title.pack(pady=(15, 5))
        
        subtitle = tk.Label(header, text="Review and correct the extracted receipt information",
                           font=("Segoe UI", 9), fg=palette["bg_primary"], bg=palette["primary"])
        subtitle.pack()
        
        # Content
        content = tk.Frame(top, bg=palette["bg_primary"])
        content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        
        # Suggestion card
        suggestion = suggest_category_with_uncertainty(extracted.get("description", "")) if extracted else {
            "category": "Other", "confidence": 0, "uncertain": True
        }
        
        sugg_card = tk.Frame(content, bg=palette["info"] if not suggestion.get('uncertain') else palette["warning"])
        sugg_card.pack(fill=tk.X, pady=(0, 16))
        
        confidence_text = f"{suggestion['confidence']*100:.0f}%"
        uncertain_text = " - not sure" if suggestion.get('uncertain') else " - High confidence"
        
        sugg_label = tk.Label(sugg_card, 
                             text=f"Suggestion: {suggestion['category']} ({confidence_text}){uncertain_text}",
                             font=("Segoe UI", 10, "bold"), 
                             fg=palette["bg_primary"], 
                             bg=palette["info"] if not suggestion.get('uncertain') else palette["warning"],
                             anchor=tk.W, padx=12, pady=10)
        sugg_label.pack(fill=tk.X)
        
        # Extracted fields with clear labels
        fields_label = tk.Label(content, text="📝 Extracted Information:", font=("Segoe UI", 11, "bold"),
                               fg=palette["text_primary"], bg=palette["bg_primary"], anchor=tk.W)
        fields_label.pack(fill=tk.X, pady=(0, 8))
        
        inst_label = tk.Label(content, 
                             text="Review and correct the fields below. Empty fields mean OCR couldn't detect them.",
                             font=("Segoe UI", 9), fg=palette["text_secondary"], bg=palette["bg_primary"],
                             anchor=tk.W, wraplength=550)
        inst_label.pack(fill=tk.X, pady=(0, 12))
        
        fields_card = tk.Frame(content, bg=palette["bg_secondary"])
        fields_card.pack(fill=tk.X, pady=(0, 16))
        
        fields_inner = tk.Frame(fields_card, bg=palette["bg_secondary"])
        fields_inner.pack(fill=tk.X, padx=16, pady=16)
        
        entries = {}
        field_info = {
            "amount": ("💵 Amount (₹)", "Total amount from receipt (e.g., 250.50)"),
            "date": ("📅 Date", "Transaction date in YYYY-MM-DD format (e.g., 2026-01-26)"),
            "description": ("📝 Description", "Merchant name or item description"),
            "category": ("📊 Category", "Expense category (Food, Transport, Shopping, etc.)")
        }
        
        for field, (label_text, tooltip_text) in field_info.items():
            field_frame = tk.Frame(fields_inner, bg=palette["bg_secondary"])
            field_frame.pack(fill=tk.X, pady=8)
            
            label = tk.Label(field_frame, text=label_text, font=("Segoe UI", 10, "bold"),
                           fg=palette["text_primary"], bg=palette["bg_secondary"], width=18, anchor=tk.W)
            label.pack(side=tk.LEFT, padx=(0, 12))
            ToolTip(label, tooltip_text)
            
            var = tk.StringVar(value=extracted.get(field, ""))
            entry = ttk.Entry(field_frame, textvariable=var, font=("Segoe UI", 10))
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
            ToolTip(entry, tooltip_text)
            entries[field] = var
        
        # Issues section
        if issues:
            issues_label = tk.Label(content, text="⚠️ Detected Issues:", font=("Segoe UI", 11, "bold"),
                                   fg=palette["danger"], bg=palette["bg_primary"], anchor=tk.W)
            issues_label.pack(fill=tk.X, pady=(0, 8))
            
            issues_card = tk.Frame(content, bg=palette["bg_secondary"])
            issues_card.pack(fill=tk.BOTH, expand=True, pady=(0, 16))
            
            issue_box = tk.Listbox(issues_card, font=("Segoe UI", 9),
                                  bg=palette["bg_secondary"], fg=palette["text_primary"],
                                  selectbackground=palette["primary"], relief=tk.FLAT, bd=0)
            issue_box.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
            
            for i in issues:
                confidence_pct = int(i['confidence']*100)
                emoji = "🔴" if confidence_pct > 70 else "🟡"
                issue_box.insert(tk.END, f"{emoji} {i['field'].upper()}: {i['message']} (Confidence: {confidence_pct}%)")
        
        # Save button
        btn_outer = tk.Frame(content, bg=palette["bg_primary"])
        btn_outer.pack()
        
        save_btn = tk.Label(btn_outer, text="💾 Save correction", font=("Segoe UI", 11, "bold"),
                           fg=palette["bg_primary"], bg=palette["success"], cursor="hand2")
        save_btn.pack(padx=3, pady=3)
        save_btn.config(padx=30, pady=12)

        def save_feedback() -> None:
            desc = entries["description"].get()
            cat_suggestion = suggest_category_with_uncertainty(desc)
            chosen_cat = entries["category"].get() or cat_suggestion.get("category")
            
            if desc and chosen_cat:
                update_category_feedback(desc, chosen_cat)
                messagebox.showinfo("Success", 
                    "✅ Saved. Later suggestions for the same words will use your correction.")
            else:
                messagebox.showwarning("Missing Data", 
                    "Please provide at least a description and category to save feedback.")
            top.destroy()

        save_btn.bind("<Button-1>", lambda e: save_feedback())
        ToolTip(save_btn, "Your corrections help train the AI for better future predictions")

    def show_interactive_chart(self) -> None:
        """Open an interactive expense trend chart in the web browser."""
        try:
            data = self._get_data()
            if data.empty:
                return
            import plotly.express as px  # only needed for this chart
            from plotly.offline import plot

            from .paths import data_dir

            fig = px.line(
                data, x="date", y="amount", color="category",
                title="Expense Trend (Interactive)",
                labels={"amount": "Amount (₹)", "date": "Date"}
            )
            fig.update_layout(template="plotly_dark", xaxis_title="Date", yaxis_title="Expense (₹)")
            # Written to the app's data folder, not wherever the app was started from
            plot(fig, filename=str(data_dir() / "interactive_chart.html"), auto_open=True)
        except Exception as e:
            logging.error(f"Error in show_interactive_chart: {e}")
            messagebox.showerror("Chart Error", f"Error generating interactive chart: {e}")

    def _get_data(self, include_description: bool = False) -> pd.DataFrame:
        """Retrieve and parse expense data from the database."""
        try:
            cols = ["id", "date", "amount", "category", "description"]
            data = pd.DataFrame(
                self.db.get_expenses(),
                columns=cols
            )
            if not include_description:
                # keep description but it's fine to return all columns
                pass
            if data.empty:
                messagebox.showinfo("No Data", "No expense data available.")
                return pd.DataFrame()
            return parse_dates(data, "date")
        except Exception as e:
            logging.error(f"Error retrieving data: {e}")
            messagebox.showerror("Data Error", f"Error retrieving expense data: {e}")
            return pd.DataFrame()

    def _clear_charts(self) -> None:
        """Clear any existing charts from the canvas frame and cleanup resources."""
        try:
            for widget in self.canvas_frame.winfo_children():
                widget.destroy()
            
            # Cleanup previous figure if exists
            if self.current_figure is not None:
                plt.close(self.current_figure)
                self.current_figure = None
            
            self.current_canvas = None
        except Exception as e:
            logging.error(f"Error clearing charts: {e}")

    def plot_canvas(self, figure: plt.Figure) -> None:
        """Embed a matplotlib figure in the Tkinter canvas with proper resource management."""
        try:
            # Close previous figure to prevent memory leak
            if self.current_figure is not None:
                plt.close(self.current_figure)
            
            self.current_figure = figure
            width = self.canvas_frame.winfo_width()
            if width > 100:  # 1 before the window is shown
                figure.set_size_inches(width / figure.dpi, figure.get_figheight())
                figure.tight_layout(pad=1.5)
            # Without a fixed height the empty frame shrinks the chart to one pixel.
            self.canvas_frame.pack_propagate(False)
            self.canvas_frame.configure(height=int(figure.get_figheight() * figure.dpi))
            self.current_canvas = FigureCanvasTkAgg(figure, master=self.canvas_frame)
            self.current_canvas.draw()
            self.current_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            # The charts are below the buttons, so scroll down to them.
            self.update_idletasks()
            self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))
            self.scroll_canvas.yview_moveto(self.canvas_frame.winfo_y() / self.scrollable_frame.winfo_reqheight())
        except Exception as e:
            logging.error(f"Error plotting canvas: {e}")
            plt.close(figure)

    def show_comparative_analytics(self) -> None:
        """Show month-over-month comparison with trends and insights."""
        palette = self.theme_manager.current_palette
        
        try:
            data = self._get_data()
            if data.empty:
                return
            
            # Create dialog
            top = tk.Toplevel(self)
            top.title("📉 Comparative Analytics")
            top.geometry("700x600")
            top.configure(bg=palette["bg_primary"])
            
            # Header
            header = tk.Frame(top, bg=palette["warning"], height=80)
            header.pack(fill=tk.X)
            header.pack_propagate(False)
            
            tk.Label(header, text="📉 Month-over-Month Comparison", 
                    font=("Segoe UI", 16, "bold"),
                    fg=palette["bg_primary"], bg=palette["warning"]).pack(pady=(15, 5))
            
            tk.Label(header, text="Track spending trends and identify patterns across months",
                    font=("Segoe UI", 9), fg=palette["bg_primary"], 
                    bg=palette["warning"]).pack()
            
            # Content
            content = tk.Frame(top, bg=palette["bg_primary"])
            content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
            
            # Calculate month-over-month comparison
            data['month'] = pd.to_datetime(data['date']).dt.to_period('M')
            monthly = data.groupby('month').agg({
                'amount': ['sum', 'count', 'mean']
            }).reset_index()
            
            monthly.columns = ['month', 'total', 'count', 'avg']
            monthly = monthly.sort_values('month')
            
            if len(monthly) < 2:
                tk.Label(content, text="Need at least 2 months of data for comparison",
                        font=("Segoe UI", 11), fg=palette["text_secondary"],
                        bg=palette["bg_primary"]).pack(pady=40)
                return
            
            # Get last 2 months
            last_month = monthly.iloc[-1]
            prev_month = monthly.iloc[-2]
            
            # Calculate changes
            total_change = last_month['total'] - prev_month['total']
            total_change_pct = (total_change / prev_month['total'] * 100) if prev_month['total'] > 0 else 0
            count_change = last_month['count'] - prev_month['count']
            avg_change = last_month['avg'] - prev_month['avg']
            avg_change_pct = (avg_change / prev_month['avg'] * 100) if prev_month['avg'] > 0 else 0
            
            # Summary cards
            summary_frame = tk.Frame(content, bg=palette["bg_primary"])
            summary_frame.pack(fill=tk.X, pady=(0, 16))
            
            # Total spending card
            total_card = tk.Frame(summary_frame, bg=palette["info"], bd=0)
            total_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            
            tk.Label(total_card, text="Total Spending", font=("Segoe UI", 9),
                    fg=palette["bg_primary"], bg=palette["info"]).pack(pady=(8, 4))
            tk.Label(total_card, text=f"₹{last_month['total']:.0f}", 
                    font=("Segoe UI", 16, "bold"),
                    fg=palette["bg_primary"], bg=palette["info"]).pack(pady=4)
            
            change_color = palette["danger"] if total_change > 0 else palette["success"]
            change_icon = "↑" if total_change > 0 else "↓"
            tk.Label(total_card, text=f"{change_icon} ₹{abs(total_change):.0f} ({abs(total_change_pct):.1f}%)",
                    font=("Segoe UI", 9), fg=change_color, bg=palette["info"]).pack(pady=(0, 8))
            
            # Transaction count card
            count_card = tk.Frame(summary_frame, bg=palette["primary"], bd=0)
            count_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            
            tk.Label(count_card, text="Transactions", font=("Segoe UI", 9),
                    fg=palette["bg_primary"], bg=palette["primary"]).pack(pady=(8, 4))
            tk.Label(count_card, text=f"{int(last_month['count'])}", 
                    font=("Segoe UI", 16, "bold"),
                    fg=palette["bg_primary"], bg=palette["primary"]).pack(pady=4)
            tk.Label(count_card, text=f"{'+' if count_change > 0 else ''}{int(count_change)} from last month",
                    font=("Segoe UI", 9), fg=palette["bg_primary"], 
                    bg=palette["primary"]).pack(pady=(0, 8))
            
            # Average spending card
            avg_card = tk.Frame(summary_frame, bg=palette["success"], bd=0)
            avg_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            
            tk.Label(avg_card, text="Avg per Transaction", font=("Segoe UI", 9),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=(8, 4))
            tk.Label(avg_card, text=f"₹{last_month['avg']:.0f}", 
                    font=("Segoe UI", 16, "bold"),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=4)
            
            avg_icon = "↑" if avg_change > 0 else "↓"
            tk.Label(avg_card, text=f"{avg_icon} {abs(avg_change_pct):.1f}%",
                    font=("Segoe UI", 9), fg=palette["bg_primary"], 
                    bg=palette["success"]).pack(pady=(0, 8))
            
            # Close button
            tk.Button(content, text="Close", command=top.destroy,
                     bg=palette["bg_secondary"], fg=palette["text_primary"],
                     font=("Segoe UI", 10), padx=20, pady=8, relief="flat", 
                     cursor="hand2").pack(pady=16)
            
        except Exception as e:
            logging.error(f"Error in comparative analytics: {e}")
            messagebox.showerror("Analytics Error", f"Error: {e}")

    def show_financial_health_card(self) -> None:
        """Display comprehensive financial health score with metrics."""
        palette = self.theme_manager.current_palette
        
        try:
            data = self._get_data()
            if data.empty:
                return
            
            # Create dialog
            top = tk.Toplevel(self)
            top.title("💚 Financial Health Score")
            top.geometry("650x500")
            top.configure(bg=palette["bg_primary"])
            
            # Header
            header = tk.Frame(top, bg=palette["success"], height=80)
            header.pack(fill=tk.X)
            header.pack_propagate(False)
            
            tk.Label(header, text="💚 Financial Health Report", 
                    font=("Segoe UI", 16, "bold"),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=(15, 5))
            
            tk.Label(header, text="Comprehensive analysis of your spending patterns",
                    font=("Segoe UI", 9), fg=palette["bg_primary"], 
                    bg=palette["success"]).pack()
            
            # Content
            content = tk.Frame(top, bg=palette["bg_primary"])
            content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
            
            # Calculate health metrics
            total_expenses = data['amount'].sum()
            avg_daily = data.groupby('date')['amount'].sum().mean()
            transaction_count = len(data)
            
            # Calculate overall score (0-100)
            consistency_score = min(100, 100 - (data.groupby('date')['amount'].sum().std() / avg_daily * 10))
            category_count = data['category'].nunique()
            diversity_score = min(100, category_count * 12.5)
            
            try:
                anomalies = detect_recent_anomalies(data)
                anomaly_rate = len(anomalies) / transaction_count if transaction_count > 0 else 0
                anomaly_score = max(0, 100 - (anomaly_rate * 500))
            except:
                anomaly_score = 80
            
            overall_score = (consistency_score + diversity_score + anomaly_score) / 3
            
            # Score card
            score_card = tk.Frame(content, bg=palette["success"], bd=0)
            score_card.pack(fill=tk.X, pady=(0, 16))
            
            tk.Label(score_card, text="Overall Health Score", font=("Segoe UI", 11, "bold"),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=(12, 8))
            
            tk.Label(score_card, text=f"{overall_score:.0f}/100", 
                    font=("Segoe UI", 28, "bold"),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=8)
            
            # Rating text
            if overall_score >= 80:
                rating = "Excellent! 🌟"
                rating_desc = "Well-balanced spending"
            elif overall_score >= 60:
                rating = "Good 👍"
                rating_desc = "Managing well"
            elif overall_score >= 40:
                rating = "Fair ⚠️"
                rating_desc = "Needs attention"
            else:
                rating = "Needs Improvement 📉"
                rating_desc = "Review spending habits"
            
            tk.Label(score_card, text=rating, font=("Segoe UI", 14, "bold"),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=(0, 4))
            tk.Label(score_card, text=rating_desc, font=("Segoe UI", 9),
                    fg=palette["bg_primary"], bg=palette["success"]).pack(pady=(0, 12))
            
            # Metrics grid
            metrics_frame = tk.Frame(content, bg=palette["bg_primary"])
            metrics_frame.pack(fill=tk.X, pady=(0, 16))
            
            row1 = tk.Frame(metrics_frame, bg=palette["bg_primary"])
            row1.pack(fill=tk.X, pady=4)
            
            self._create_metric_card(row1, "Consistency", f"{consistency_score:.0f}/100", 
                                    palette["info"], "left")
            self._create_metric_card(row1, "Diversity", f"{diversity_score:.0f}/100", 
                                    palette["warning"], "left")
            
            row2 = tk.Frame(metrics_frame, bg=palette["bg_primary"])
            row2.pack(fill=tk.X, pady=4)
            
            self._create_metric_card(row2, "Control", f"{anomaly_score:.0f}/100", 
                                    palette["danger"], "left")
            self._create_metric_card(row2, "Avg Daily", f"₹{avg_daily:.0f}", 
                                    palette["primary"], "left")
            
            # Close button
            tk.Button(content, text="Close", command=top.destroy,
                     bg=palette["bg_secondary"], fg=palette["text_primary"],
                     font=("Segoe UI", 10), padx=20, pady=8, relief="flat", 
                     cursor="hand2").pack(pady=8)
            
        except Exception as e:
            logging.error(f"Error in financial health card: {e}")
            messagebox.showerror("Health Error", f"Error: {e}")

    def _create_metric_card(self, parent, title, value, color, side="left"):
        """Helper to create a metric display card."""
        card = tk.Frame(parent, bg=color, bd=0)
        card.pack(side=side, fill=tk.BOTH, expand=True, padx=4)
        
        palette = self.theme_manager.current_palette
        tk.Label(card, text=title, font=("Segoe UI", 8),
                fg=palette["bg_primary"], bg=color).pack(pady=(8, 2))
        tk.Label(card, text=value, font=("Segoe UI", 13, "bold"),
                fg=palette["bg_primary"], bg=color).pack(pady=(2, 8))

    def cleanup(self) -> None:
        """Cleanup resources when the frame is destroyed."""
        try:
            if self.current_figure is not None:
                plt.close(self.current_figure)
                self.current_figure = None
            
            # Close all matplotlib figures
            plt.close('all')
        except Exception as e:
            logging.error(f"Error during cleanup: {e}")
