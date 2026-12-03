import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
import cv2
import mediapipe as mp

# Colores en formato BGR (OpenCV usa Azul, Verde, Rojo; no RGB)
GRANATE = (40, 20, 128)      # puño cerrado
OLIVA = (56, 130, 112)       # palma abierta
GRIS = (150, 150, 150)       # sin mano
BLANCO = (245, 245, 245)     # huesos del esqueleto

FINGERTIPS = [4, 8, 12, 16, 20]

STATE_STYLE = {
    1: ('OPEN PALM', OLIVA),
    0: ('CLOSED FIST', GRANATE),
    -1: ('NO HAND', GRIS),
}


class HandDetectorNode(Node):
    def __init__(self):
        super().__init__('hand_detector_node')
        self.publisher_ = self.create_publisher(Int32, 'hand_state', 10)
        self.timer = self.create_timer(0.1, self.timer_callback)  # 10 Hz

        self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7
        )
        self.get_logger().info('Nodo detector de mano iniciado.')

    def draw_hand(self, frame, hand_landmarks, color):
        h, w, _ = frame.shape
        # Convertir cada punto (0 a 1) a pixeles de la imagen
        pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks.landmark]

        # 1) Huesos: lineas finas y claras
        for a, b in self.mp_hands.HAND_CONNECTIONS:
            cv2.line(frame, pts[a], pts[b], BLANCO, 2, cv2.LINE_AA)

        # 2) Articulaciones: puntos pequenos con el color del estado
        for i, p in enumerate(pts):
            if i not in FINGERTIPS:
                cv2.circle(frame, p, 4, color, -1, cv2.LINE_AA)

        # 3) Puntas de los dedos: anillo grande + centro blanco
        for i in FINGERTIPS:
            cv2.circle(frame, pts[i], 9, color, 2, cv2.LINE_AA)
            cv2.circle(frame, pts[i], 3, BLANCO, -1, cv2.LINE_AA)

    def draw_label(self, frame, state):
        text, color = STATE_STYLE[state]
        label = f'{text}  |  /hand_state = {state}'
        font = cv2.FONT_HERSHEY_SIMPLEX
        (tw, th), _ = cv2.getTextSize(label, font, 0.6, 1)
        cv2.rectangle(frame, (12, 12), (12 + tw + 20, 12 + th + 20), color, -1)
        cv2.putText(frame, label, (22, 12 + th + 10), font, 0.6,
                    BLANCO, 1, cv2.LINE_AA)

    def timer_callback(self):
        ret, frame = self.cap.read()
        if not ret:
            self.get_logger().warn('No se pudo leer frame de la webcam')
            return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)

        state = -1  # -1: Sin mano, 0: Cerrada, 1: Abierta

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]

            tips = [8, 12, 16, 20]
            pips = [6, 10, 14, 18]
            extended_fingers = sum(
                1 for tip, pip in zip(tips, pips)
                if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y
            )
            state = 1 if extended_fingers >= 3 else 0

            # Dibujar DESPUES de calcular el estado, para usar su color
            self.draw_hand(frame, hand_landmarks, STATE_STYLE[state][1])

        self.draw_label(frame, state)

        msg = Int32()
        msg.data = state
        self.publisher_.publish(msg)
        self.get_logger().info(f'Publicando estado de mano: {state}')

        cv2.imshow('Hand State Detector', frame)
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
