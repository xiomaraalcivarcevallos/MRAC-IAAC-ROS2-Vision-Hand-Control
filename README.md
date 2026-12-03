# ROS 2 Hand State Detection (MediaPipe + Publisher/Subscriber)

This repository contains two independent ROS 2 Python packages (`ament_python`) demonstrating decoupled node communication:
1. **`hand_detector_pkg`**: Captures webcam frames using OpenCV, detects hand landmarks via MediaPipe, classifies the hand state (`1` = Open Palm, `0` = Closed Fist, `-1` = No Hand), and publishes it as a `std_msgs/msg/Int32` on `/hand_state`.
2. **`hand_reader_pkg`**: Subscribes to `/hand_state`, reads the incoming integer, and logs the corresponding robotic control state.

---

## Architecture & Setup

* **Environment:** Ubuntu (WSL2 on Windows) + ROS 2 (compatible with Humble & Jazzy)
* **Dependencies:** `rclpy`, `std_msgs`, `opencv-python`, `mediapipe`, `numpy<2`

### Build & Run
```bash
# 1. Build both packages
cd ~/ros2_hand_ws
colcon build --packages-select hand_detector_pkg hand_reader_pkg
source install/setup.bash

# 2. Terminal 1 — Run the subscriber (reader)
ros2 run hand_reader_pkg reader_node

# 3. Terminal 2 — Run the publisher (detector with webcam)
source install/setup.bash
ros2 run hand_detector_pkg detector_node
