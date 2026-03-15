#!/usr/bin/env python3
"""
Rubik's Cube Solver GUI - Captures cube faces via camera and provides solution.
Features: Six face buttons, preview frames, 3x3/4x4 selection, solve button.
"""

import cv2
import numpy as np
import kociemba
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import threading
from collections import Counter


# Color ranges in HSV for detection
COLOR_RANGES = {
    'white':  {'lower': np.array([0, 0, 180]), 'upper': np.array([180, 30, 255])},
    'yellow': {'lower': np.array([20, 100, 100]), 'upper': np.array([35, 255, 255])},
    'red1':   {'lower': np.array([0, 100, 100]), 'upper': np.array([10, 255, 255])},
    'red2':   {'lower': np.array([160, 100, 100]), 'upper': np.array([180, 255, 255])},
    'orange': {'lower': np.array([10, 100, 100]), 'upper': np.array([20, 255, 255])},
    'green':  {'lower': np.array([35, 100, 100]), 'upper': np.array([85, 255, 255])},
    'blue':   {'lower': np.array([85, 100, 100]), 'upper': np.array([130, 255, 255])},
}

# Face information
FACE_INFO = {
    'white':  {'name': 'White (Top/Up)', 'kociemba': 'U', 'bg': '#FFFFFF', 'fg': '#000000'},
    'yellow': {'name': 'Yellow (Bottom/Down)', 'kociemba': 'D', 'bg': '#FFFF00', 'fg': '#000000'},
    'green':  {'name': 'Green (Front)', 'kociemba': 'F', 'bg': '#00AA00', 'fg': '#FFFFFF'},
    'blue':   {'name': 'Blue (Back)', 'kociemba': 'B', 'bg': '#0000FF', 'fg': '#FFFFFF'},
    'red':    {'name': 'Red (Right)', 'kociemba': 'R', 'bg': '#FF0000', 'fg': '#FFFFFF'},
    'orange': {'name': 'Orange (Left)', 'kociemba': 'L', 'bg': '#FF8800', 'fg': '#FFFFFF'},
}

# Display colors for drawing
DISPLAY_COLORS = {
    'white': (255, 255, 255),
    'yellow': (0, 255, 255),
    'red': (0, 0, 255),
    'orange': (0, 165, 255),
    'green': (0, 255, 0),
    'blue': (255, 0, 0),
    'unknown': (128, 128, 128)
}


class CameraWindow:
    """Popup window for capturing a cube face."""

    def __init__(self, parent, face_color, grid_size, callback):
        self.parent = parent
        self.face_color = face_color
        self.grid_size = grid_size  # 3 or 4
        self.callback = callback
        self.captured_colors = None
        self.running = True

        # Create popup window
        self.window = tk.Toplevel(parent)
        self.window.title(f"Scan {FACE_INFO[face_color]['name']}")
        self.window.geometry("900x700")
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

        # Main frame
        main_frame = ttk.Frame(self.window, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Instructions
        info = FACE_INFO[face_color]
        ttk.Label(main_frame, text=f"Position the {info['name']} face in the grid",
                  font=('Helvetica', 14, 'bold')).pack(pady=5)
        ttk.Label(main_frame, text="Align the cube face with the grid overlay",
                  font=('Helvetica', 11)).pack()

        # Video frame
        self.video_label = ttk.Label(main_frame)
        self.video_label.pack(pady=10)

        # Preview frame
        preview_frame = ttk.Frame(main_frame)
        preview_frame.pack(pady=5)
        ttk.Label(preview_frame, text="Detected Colors:", font=('Helvetica', 11)).pack()
        self.preview_canvas = tk.Canvas(preview_frame, width=150, height=150, bg='gray')
        self.preview_canvas.pack(pady=5)

        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=10)

        ttk.Button(btn_frame, text="Capture (Space)", command=self.capture,
                   style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel (Esc)", command=self.on_close).pack(side=tk.LEFT, padx=5)

        # Bind keys
        self.window.bind('<space>', lambda e: self.capture())
        self.window.bind('<Escape>', lambda e: self.on_close())

        # Initialize camera
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Could not open camera")
            self.on_close()
            return

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        # Start video loop
        self.detected_colors = None
        self.update_video()

        # Focus window
        self.window.focus_force()
        self.window.grab_set()

    def detect_color(self, hsv_roi):
        """Detect the dominant color in an HSV region."""
        color_scores = {}

        for color_name, ranges in COLOR_RANGES.items():
            if color_name in ['red1', 'red2']:
                continue
            mask = cv2.inRange(hsv_roi, ranges['lower'], ranges['upper'])
            color_scores[color_name] = cv2.countNonZero(mask)

        # Special handling for red
        red1_mask = cv2.inRange(hsv_roi, COLOR_RANGES['red1']['lower'], COLOR_RANGES['red1']['upper'])
        red2_mask = cv2.inRange(hsv_roi, COLOR_RANGES['red2']['lower'], COLOR_RANGES['red2']['upper'])
        color_scores['red'] = cv2.countNonZero(red1_mask) + cv2.countNonZero(red2_mask)

        if max(color_scores.values()) == 0:
            return 'unknown'

        return max(color_scores, key=color_scores.get)

    def draw_grid_and_detect(self, frame):
        """Draw grid overlay and detect colors."""
        height, width = frame.shape[:2]

        # Calculate grid position (centered)
        grid_size_px = min(height, width) // 2
        start_x = (width - grid_size_px) // 2
        start_y = (height - grid_size_px) // 2
        cell_size = grid_size_px // self.grid_size

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        colors = []
        margin = cell_size // 4

        for row in range(self.grid_size):
            row_colors = []
            for col in range(self.grid_size):
                x1 = start_x + col * cell_size
                y1 = start_y + row * cell_size
                x2 = x1 + cell_size
                y2 = y1 + cell_size

                # Get color from center region
                roi = hsv[y1+margin:y2-margin, x1+margin:x2-margin]
                color = self.detect_color(roi)
                row_colors.append(color)

                # Draw cell outline
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

                # Draw small color indicator
                indicator_size = cell_size // 4
                ix1 = x1 + cell_size // 2 - indicator_size // 2
                iy1 = y1 + cell_size // 2 - indicator_size // 2
                cv2.rectangle(frame, (ix1, iy1), (ix1 + indicator_size, iy1 + indicator_size),
                             DISPLAY_COLORS.get(color, (128, 128, 128)), -1)
                cv2.rectangle(frame, (ix1, iy1), (ix1 + indicator_size, iy1 + indicator_size),
                             (0, 0, 0), 1)

            colors.append(row_colors)

        return colors

    def update_preview(self, colors):
        """Update the color preview canvas."""
        self.preview_canvas.delete('all')
        cell_size = 150 // self.grid_size

        for row in range(self.grid_size):
            for col in range(self.grid_size):
                color = colors[row][col]
                x1 = col * cell_size
                y1 = row * cell_size

                # Convert BGR to hex
                if color in DISPLAY_COLORS:
                    bgr = DISPLAY_COLORS[color]
                    hex_color = f'#{bgr[2]:02x}{bgr[1]:02x}{bgr[0]:02x}'
                else:
                    hex_color = '#808080'

                self.preview_canvas.create_rectangle(x1, y1, x1 + cell_size, y1 + cell_size,
                                                     fill=hex_color, outline='black')

    def update_video(self):
        """Update video frame."""
        if not self.running:
            return

        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)  # Mirror for intuitive alignment

            # Detect colors and draw grid
            self.detected_colors = self.draw_grid_and_detect(frame)

            # Update preview
            self.update_preview(self.detected_colors)

            # Convert to PhotoImage
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_rgb = cv2.resize(frame_rgb, (640, 480))
            img = Image.fromarray(frame_rgb)
            imgtk = ImageTk.PhotoImage(image=img)

            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        if self.running:
            self.window.after(30, self.update_video)

    def capture(self):
        """Capture the current face."""
        if self.detected_colors:
            # Verify center color matches expected face
            center_idx = self.grid_size // 2
            center_color = self.detected_colors[center_idx][center_idx]

            if center_color != self.face_color:
                result = messagebox.askyesno(
                    "Color Mismatch",
                    f"Center color detected as {center_color}, expected {self.face_color}.\n\n"
                    "Accept anyway?"
                )
                if not result:
                    return

            self.captured_colors = self.detected_colors
            self.callback(self.face_color, self.captured_colors)
            self.on_close()

    def on_close(self):
        """Close the camera window."""
        self.running = False
        if self.cap:
            self.cap.release()
        self.window.destroy()


class RubiksCubeGUI:
    """Main GUI application for Rubik's Cube Solver."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Rubik's Cube Solver")
        self.root.geometry("800x700")
        self.root.resizable(True, True)

        # State
        self.cube_state = {}
        self.cube_size = tk.StringVar(value="3x3")

        self.setup_ui()

    def setup_ui(self):
        """Setup the main UI."""
        # Style
        style = ttk.Style()
        style.configure('Accent.TButton', font=('Helvetica', 11, 'bold'))
        style.configure('Big.TButton', font=('Helvetica', 12, 'bold'), padding=10)

        # Main container
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Rubik's Cube Solver",
                                font=('Helvetica', 24, 'bold'))
        title_label.pack(pady=(0, 20))

        # Cube size selector
        size_frame = ttk.Frame(main_frame)
        size_frame.pack(pady=10)

        ttk.Label(size_frame, text="Cube Size:", font=('Helvetica', 12)).pack(side=tk.LEFT, padx=5)
        size_combo = ttk.Combobox(size_frame, textvariable=self.cube_size,
                                  values=["3x3", "4x4"], state="readonly", width=10)
        size_combo.pack(side=tk.LEFT, padx=5)
        size_combo.bind('<<ComboboxSelected>>', self.on_size_change)

        # Face buttons and previews frame
        faces_frame = ttk.Frame(main_frame)
        faces_frame.pack(pady=20, fill=tk.X)

        # Create 6 face buttons with preview canvases (2 rows x 3 columns)
        self.face_buttons = {}
        self.face_canvases = {}
        self.face_status = {}

        face_order = ['white', 'red', 'green', 'yellow', 'orange', 'blue']

        for i, face in enumerate(face_order):
            row = i // 3
            col = i % 3

            info = FACE_INFO[face]

            # Container for each face
            face_container = ttk.Frame(faces_frame)
            face_container.grid(row=row, column=col, padx=15, pady=10)

            # Button
            btn = tk.Button(face_container, text=info['name'].split()[0],
                           bg=info['bg'], fg=info['fg'],
                           font=('Helvetica', 12, 'bold'),
                           width=10, height=2,
                           command=lambda f=face: self.scan_face(f))
            btn.pack(pady=5)
            self.face_buttons[face] = btn

            # Preview canvas
            canvas = tk.Canvas(face_container, width=90, height=90, bg='lightgray',
                              highlightthickness=1, highlightbackground='gray')
            canvas.pack(pady=5)
            self.face_canvases[face] = canvas

            # Status label
            status = ttk.Label(face_container, text="Not scanned", foreground='gray')
            status.pack()
            self.face_status[face] = status

        # Configure grid columns to be equal
        for col in range(3):
            faces_frame.columnconfigure(col, weight=1)

        # Solve button
        solve_frame = ttk.Frame(main_frame)
        solve_frame.pack(pady=20)

        self.solve_btn = tk.Button(solve_frame, text="SOLVE CUBE",
                                   font=('Helvetica', 16, 'bold'),
                                   bg='#4CAF50', fg='white',
                                   width=20, height=2,
                                   command=self.solve_cube)
        self.solve_btn.pack()

        # Reset button
        reset_btn = ttk.Button(solve_frame, text="Reset All", command=self.reset_all)
        reset_btn.pack(pady=10)

        # Solution display
        solution_frame = ttk.LabelFrame(main_frame, text="Solution", padding=10)
        solution_frame.pack(pady=10, fill=tk.BOTH, expand=True)

        self.solution_text = tk.Text(solution_frame, height=12, width=70,
                                     font=('Courier', 11), wrap=tk.WORD)
        self.solution_text.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(solution_frame, orient=tk.VERTICAL,
                                  command=self.solution_text.yview)
        self.solution_text.configure(yscrollcommand=scrollbar.set)

    def on_size_change(self, event=None):
        """Handle cube size change."""
        self.reset_all()
        size = self.cube_size.get()
        if size == "4x4":
            messagebox.showinfo(
                "4x4 Cube",
                "4x4 cube solving uses the reduction method.\n\n"
                "The solver will guide you to:\n"
                "1. Solve centers\n"
                "2. Pair edges\n"
                "3. Solve as 3x3\n\n"
                "Note: 4x4 solutions are approximations."
            )

    def get_grid_size(self):
        """Get current grid size."""
        return 4 if self.cube_size.get() == "4x4" else 3

    def scan_face(self, face_color):
        """Open camera window to scan a face."""
        CameraWindow(self.root, face_color, self.get_grid_size(), self.on_face_captured)

    def on_face_captured(self, face_color, colors):
        """Callback when a face is captured."""
        self.cube_state[face_color] = colors
        self.update_face_preview(face_color, colors)
        self.face_status[face_color].configure(text="Scanned", foreground='green')

    def update_face_preview(self, face_color, colors):
        """Update the preview canvas for a face."""
        canvas = self.face_canvases[face_color]
        canvas.delete('all')

        grid_size = len(colors)
        cell_size = 90 // grid_size

        for row in range(grid_size):
            for col in range(grid_size):
                color = colors[row][col]
                x1 = col * cell_size
                y1 = row * cell_size

                if color in DISPLAY_COLORS:
                    bgr = DISPLAY_COLORS[color]
                    hex_color = f'#{bgr[2]:02x}{bgr[1]:02x}{bgr[0]:02x}'
                else:
                    hex_color = '#808080'

                canvas.create_rectangle(x1, y1, x1 + cell_size, y1 + cell_size,
                                        fill=hex_color, outline='black')

    def reset_all(self):
        """Reset all captured faces."""
        self.cube_state = {}
        for face in self.face_canvases:
            self.face_canvases[face].delete('all')
            self.face_status[face].configure(text="Not scanned", foreground='gray')
        self.solution_text.delete('1.0', tk.END)

    def validate_cube_state(self):
        """Validate the cube state."""
        grid_size = self.get_grid_size()
        expected_count = grid_size * grid_size

        all_colors = []
        for face in self.cube_state.values():
            for row in face:
                all_colors.extend(row)

        color_counts = Counter(all_colors)
        errors = []

        for color in ['white', 'yellow', 'red', 'orange', 'green', 'blue']:
            count = color_counts.get(color, 0)
            if count != expected_count:
                errors.append(f"{color}: {count} (should be {expected_count})")

        if 'unknown' in color_counts:
            errors.append(f"Unknown colors: {color_counts['unknown']}")

        return errors

    def colors_to_kociemba(self):
        """Convert captured colors to Kociemba notation string."""
        face_map = {
            'white': 'U', 'red': 'R', 'green': 'F',
            'yellow': 'D', 'orange': 'L', 'blue': 'B'
        }

        kociemba_order = ['white', 'red', 'green', 'yellow', 'orange', 'blue']
        cube_string = ""

        for face in kociemba_order:
            for row in self.cube_state[face]:
                for color in row:
                    cube_string += face_map.get(color, '?')

        return cube_string

    def solve_cube(self):
        """Solve the cube and display solution."""
        # Check if all faces are scanned
        required_faces = ['white', 'yellow', 'red', 'orange', 'green', 'blue']
        missing = [f for f in required_faces if f not in self.cube_state]

        if missing:
            messagebox.showwarning(
                "Missing Faces",
                f"Please scan all faces first.\n\nMissing: {', '.join(missing)}"
            )
            return

        # Validate
        errors = self.validate_cube_state()
        if errors:
            result = messagebox.askyesno(
                "Validation Warning",
                f"Cube state may be invalid:\n\n" + "\n".join(errors) +
                "\n\nTry to solve anyway?"
            )
            if not result:
                return

        self.solution_text.delete('1.0', tk.END)

        if self.cube_size.get() == "4x4":
            self.solve_4x4()
        else:
            self.solve_3x3()

    def solve_3x3(self):
        """Solve 3x3 cube using Kociemba algorithm."""
        cube_string = self.colors_to_kociemba()

        try:
            solution = kociemba.solve(cube_string)
            self.display_solution(solution)
        except Exception as e:
            self.solution_text.insert(tk.END, f"Error solving cube: {e}\n\n")
            self.solution_text.insert(tk.END, "The scanned cube state may be invalid.\n")
            self.solution_text.insert(tk.END, "Please ensure all faces were scanned correctly.\n")
            self.solution_text.insert(tk.END, f"\nCube string: {cube_string}")

    def solve_4x4(self):
        """Provide 4x4 solving guidance (reduction method)."""
        self.solution_text.insert(tk.END, "=" * 50 + "\n")
        self.solution_text.insert(tk.END, "4x4 CUBE SOLVING GUIDE (Reduction Method)\n")
        self.solution_text.insert(tk.END, "=" * 50 + "\n\n")

        self.solution_text.insert(tk.END, "HOW TO HOLD THE CUBE:\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  - WHITE face on TOP\n")
        self.solution_text.insert(tk.END, "  - GREEN face towards YOU (FRONT)\n\n")

        self.solution_text.insert(tk.END, "STEP 1: SOLVE CENTERS\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  Solve the 4 center pieces of each face.\n")
        self.solution_text.insert(tk.END, "  Order: White -> Yellow -> Green -> Blue -> Red -> Orange\n\n")

        self.solution_text.insert(tk.END, "STEP 2: PAIR EDGES\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  Pair up matching edge pieces.\n")
        self.solution_text.insert(tk.END, "  Use the 'slice-flip-slice' technique.\n\n")

        self.solution_text.insert(tk.END, "STEP 3: SOLVE AS 3x3\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  Once reduced, solve like a 3x3 cube.\n\n")

        self.solution_text.insert(tk.END, "PARITY ALGORITHMS (if needed):\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  OLL Parity: Rw U2 x Rw U2 Rw U2 Rw' U2 Lw U2\n")
        self.solution_text.insert(tk.END, "              Rw' U2 Rw U2 Rw' U2 Rw'\n\n")
        self.solution_text.insert(tk.END, "  PLL Parity: r2 U2 r2 Uw2 r2 u2\n")

    def display_solution(self, solution):
        """Display the solution with formatting."""
        moves = solution.split()

        self.solution_text.insert(tk.END, "=" * 50 + "\n")
        self.solution_text.insert(tk.END, "SOLUTION FOUND!\n")
        self.solution_text.insert(tk.END, "=" * 50 + "\n\n")

        self.solution_text.insert(tk.END, "HOW TO HOLD THE CUBE:\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  - WHITE face on TOP (U)\n")
        self.solution_text.insert(tk.END, "  - GREEN face towards YOU (F)\n")
        self.solution_text.insert(tk.END, "  - Keep this orientation throughout!\n\n")

        self.solution_text.insert(tk.END, f"SOLUTION ({len(moves)} moves):\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, f"  {solution}\n\n")

        self.solution_text.insert(tk.END, "MOVE NOTATION:\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")
        self.solution_text.insert(tk.END, "  U = Up (white)      D = Down (yellow)\n")
        self.solution_text.insert(tk.END, "  F = Front (green)   B = Back (blue)\n")
        self.solution_text.insert(tk.END, "  R = Right (red)     L = Left (orange)\n")
        self.solution_text.insert(tk.END, "  ' = Counter-clockwise\n")
        self.solution_text.insert(tk.END, "  2 = Turn twice (180 degrees)\n\n")

        self.solution_text.insert(tk.END, "STEP-BY-STEP:\n")
        self.solution_text.insert(tk.END, "-" * 30 + "\n")

        move_explanations = {
            'U': "Turn UP (white) face clockwise",
            "U'": "Turn UP (white) face counter-clockwise",
            'U2': "Turn UP (white) face 180 degrees",
            'D': "Turn DOWN (yellow) face clockwise",
            "D'": "Turn DOWN (yellow) face counter-clockwise",
            'D2': "Turn DOWN (yellow) face 180 degrees",
            'F': "Turn FRONT (green) face clockwise",
            "F'": "Turn FRONT (green) face counter-clockwise",
            'F2': "Turn FRONT (green) face 180 degrees",
            'B': "Turn BACK (blue) face clockwise",
            "B'": "Turn BACK (blue) face counter-clockwise",
            'B2': "Turn BACK (blue) face 180 degrees",
            'R': "Turn RIGHT (red) face clockwise",
            "R'": "Turn RIGHT (red) face counter-clockwise",
            'R2': "Turn RIGHT (red) face 180 degrees",
            'L': "Turn LEFT (orange) face clockwise",
            "L'": "Turn LEFT (orange) face counter-clockwise",
            'L2': "Turn LEFT (orange) face 180 degrees",
        }

        for i, move in enumerate(moves, 1):
            explanation = move_explanations.get(move, move)
            self.solution_text.insert(tk.END, f"  {i:2d}. {move:3s} - {explanation}\n")

    def run(self):
        """Run the application."""
        self.root.mainloop()


def main():
    # Check for required packages
    try:
        from PIL import Image, ImageTk
    except ImportError:
        print("Installing Pillow for image handling...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'Pillow'])
        from PIL import Image, ImageTk

    app = RubiksCubeGUI()
    app.run()


if __name__ == "__main__":
    main()
