import base64
import io
import math
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw

# 1. GREEN COLOR PALETTE AND FONTS (change these to restyle the whole app)
BG_COLOR = "#EAF6EC"        # window background
PANEL_COLOR = "#CFEBD4"     # toolbar and status bar background
BUTTON_COLOR = "#A9D9B2"    # normal button color
HOVER_COLOR = "#7CC38A"     # button color while it is pressed
ACTIVE_COLOR = "#2E7D32"    # the currently selected tool and canvas border
ACTIVE_TEXT = "#FFFFFF"     # text on the selected tool / dark colors
TEXT_COLOR = "#1B3A1F"      # text color
FONT_MAIN = ("Trebuchet MS", 10, "bold")
FONT_SMALL = ("Trebuchet MS", 9)

# 2. MAIN WINDOW AND CANVAS SETTINGS
MAX_UNDO = 30               # how many actions can be undone

# Hex codes are used for every color so Tkinter and Pillow show the EXACT same
# color (names like "green" and "purple" mean different colors in the two).
QUICK_COLORS = [
    ("Black", "#000000"),
    ("Red", "#FF0000"),
    ("Blue", "#0000FF"),
    ("Green", "#00AA00"),
    ("Yellow", "#FFEB00"),
    ("Purple", "#800080"),
]

TOOLS = [
    ("Brush", "brush"),
    ("Eraser", "eraser"),
    ("Line", "line"),
    ("Rectangle", "rectangle"),
    ("Oval", "oval"),
    ("Triangle", "triangle"),   # new shape tool
    ("Star", "star"),           # bonus shape tool
    ("Hexagon", "hexagon"),     # bonus shape tool
]
SHAPE_TOOLS = ("rectangle", "oval", "triangle", "star", "hexagon")

root = tk.Tk()
root.title("Green Paint Studio")
root.configure(bg=BG_COLOR)

# Fit the canvas to the screen (works on a laptop AND on a phone).
SCREEN_W = root.winfo_screenwidth()
SCREEN_H = root.winfo_screenheight()
CANVAS_WIDTH = max(280, min(900, SCREEN_W - 40))
CANVAS_HEIGHT = max(250, min(550, int(SCREEN_H * 0.42)))
if SCREEN_W >= 1000:
    root.geometry("1000x760")

# The status bar is packed first so it always stays at the bottom.
status_var = tk.StringVar()
status_bar = tk.Label(root, textvariable=status_var, bg=PANEL_COLOR,
                      fg=TEXT_COLOR, font=FONT_SMALL, anchor="w",
                      padx=12, pady=5)
status_bar.pack(side="bottom", fill="x")

# Variable linked to the "Fill shapes" checkbox (True = filled shapes).
fill_var = tk.BooleanVar(value=False)

# 3. DRAWING SETTINGS
current_color = "#000000"
brush_size = 5
tool = "brush"
start_x = start_y = None
last_x = last_y = None
preview_shape = None
undo_stack = []             # earlier copies of the image, used by Undo
pending_state = None        # copy of the image taken when the mouse is pressed
moved = False               # did the mouse move after being pressed?


# 4. HELPER FUNCTIONS
def update_status(message=""):
    """Show the current tool, color, size and fill setting at the bottom."""
    text = (f"Tool: {tool.capitalize()}    |    Color: {current_color.upper()}"
            f"    |    Size: {brush_size}    |    "
            f"Fill: {'On' if fill_var.get() else 'Off'}")
    if message:
        text += f"    —    {message}"
    status_var.set(text)


def readable_text_for(color):
    """Return white or dark text, whichever is easier to read on this color."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return ACTIVE_TEXT if (0.299 * r + 0.587 * g + 0.114 * b) < 140 else TEXT_COLOR


def draw_dot(x, y, size, color):
    """Draw a round dot on the Pillow image (matches the canvas round brush)."""
    r = (size - 1) / 2
    draw.ellipse((x - r, y - r, x + r, y + r), fill=color)


def draw_segment(x0, y0, x1, y1, size, color):
    """Draw a thick line with ROUND ends on the Pillow image.

    Pillow's own line() has flat ends, which leaves gaps on thick strokes.
    Adding a dot at each end makes it look the same as the Tkinter canvas.
    """
    draw.line((x0, y0, x1, y1), fill=color, width=size)
    draw_dot(x0, y0, size, color)
    draw_dot(x1, y1, size, color)


def shape_points(kind, x0, y0, x1, y1):
    """Return the corner points of a shape that fits in the dragged box."""
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    if kind == "rectangle":
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if kind == "triangle":
        return [(cx, y0), (x1, y1), (x0, y1)]
    if kind == "hexagon":
        return [(x0 + w / 4, y0), (x1 - w / 4, y0), (x1, cy),
                (x1 - w / 4, y1), (x0 + w / 4, y1), (x0, cy)]
    if kind == "star":
        points = []
        for i in range(10):                      # 5 outer + 5 inner points
            angle = math.radians(-90 + i * 36)
            radius = 1.0 if i % 2 == 0 else 0.4
            points.append((cx + radius * (w / 2) * math.cos(angle),
                           cy + radius * (h / 2) * math.sin(angle)))
        return points
    # oval: many small straight sides look like a smooth ellipse
    return [(cx + (w / 2) * math.cos(math.radians(a)),
             cy + (h / 2) * math.sin(math.radians(a))) for a in range(0, 360, 5)]


def flatten(points):
    """Turn [(x1, y1), (x2, y2)] into [x1, y1, x2, y2] for Tkinter."""
    return [value for point in points for value in point]


def save_state(snapshot):
    """Store a copy of the image so the action can be undone."""
    undo_stack.append(snapshot)
    if len(undo_stack) > MAX_UNDO:
        undo_stack.pop(0)


# 5. TOOL FUNCTIONS
def set_color(color):
    """Change the drawing color (used by Quick Colors and the color chooser)."""
    global current_color
    current_color = color
    color_button.config(bg=color, activebackground=color,
                        fg=readable_text_for(color),
                        activeforeground=readable_text_for(color))
    if tool == "eraser":          # picking a color while erasing = go back to brush
        set_tool("brush")
    update_status()


def choose_color():
    """Open the color chooser and update the drawing color."""
    selected = colorchooser.askcolor(title="Choose a color",
                                     initialcolor=current_color)
    if selected[1] is not None:
        set_color(selected[1])


def set_tool(selected_tool):
    """Change the active drawing tool and highlight its button."""
    global tool
    tool = selected_tool
    for name, button in tool_buttons.items():
        if name == tool:
            button.config(bg=ACTIVE_COLOR, fg=ACTIVE_TEXT,
                          activebackground=ACTIVE_COLOR,
                          activeforeground=ACTIVE_TEXT)
        else:
            button.config(bg=BUTTON_COLOR, fg=TEXT_COLOR,
                          activebackground=HOVER_COLOR,
                          activeforeground=TEXT_COLOR)
    update_status()


def change_brush_size(value):
    """Update the brush size using the slider (1 to 100)."""
    global brush_size
    brush_size = int(float(value))
    update_status()


# 6. FREEHAND DRAWING
def start_drawing(event):
    """Remember the mouse position and an 'undo' copy when drawing starts."""
    global last_x, last_y, start_x, start_y
    global pending_state, moved, preview_shape
    last_x, last_y = event.x, event.y
    start_x, start_y = event.x, event.y
    pending_state = image.copy()     # picture BEFORE this action
    moved = False
    preview_shape = None

    if tool in ("brush", "eraser"):
        # A single click leaves a round dot, on the canvas and the image.
        color = "#FFFFFF" if tool == "eraser" else current_color
        r = brush_size / 2
        canvas.create_oval(event.x - r, event.y - r, event.x + r, event.y + r,
                           fill=color, outline="")
        draw_dot(event.x, event.y, brush_size, color)


def draw_motion(event):
    """Draw while the left mouse button is held."""
    global last_x, last_y, moved
    if pending_state is None:
        return
    moved = True
    color = "#FFFFFF" if tool == "eraser" else current_color
    if tool in ("brush", "eraser"):
        # Draw on the visible Tkinter canvas.
        canvas.create_line(last_x, last_y, event.x, event.y,
                           fill=color, width=brush_size,
                           capstyle=tk.ROUND, joinstyle=tk.ROUND)
        # Draw on the Pillow image for saving.
        draw_segment(last_x, last_y, event.x, event.y, brush_size, color)
        last_x, last_y = event.x, event.y
    else:
        preview_shape_drawing(event)


# 7. SHAPE DRAWING
def preview_shape_drawing(event):
    """Show a temporary shape while the mouse is dragged."""
    global preview_shape
    if preview_shape is not None:
        canvas.delete(preview_shape)
    if tool == "line":
        preview_shape = canvas.create_line(
            start_x, start_y, event.x, event.y,
            fill=current_color, width=brush_size, capstyle=tk.ROUND)
    elif tool in SHAPE_TOOLS:
        points = shape_points(tool, start_x, start_y, event.x, event.y)
        preview_shape = canvas.create_polygon(
            flatten(points),
            fill=current_color if fill_var.get() else "",
            outline=current_color, width=brush_size, joinstyle=tk.ROUND)


def draw_final_shape(event):
    """Draw the finished shape on the Pillow image (same look as the preview)."""
    if tool == "line":
        draw_segment(start_x, start_y, event.x, event.y,
                     brush_size, current_color)
    elif tool in SHAPE_TOOLS:
        points = shape_points(tool, start_x, start_y, event.x, event.y)
        if fill_var.get():
            draw.polygon(points, fill=current_color)
        # Outline: closed line with rounded corners.
        draw.line(points + [points[0]], fill=current_color,
                  width=brush_size, joint="curve")
        for x, y in points:
            draw_dot(x, y, brush_size, current_color)


def finish_drawing(event):
    """Store the finished action in the Pillow image and remember it for Undo."""
    global preview_shape, pending_state
    if pending_state is None:
        return

    if tool in ("brush", "eraser"):
        save_state(pending_state)
    elif tool == "line" or tool in SHAPE_TOOLS:
        if moved:                       # ignore a click without dragging
            draw_final_shape(event)
            save_state(pending_state)

    pending_state = None
    preview_shape = None
    refresh_canvas()


# 8. CANVAS MANAGEMENT
def to_photo(img):
    """Convert a Pillow image into a Tkinter image (no ImageTk needed)."""
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return tk.PhotoImage(data=base64.b64encode(buffer.getvalue()).decode("ascii"))


def refresh_canvas():
    """Display the current Pillow image on the Tkinter canvas."""
    global canvas_image
    canvas.delete("all")
    canvas_image = to_photo(image)
    canvas.create_image(0, 0, anchor="nw", image=canvas_image)


def undo(event=None):
    """Remove the most recent drawing action (stroke, shape, clear or open)."""
    global image, draw, preview_shape
    if not undo_stack:
        update_status("Nothing to undo")
        return
    image = undo_stack.pop()
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()
    update_status("Undid the last action")


def clear_canvas():
    """Ask for confirmation, then replace the drawing with a blank image."""
    global image, draw, preview_shape
    answer = messagebox.askyesno(
        "Clear canvas",
        "Are you sure you want to clear the whole canvas?\n\n"
        "(You can still press Undo afterwards.)")
    if not answer:                      # the user chose No
        return
    save_state(image.copy())
    image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()
    update_status("Canvas cleared")


# 9. OPEN AND SAVE IMAGE
def open_image():
    """Open an image and display it on the canvas."""
    global image, draw
    file_path = filedialog.askopenfilename(
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")])
    if file_path:
        try:
            opened_image = Image.open(file_path).convert("RGB")
            opened_image = opened_image.resize((CANVAS_WIDTH, CANVAS_HEIGHT))
            save_state(image.copy())    # so opening a file can be undone
            image = opened_image
            draw = ImageDraw.Draw(image)
            refresh_canvas()
            update_status("Image opened")
        except Exception as error:
            messagebox.showerror("Error", f"Could not open image:\n{error}")


def save_image():
    """Save the current drawing as an image file."""
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG Image", "*.png"),
                   ("JPEG Image", "*.jpg"),
                   ("Bitmap Image", "*.bmp")])
    if file_path:
        try:
            image.save(file_path)
            messagebox.showinfo("Saved", "Your drawing has been saved!")
        except Exception as error:
            messagebox.showerror("Error", f"Could not save image:\n{error}")


# 10. TOOLBARS
def make_button(parent, text, command):
    """Create one green button so we do not repeat the styling."""
    return tk.Button(parent, text=text, command=command,
                     bg=BUTTON_COLOR, fg=TEXT_COLOR,
                     activebackground=HOVER_COLOR, activeforeground=TEXT_COLOR,
                     font=FONT_MAIN, relief="flat", padx=9, pady=4,
                     cursor="hand2")


def arrange(parent, widgets, per_row):
    """Place widgets in a grid that wraps to a new row (so it fits phones)."""
    for i, widget in enumerate(widgets):
        widget.grid(row=i // per_row, column=i % per_row, padx=3, pady=3)


PER_ROW = max(3, min(12, (SCREEN_W - 20) // 95))   # buttons per row

# Tools: shapes, fill option and brush size
tools_bar = tk.Frame(root, bg=PANEL_COLOR, padx=8, pady=6)
tools_bar.pack(pady=(10, 4))

tool_buttons = {}
tools_widgets = []
for label, name in TOOLS:
    # name=name makes each lambda remember its OWN tool name.
    button = make_button(tools_bar, label, lambda name=name: set_tool(name))
    tool_buttons[name] = button
    tools_widgets.append(button)

tools_widgets.append(tk.Checkbutton(
    tools_bar, text="Fill shapes", variable=fill_var, command=update_status,
    bg=PANEL_COLOR, fg=TEXT_COLOR, activebackground=PANEL_COLOR,
    activeforeground=TEXT_COLOR, selectcolor="white", font=FONT_MAIN,
    cursor="hand2"))

size_slider = tk.Scale(tools_bar, from_=1, to=100, orient="horizontal",
                       label="Size", command=change_brush_size, length=150,
                       bg=PANEL_COLOR, fg=TEXT_COLOR, font=FONT_SMALL,
                       troughcolor=BUTTON_COLOR, activebackground=ACTIVE_COLOR,
                       highlightthickness=0)
size_slider.set(5)
tools_widgets.append(size_slider)
arrange(tools_bar, tools_widgets, PER_ROW)

# Quick colors, color chooser and actions
colors_bar = tk.Frame(root, bg=PANEL_COLOR, padx=8, pady=6)
colors_bar.pack(pady=4)

color_widgets = []
for color_name, color_code in QUICK_COLORS:
    color_widgets.append(tk.Button(
        colors_bar, text=" ", width=4, bg=color_code,
        activebackground=color_code, relief="flat", bd=0,
        highlightthickness=2, highlightbackground=PANEL_COLOR, cursor="hand2",
        command=lambda c=color_code: set_color(c)))

color_button = make_button(colors_bar, "Choose Color", choose_color)
color_widgets.append(color_button)
color_widgets.append(make_button(colors_bar, "Undo", undo))
color_widgets.append(make_button(colors_bar, "Clear", clear_canvas))
color_widgets.append(make_button(colors_bar, "Open", open_image))
color_widgets.append(make_button(colors_bar, "Save", save_image))
arrange(colors_bar, color_widgets, PER_ROW)

# 11. CANVAS AND PILLOW IMAGE
# A frame around the canvas works as a dark green border.
canvas_frame = tk.Frame(root, bg=ACTIVE_COLOR, padx=4, pady=4)
canvas_frame.pack(padx=10, pady=8)

canvas = tk.Canvas(canvas_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT,
                   bg="white", cursor="cross", highlightthickness=0)
canvas.pack()

# Pillow image stores the drawing so it can be saved (same size as canvas).
image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
draw = ImageDraw.Draw(image)
canvas_image = None

# 12. CONNECT EVENTS
canvas.bind("<Button-1>", start_drawing)
canvas.bind("<B1-Motion>", draw_motion)
canvas.bind("<ButtonRelease-1>", finish_drawing)
root.bind("<Control-z>", undo)          # keyboard shortcut for Undo

# Show the starting tool and color in the interface.
set_color(current_color)
set_tool("brush")
refresh_canvas()

# 13. RUN THE APPLICATION
root.mainloop()
