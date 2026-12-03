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

## MRAC (2025/2026): ROS 2 & Sensing - Vision Hand Control
This repository contains a ROS 2 Python publisher/subscriber pipeline developed within the Master in Robotics and Advanced Construction (MRAC) at IAAC. It demonstrates decoupled node communication using computer vision (OpenCV + MediaPipe) to translate hand gestures into discrete robotic control states, alongside a sensing strategy for robotic pin insertion in 3D printed walls.

## Overview
The system is split into two standalone `ament_python` packages communicating over a single topic (`/hand_state`, `std_msgs/msg/Int32`):

* **`hand_detector_pkg`**: Captures webcam frames via OpenCV, extracts hand landmarks using MediaPipe, classifies the hand state, and publishes it at 10 Hz.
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

### Dependencies
* `rclpy` & `std_msgs` — ROS 2 Python client library and standard messages
* `opencv-python` — webcam capture and frame processing
* `mediapipe` — hand landmark detection
* `numpy<2` — array operations (pinned below 2.0 to avoid system `matplotlib` conflicts)

Install Python dependencies:
```bash
pip install opencv-python mediapipe "numpy<2" --break-system-packages
```

### Installing
Build both packages from the root of the workspace:
```bash
cd ~/ros2_hand_ws
colcon build --packages-select hand_detector_pkg hand_reader_pkg
source install/setup.bash
```

### Deployment
Run each node in a separate terminal:
```bash
# Terminal 1 — Subscriber
source ~/ros2_hand_ws/install/setup.bash
ros2 run hand_reader_pkg reader_node

# Terminal 2 — Publisher
source ~/ros2_hand_ws/install/setup.bash
ros2 run hand_detector_pkg detector_node
```

*Note for WSL2 users:* Attach the USB webcam to Ubuntu from Windows PowerShell before running `detector_node`:
```powershell
usbipd attach --wsl --busid <BUSID>
```

## Demo
With both nodes running, `detector_node` opens an OpenCV window showing the MediaPipe hand skeleton and publishes `1`, `0`, or `-1` to `/hand_state`. `reader_node` logs the received integer and corresponding control action in real time.

### Testing without a webcam
To verify the subscriber node independently using the ROS 2 CLI:
```bash
ros2 topic pub --once /hand_state std_msgs/msg/Int32 "{data: 1}"
ros2 topic pub --once /hand_state std_msgs/msg/Int32 "{data: 0}"
```

## Prompting & Debugging Notes
I used an LLM iteratively as a step-by-step guide instead of generating a single script. I requested two separate `ament_python` packages and verified each stage (workspace structure, `setup.py` entry points, `colcon build`, and topic communication) before moving forward.

Issues encountered and resolved:
1. **PowerShell vs. WSL2**: Initially ran Linux paths (`/opt/ros/`) inside Windows PowerShell. Switched to Ubuntu (`wsl`) and created the workspace in `~/ros2_hand_ws/src` to avoid `/mnt/c/` symlink and permission issues.
2. **NumPy / Matplotlib conflict**: Installing `mediapipe` pulled `numpy 2.5.5`, breaking Ubuntu's system `matplotlib` (`ImportError: numpy.core.multiarray failed to import`). Fixed by pinning `numpy<2` (`1.26.4`) and verifying with `python3 -c "import cv2, mediapipe; print('OK')"`.
3. **Hardware-free validation**: Validated the ROS 2 pub/sub pipeline using `ros2 topic pub --once` prior to connecting the webcam.

## Thesis Sensing Direction
My thesis investigates **structural reinforcement pin insertion in 3D printed walls**, specifically focusing on **diagonal (angled) insertions**. Freshly printed layers deform under mechanical insertion, so open-loop execution based only on the nominal CAD model is not reliable.

### What to sense & why a Point Cloud is needed
A 2D RGB image does not provide metric depth or out-of-plane deformation. **3D Point Clouds (`sensor_msgs/PointCloud2`)** captured before and after each insertion are required to:
* **Measure layer deformation by angle**: Compare pre- and post-insertion point clouds to quantify how much the printed layers displace, bulge, or sag under different diagonal insertion angles.
* **Update geometry and toolpath**: Feed the measured 3D deviation back into the digital model so subsequent printing toolpaths can compensate for local deformation.
* **Adapt the next insertion**: Recalculate the $(X, Y, Z)$ target and insertion vector for the next pin based on the actual deformed wall rather than the ideal geometry.

## Authors
- [Xiomara Alcivar](https://github.com/xiomaraalcivarcevallos) - MRAC Student

## References
- [ROS 2 Jazzy Documentation](https://docs.ros.org/en/jazzy/)
- [MediaPipe Hands Solutions](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker)

## Credits
- Institute for Advanced Architecture of Catalonia (IAAC) - Master in Robotics and Advanced Construction (MRAC)

<!--  DO NOT REMOVE
-->
#### Acknowledgements

- Creation of GitHub template: [Marita Georganta](https://www.linkedin.com/in/marita-georganta/) - Robotic Sensing Expert
- Creation of MRAC-IAAC GitHub Structure: [Huanyu Li](https://www.linkedin.com/in/huanyu-li-457590268/) - Robotic Researcher
