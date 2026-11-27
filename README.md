**GREEN PAINT STUDIO**

A desktop Paint Application built with Python, Tkinter and Pillow. It started from the sample Paint Application (peach theme) and was modified and extended with the required features and a new custom design.

**How to run**
1.	python -m pip install pillow
2.	Open the folder in VS Code and run paint_application.py
   
Screenshot of the whole UI design:
https://drive.google.com/file/d/16Bou4HJT5VO2lE3P0qNcS01nR5wpIwDB/view?usp=drivesdk


**Requirements Completed**
1. Bigger brush range
2. Undo button
3. Filled shapes
4. Extra shape tool (Triangle, plus Star and Hexagon)
5. Confirm before clearing
6. Quick colors (six one-click colors)
7. Screenshot of the whole UI design

1. **Bigger brush range**
2. 
**What I did:** In the original code, the brush size slider only went up to 30. I changed the to_ value of the slider to 100.

**Original code:**
size_slider = tk.Scale(toolbar, from_=1, to=30, orient="horizontal",
                       command=change_brush_size, length=100, ...)
                       
**My modified code:**
size_slider = tk.Scale(tools_bar, from_=1, to=100, orient="horizontal",
                       command=change_brush_size, length=170, ...)
                       
I also made the slider longer (length=170) so that 100 steps are easier to control.
The saved image must match the canvas. With thick brushes the original code had a problem. Tkinter draws lines with round ends (capstyle=tk.ROUND), but Pillow's draw.line() draws flat ends. At small sizes, it is not noticeable, but at size 100 the saved image had gaps and a different look from the screen. 
To fix it I wrote two helper functions, with the help of Ai and search response recommendations by chrome:
•	**draw_dot()** draws a filled circle on the Pillow image.
•	**draw_segment()** draws the line and then adds a circle at both ends, so the Pillow image has round ends exactly like the canvas.

I also made a single click leave a round dot, and removed smooth=True from the canvas line so the screen and the saved file draw the same path. The canvas and the Pillow image are both 900 x 550, so the saved image has the same size as the canvas.

2. **Undo button**
**How it works:** Before each action starts, the program takes a copy of the Pillow image.
•	In start_drawing() the copy is kept in pending_state (the picture before the action).
•	When the mouse is released, finish_drawing() pushes that copy onto a list called undo_stack using save_state().
•	When Undo is pressed, undo() removes the last copy from the list, makes it the current image, and calls refresh_canvas().

Because the whole picture is saved, it works the same way for a freehand stroke, a line, or any shape. Clicking a shape tool without dragging does not create an undo step. The stack keeps the last 30 actions (MAX_UNDO) so memory stays small. If there is nothing to undo, the status bar says "Nothing to undo".

Undo also works for Clear and Open, so a mistake there can be recovered. The shortcut Ctrl + Z also works.

3. **Filled shapes**
**How it works:** I added a checkbox called Fill shapes in the toolbar. It is linked to a variable:
fill_var = tk.BooleanVar(value=False)

•	**Preview (while dragging):** the shape is drawn with fill=current_color if the checkbox is ticked, or fill="" (transparent) if it is not.

•	**Final shape (saved in the image):** if the checkbox is ticked, draw.polygon(points, fill=current_color) fills the shape first. Then the outline is drawn on top.

The fill applies to Rectangle, Oval, Triangle, Star and Hexagon. (A line cannot be filled.) The status bar shows Fill: On or Fill: Off.

4. **Extra shape tool**
**What I added:** Triangle (the required extra shape), and I also added Star and Hexagon.

**How it works:** I changed the way shapes are drawn. All shapes now come from one function, shape_points(kind, x0, y0, x1, y1), which returns the corner points of the shape inside the box that the user drags:

**Shape**          	**Points**
Rectangle	      4 corners
Triangle	      top-middle, bottom-right, bottom-left
Hexagon	        6 points around the box
Star	          10 points (5 outer, 5 inner, calculated with math.cos and math.sin)
Oval	          72 small points around an ellipse

•	**Preview while dragging:** preview_shape_drawing() calls canvas.create_polygon() with these points, and deletes and redraws it on every mouse movement.

•	**Saved in the image:** draw_final_shape() uses the same points with Pillow (draw.polygon() and draw.line()), so the saved picture looks the same as the preview.

Because every shape uses the same points for the preview and the final drawing, adding another shape later only needs one more if in shape_points() and one more entry in the TOOLS list.

5. **Confirm before clearing**
**How it works:** clear_canvas() now begins with a Yes/No dialog:
answer = messagebox.askyesno(
    "Clear canvas",
    "Are you sure you want to clear the whole canvas?\n\n"
    "(You can still press Undo afterwards.)")
   
**if not answer:**
    return
•	Yes → the canvas is cleared (the old picture is first saved so Undo can bring it back).
•	No → the function stops with return and nothing is changed.

7. **Quick colors (six one-click colors)**
**How it works:** The colors are stored in a list called QUICK_COLORS: black, red, blue, green, yellow and purple. A for loop creates one small colored button for each. Each button calls set_color() with its own color, so one click changes the drawing color right away. The Choose Color button also changes color to show the current color.
for color_name, color_code in QUICK_COLORS:
    tk.Button(..., bg=color_code,
              command=lambda c=color_code: set_color(c)).pack(...)
c=color_code is important. Without it, all six buttons would use the last color in the loop. I used hex codes (for example #800080) for every color so Tkinter and Pillow show the same color. In Tkinter the name "green" is a different green than in Pillow, and the hex code avoids that.

8. **Screenshot**
   https://drive.google.com/file/d/16Bou4HJT5VO2lE3P0qNcS01nR5wpIwDB/view?usp=drivesdk


**Other modifications to the original source code**

Original	        What I changed
Peach             color palette	New green palette (BG_COLOR, PANEL_COLOR, BUTTON_COLOR,                     HOVER_COLOR, ACTIVE_COLOR, TEXT_COLOR) and the Trebuchet MS font

Window title      "My Paint Application"	"Green Paint Studio"

One toolbar	      Two toolbars: tools row (shapes, fill, size) and colors and actions row                   (quick colors, Undo, Clear, Open, Save)

Additional:
Canvas at the top	Toolbars at the top, canvas below, status bar at the bottom
Buttons all look the same	The selected tool is highlighted in dark green, so the user can see the active tool.

Color names like "black"	Hex codes like "#000000", so the screen and saved image match

Separate if for each shape	One shape_points() function and a TOOLS list used to build the buttons with a loop

(none)	Status bar showing the tool, color, size and fill setting

(none)	Ctrl + Z shortcut for Undo

Eraser kept after choosing a color	Choosing a color while using the eraser switches back to the brush

Clicking once did not draw	A single click now draws a dot

Theme change: **green**
I changed the theme color from the original peach to green, because it is my favorite color.  All colors are still stored as named constants at the top of the program, so the whole look changes in one place:

Name in the program	                      Color	Used for
BG_COLOR	#EAF6EC (very light green)	    Window background
PANEL_COLOR	#CFEBD4 (light green)	        Toolbars and status bar
BUTTON_COLOR	#A9D9B2 (soft green)	      Buttons
HOVER_COLOR	#7CC38A (medium green)	      Button color while pressed
ACTIVE_COLOR	#2E7D32 (dark green)	      Selected tool and canvas border
TEXT_COLOR	#1B3A1F (very dark green)	    Text on buttons and labels

Extra features I added
•	Star and Hexagon tools (besides the required Triangle)
•	Selected tool highlighting
•	Status bar
•	Ctrl + Z shortcut
•	Undo for Clear and Open (up to 30 steps)
•	Round, smooth brush ends that match in the saved image

•	https://drive.google.com/file/d/16Bou4HJT5VO2lE3P0qNcS01nR5wpIwDB/view?usp=drivesdk – screenshot of the UI
