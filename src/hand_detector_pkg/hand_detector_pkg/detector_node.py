import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
import cv2
import mediapipe as mp

class HandDetectorNode(Node):
    def __init__(self):
        super().__init__('hand_detector_node')
        self.publisher_ = self.create_publisher(Int32, 'hand_state', 10)
        self.timer = self.create_timer(0.1, self.timer_callback)  # 10 Hz

        self.cap = cv2.VideoCapture(0)
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.get_logger().info('Nodo detector de mano iniciado.')

    def timer_callback(self):
        ret, frame = self.cap.read()
        if not ret:
            self.get_logger().warn('No se pudo leer frame de la webcam')
            return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)

        state = -1  # -1: Sin mano, 0: Cerrada, 1: Abierta

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)

                tips = [8, 12, 16, 20]
                pips = [6, 10, 14, 18]
                extended_fingers = sum(
                    1 for tip, pip in zip(tips, pips)
                    if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y
                )

                state = 1 if extended_fingers >= 3 else 0

        msg = Int32()
        msg.data = state
        self.publisher_.publish(msg)
        self.get_logger().info(f'Publicando estado de mano: {state}')

        cv2.imshow('MediaPipe Hand Detection', frame)
        cv2.waitKey(1)

    def destroy_node(self):
        self.cap.release()
        cv2.destroyAllWindows()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = HandDetectorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
