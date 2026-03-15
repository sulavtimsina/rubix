# Rubik's Cube Solver

A Python-based Rubik's Cube solver with a GUI that uses your camera to scan cube faces and provides step-by-step solutions.

## Features

- **Camera-based scanning**: Use your webcam to capture each face of the cube
- **Color detection**: Automatic HSV-based color recognition for all 6 colors
- **GUI interface**: Easy-to-use tkinter interface with color-coded buttons
- **Live preview**: See detected colors in real-time before capturing
- **3x3 and 4x4 support**: Choose your cube size from the dropdown
- **Optimal solutions**: Uses the Kociemba algorithm for near-optimal 3x3 solutions (typically 18-22 moves)
- **Step-by-step instructions**: Detailed move explanations with cube orientation guidance

## Screenshots

The application features:
- 6 color-coded buttons for scanning each face
- Preview frames showing captured colors
- Real-time camera view with grid overlay
- Solution panel with move notation and explanations

## Installation

### Prerequisites

- Python 3.8 or higher
- macOS, Linux, or Windows
- Webcam

### Setup

```bash
# Clone the repository
git clone https://github.com/sulavtimsina/rubix.git
cd rubix

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
.\venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Running the Application

```bash
# Using the run script (macOS/Linux)
./run.sh

# Or directly with Python
./venv/bin/python rubiks_solver.py
```

### How to Scan Your Cube

1. **Select cube size**: Choose 3x3 or 4x4 from the dropdown menu

2. **Scan each face**: Click on any color button to open the camera window
   - Position the cube face within the green grid overlay
   - The detected colors will appear in the preview box
   - Press **SPACE** to capture or **ESC** to cancel

3. **Cube orientation**: For consistent results, hold your cube with:
   - **White** center facing **UP**
   - **Green** center facing **towards you** (FRONT)

4. **Get solution**: After scanning all 6 faces, click **"SOLVE CUBE"**

### Reading the Solution

The solution uses standard cube notation:

| Move | Meaning |
|------|---------|
| U | Turn Up (white) face clockwise |
| D | Turn Down (yellow) face clockwise |
| F | Turn Front (green) face clockwise |
| B | Turn Back (blue) face clockwise |
| R | Turn Right (red) face clockwise |
| L | Turn Left (orange) face clockwise |
| ' | Counter-clockwise (e.g., U' = Up counter-clockwise) |
| 2 | Turn twice / 180 degrees (e.g., U2) |

## Dependencies

- `opencv-python` - Camera capture and image processing
- `numpy` - Array operations for color detection
- `kociemba` - Rubik's cube solving algorithm
- `Pillow` - Image handling for tkinter
- `tkinter` - GUI framework (included with Python)

## How It Works

1. **Color Detection**: Uses HSV color space to identify cube colors with tuned ranges for typical lighting conditions

2. **Kociemba Algorithm**: Converts the scanned cube state to Kociemba notation and solves using the two-phase algorithm, producing near-optimal solutions

3. **4x4 Support**: For 4x4 cubes, provides guidance on the reduction method (solve centers → pair edges → solve as 3x3)

## Troubleshooting

### Camera not detected
- Ensure your webcam is connected and not in use by another application
- On macOS, grant camera permissions when prompted

### Color detection issues
- Ensure good, consistent lighting
- Avoid shadows on the cube
- Hold the cube steady within the grid overlay

### Invalid cube state error
- Verify each face was scanned with the correct orientation
- Re-scan any faces that show incorrect colors in the preview

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
