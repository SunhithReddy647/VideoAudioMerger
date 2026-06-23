"""
Premium Design System for Video Audio Merger
─────────────────────────────────────────────
HSL-tuned color palette, glass-card styling, icon constants,
and reusable widget builder helpers.
"""
import customtkinter as ctk

# ── Color Palette ─────────────────────────────────────────────────────
# Primary accent — vibrant teal-cyan gradient endpoints
ACCENT_PRIMARY   = "#00D2FF"     # Bright cyan
ACCENT_SECONDARY = "#00ADB5"     # Deep teal
ACCENT_HOVER     = "#0097A7"     # Pressed teal
ACCENT_GLOW      = "#00D2FF"     # Glow / highlight

# Backgrounds — layered depth
BG_ROOT          = "#0D0D14"     # Deepest — window root
BG_DARK          = "#12121C"     # Dark surface — header / sidebars
BG_CARD          = "#1A1A28"     # Card surface
BG_CARD_HOVER    = "#222236"     # Card hover / active
BG_ELEVATED      = "#252538"     # Elevated surface (dropzones, inputs)
BG_INPUT         = "#16162A"     # Inside text inputs / textboxes

# Text
TEXT_PRIMARY     = "#F0F0F5"     # Bright headings
TEXT_SECONDARY   = "#9999B0"     # Muted captions
TEXT_DIM         = "#5C5C72"     # Very muted / disabled

# Semantic colors
SUCCESS          = "#00E676"     # Vivid green
SUCCESS_DIM      = "#1B5E20"     # Dark green bg
ERROR            = "#FF5252"     # Vivid red
ERROR_DIM        = "#B71C1C"     # Dark red bg
WARNING          = "#FFD740"     # Amber
INFO             = "#448AFF"     # Blue

# Borders
BORDER_SUBTLE    = "#2A2A40"     # Faint card borders
BORDER_ACCENT    = "#00ADB530"   # Translucent accent

# ── Aliases for backward compat ──────────────────────────────────────
SUCCESS_COLOR = SUCCESS
ERROR_COLOR   = ERROR
ACCENT_COLOR  = ACCENT_SECONDARY

# ── Font System ───────────────────────────────────────────────────────
FONT_FAMILY     = "Segoe UI"
FONT_MONO       = "Cascadia Code"   # Falls back to Consolas

def get_font(size=12, weight="normal"):
    return (FONT_FAMILY, size, weight)

def get_mono_font(size=11):
    return (FONT_MONO, size, "normal")

# ── Unicode Icon Constants ────────────────────────────────────────────
ICON_VIDEO     = "🎬"
ICON_AUDIO     = "🎵"
ICON_MERGE     = "⚡"
ICON_FOLDER    = "📁"
ICON_SETTINGS  = "⚙"
ICON_LOGS      = "📋"
ICON_MONITOR   = "👁"
ICON_QUEUE     = "📦"
ICON_CHECK     = "✓"
ICON_CROSS     = "✗"
ICON_PLAY      = "▶"
ICON_PAUSE     = "⏸"
ICON_CLOCK     = "⏱"
ICON_WAVE      = "〰"
ICON_DOWNLOAD  = "⬇"
ICON_DRAG      = "⇲"

# ── Reusable Style Helpers ────────────────────────────────────────────

def style_card(frame):
    """Applies premium glass-card look with subtle border."""
    frame.configure(
        fg_color=BG_CARD,
        corner_radius=16,
        border_width=1,
        border_color=BORDER_SUBTLE
    )

def create_section_label(parent, text, icon=""):
    """Creates a bold section heading with optional icon."""
    display = f"{icon}  {text}" if icon else text
    lbl = ctk.CTkLabel(
        parent,
        text=display,
        font=get_font(14, "bold"),
        text_color=ACCENT_PRIMARY
    )
    return lbl

def create_accent_button(parent, text, command=None, icon="", width=140, height=42):
    """Creates a premium gradient-style accent button."""
    display = f"{icon}  {text}" if icon else text
    btn = ctk.CTkButton(
        parent,
        text=display,
        font=get_font(13, "bold"),
        fg_color=ACCENT_SECONDARY,
        hover_color=ACCENT_HOVER,
        corner_radius=10,
        height=height,
        width=width,
        command=command
    )
    return btn

def create_secondary_button(parent, text, command=None, icon="", width=120):
    """Creates a subtle secondary button."""
    display = f"{icon}  {text}" if icon else text
    btn = ctk.CTkButton(
        parent,
        text=display,
        font=get_font(12),
        fg_color=BG_ELEVATED,
        hover_color=BG_CARD_HOVER,
        border_width=1,
        border_color=BORDER_SUBTLE,
        corner_radius=8,
        height=36,
        width=width,
        command=command
    )
    return btn

def create_drop_zone(parent, text, height=110):
    """Creates a styled drag-and-drop target area with dashed-border feel."""
    frame = ctk.CTkFrame(
        parent,
        fg_color=BG_INPUT,
        corner_radius=12,
        height=height,
        border_width=2,
        border_color=BORDER_SUBTLE
    )
    frame.grid_propagate(False)
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(0, weight=1)
    
    lbl = ctk.CTkLabel(
        frame,
        text=text,
        font=get_font(12, "italic"),
        text_color=TEXT_DIM
    )
    lbl.grid(row=0, column=0)
    
    return frame, lbl

def create_info_textbox(parent, height=120):
    """Creates a styled read-only textbox for metadata display."""
    tb = ctk.CTkTextbox(
        parent,
        height=height,
        fg_color=BG_INPUT,
        text_color=ACCENT_GLOW,
        font=get_mono_font(10),
        state="disabled",
        corner_radius=10,
        border_width=1,
        border_color=BORDER_SUBTLE
    )
    return tb

def create_progress_bar(parent, height=10):
    """Creates a styled progress bar."""
    pbar = ctk.CTkProgressBar(
        parent,
        height=height,
        progress_color=ACCENT_PRIMARY,
        fg_color=BG_INPUT,
        corner_radius=5
    )
    pbar.set(0.0)
    return pbar
