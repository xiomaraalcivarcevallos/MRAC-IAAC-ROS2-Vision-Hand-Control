# ROS 2 Vision Hand Control

## Index
- [Overview](#overview)
- [Getting Started](#getting-started)
- [Demo](#demo)
- [Prompting & Debugging Notes](#prompting--debugging-notes)
- [Thesis Sensing Direction](#thesis-sensing-direction)
- [Authors](#authors)
- [References](#references)
- [Credits](#credits)

## MRAC (2026/2027): ROS 2 & Sensing - Vision Hand Control
This repository contains a ROS 2 Python publisher/subscriber pipeline developed for the **Advanced Technology** course of the second year of the Master in Robotics and Advanced Construction (MRAC2) at IAAC. It demonstrates decoupled node communication using computer vision (OpenCV + MediaPipe) to translate hand gestures into discrete robotic control states, alongside a sensing strategy for robotic pin insertion in 3D printed walls.

## Overview
The system is split into two standalone `ament_python` packages communicating over a single topic (`/hand_state`, `std_msgs/msg/Int32`):

* **`hand_detector_pkg`**: Captures webcam frames via OpenCV, extracts hand landmarks using MediaPipe, classifies the hand state, draws a custom overlay and publishes the state at 10 Hz.
* **`hand_reader_pkg`**: Subscribes to `/hand_state` and maps the incoming integer to a control state in the terminal.

```text
webcam -> hand_detector_pkg -> /hand_state (Int32) -> hand_reader_pkg
```

State encoding:
* `1` — Open palm (3+ fingers extended, comparing fingertip `y` vs. PIP joint `y`) -> Enable motion / Open gripper
* `0` — Closed fist -> Stop / Close gripper
* `-1` — No hand detected -> Standby

## Getting Started

### Prerequisites
* Ubuntu 24.04 (native or WSL2 on Windows)
* ROS 2 Jazzy (compatible with Humble)
* Python 3.12
* A USB webcam (tested with Logitech Brio 100)

### Dependencies
* `rclpy` & `std_msgs` — ROS 2 Python client library and standard messages
* `opencv-python` — webcam capture and frame processing
* `mediapipe==0.10.21` — hand landmark detection. Pinned because newer releases removed the legacy `mp.solutions` API used by this node
* `numpy<2` — array operations (pinned below 2.0 to avoid system `matplotlib` conflicts; also required by `mediapipe 0.10.21`)

Install Python dependencies:
```bash
pip install opencv-python "mediapipe==0.10.21" "numpy<2" --break-system-packages
```

Check the installation (should print `0.10.21 True`):
```bash
python3 -c "import cv2, mediapipe as mp; print(mp.__version__, hasattr(mp, 'solutions'))"
```

### Installing
Build both packages from the root of the workspace:
```bash
cd ~/ros2_hand_ws
colcon build --packages-select hand_detector_pkg hand_reader_pkg
source install/setup.bash
```

### Webcam setup on WSL2
WSL2 does not see USB devices by default. The webcam is shared from Windows with [usbipd-win](https://github.com/dorssel/usbipd-win).

1. In **Windows PowerShell (Administrator)**, find the webcam `BUSID`:
   ```powershell
   usbipd list
   ```
2. Share it (only the first time) and attach it to WSL. Keep an Ubuntu terminal open:
   ```powershell
   usbipd bind --busid <BUSID>
   usbipd attach --wsl --busid <BUSID>
   ```
3. In **Ubuntu**, check that the camera exists as `/dev/video0`:
   ```bash
   ls /dev/video*
   ```

While attached, the webcam is not available to Windows apps.

The detector opens the camera with the V4L2 backend and requests **MJPG** (compressed) frames at 640x480. Without this, the default uncompressed format is too heavy for the USB/IP connection and OpenCV fails with `select() timeout`.

### Deployment
Run each node in a separate terminal. Start the detector **only once**: the webcam can be used by one process at a time.

```bash
# Terminal 1 — Subscriber (listens)
source ~/ros2_hand_ws/install/setup.bash
ros2 run hand_reader_pkg reader_node

# Terminal 2 — Publisher (uses the webcam)
source ~/ros2_hand_ws/install/setup.bash
ros2 run hand_detector_pkg detector_node
```

Stop each node with `Ctrl + C`.

## Demo
With both nodes running, `detector_node` opens a window with the live camera image and a custom overlay, and publishes `1`, `0`, or `-1` to `/hand_state`. `reader_node` logs the received integer and the corresponding control action in real time.

**Live demo** — opening and closing the hand; the overlay colour and label change with the published state:

![Live demo](media/demo1.gif)

**Full process** — from launching the subscriber (`reader_node`) and the publisher (`detector_node`) to both nodes communicating over `/hand_state`:

![Full process](media/process.gif)

**Screenshots:**

| Open palm → `1` | Closed fist → `0` |
|---|---|
| ![Open palm](media/open_palm.png) | ![Closed fist](media/closed_fist.png) |

Overlay design:
* **Colour = state**: olive skeleton for open palm, garnet for closed fist, grey label when no hand is detected.
* **Fingertips highlighted** with rings, since they are the landmarks used to classify each finger.
* **Top-left label** shows the state and the exact value published on `/hand_state`.
* Anti-aliased lines (`cv2.LINE_AA`) for a clean render.

### Testing without a webcam
To verify the subscriber node independently using the ROS 2 CLI:
```bash
ros2 topic pub --once /hand_state std_msgs/msg/Int32 "{data: 1}"
ros2 topic pub --once /hand_state std_msgs/msg/Int32 "{data: 0}"
```

To check what the detector is publishing:
```bash
ros2 topic echo /hand_state
```

## Prompting & Debugging Notes
I used an LLM iteratively as a step-by-step guide instead of generating a single script. I requested two separate `ament_python` packages and verified each stage (workspace structure, `setup.py` entry points, `colcon build`, and topic communication) before moving forward.

How I instructed the LLM:
* Asked it to **review the existing repo first** against the task list and report what was missing, before writing any code.
* Asked for **one step at a time**, with an explanation of what each command does, so I could understand the process and not only copy it.
* Shared the **terminal output after every step** (as text or screenshots) so the next step was based on real results.
* Asked for a **custom visualization** of the hand skeleton instead of the default MediaPipe style.

Issues encountered and resolved:
1. **PowerShell vs. WSL2**: Initially ran Linux paths (`/opt/ros/`) inside Windows PowerShell. Switched to Ubuntu (`wsl`) and created the workspace in `~/ros2_hand_ws/src` to avoid `/mnt/c/` symlink and permission issues.
2. **NumPy / Matplotlib conflict**: Installing `mediapipe` pulled `numpy 2.x`, breaking Ubuntu's system `matplotlib` (`ImportError: numpy.core.multiarray failed to import`). Fixed by pinning `numpy<2` (`1.26.4`) and verifying with `python3 -c "import cv2, mediapipe; print('OK')"`.
3. **Hardware-free validation**: Validated the ROS 2 pub/sub pipeline using `ros2 topic pub --once` prior to connecting the webcam.
4. **MediaPipe without `solutions`**: `import mediapipe` worked, but the installed version no longer included `mp.solutions`, so the node would crash at start-up. Detected with `hasattr(mp, 'solutions')` → `False`. Fixed by pinning `mediapipe==0.10.21`.
5. **Webcam opens but sends no frames (WSL2)**: After attaching the camera with `usbipd`, `/dev/video0` existed and `isOpened()` returned `True`, but `cap.read()` failed with `select() timeout`. The camera was tested **alone with OpenCV, outside ROS**, to isolate the problem. Fixed by requesting MJPG frames (`CAP_V4L2` + `FOURCC 'MJPG'` + 640x480).
6. **Repeated `No se pudo leer frame` warnings**: Two `detector_node` instances were running and competing for the same webcam. Fixed by stopping all nodes (`Ctrl + C`, `pkill -f detector_node`) and running the detector only once.

## Thesis Sensing Direction
My thesis investigates **robotic pin insertion in 3D printed walls as a design parameter**: pins are inserted through the printed layers, and their position, spacing and depth become variables of the design. The insertion angle is an open question that I still need to study. Freshly printed layers deform under mechanical insertion, so open-loop execution based only on the nominal CAD model is not reliable.

### What to sense & why a Point Cloud is needed
A 2D RGB image does not provide metric depth or out-of-plane deformation. **3D Point Clouds (`sensor_msgs/PointCloud2`)** captured before and after each insertion are required to:
* **Measure layer deformation per insertion**: Compare pre- and post-insertion point clouds to quantify how much the printed layers displace, bulge, or sag depending on the insertion parameters (position, spacing, depth).
* **Update geometry and toolpath**: Feed the measured 3D deviation back into the digital model so subsequent printing toolpaths can compensate for local deformation.
* **Adapt the next insertion**: Recalculate the $(X, Y, Z)$ target for the next pin based on the actual deformed wall rather than the ideal geometry.

## Authors
- [Xiomara Alcivar](https://github.com/xiomaraalcivarcevallos) - MRAC Student

## References
- [ROS 2 Jazzy Documentation](https://docs.ros.org/en/jazzy/)
- [ROS 2 Humble Documentation](https://docs.ros.org/en/humble/)
- [MediaPipe Hand Landmarker](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker)
- [usbipd-win](https://github.com/dorssel/usbipd-win)
- [Microsoft — Connect USB devices to WSL](https://learn.microsoft.com/en-us/windows/wsl/connect-usb)

## Credits
- Institute for Advanced Architecture of Catalonia (IAAC) - Master in Robotics and Advanced Construction (MRAC)

<!--  DO NOT REMOVE
-->
#### Acknowledgements

- Creation of GitHub template: [Marita Georganta](https://www.linkedin.com/in/marita-georganta/) - Robotic Sensing Expert
- Creation of MRAC-IAAC GitHub Structure: [Huanyu Li](https://www.linkedin.com/in/huanyu-li-457590268/) - Robotic Researcher
