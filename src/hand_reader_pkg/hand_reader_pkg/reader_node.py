import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32

class HandReaderNode(Node):
    def __init__(self):
        super().__init__('hand_reader_node')
        self.subscription = self.create_subscription(
            Int32,
            'hand_state',
            self.listener_callback,
            10
        )
        self.get_logger().info('Nodo lector iniciado. Esperando datos en /hand_state...')

    def listener_callback(self, msg):
        val = msg.data
        if val == 1:
            estado_str = "PALMA ABIERTA (1) -> Habilitar movimiento / Gripper abierto"
        elif val == 0:
            estado_str = "PUÑO CERRADO (0) -> Parada / Gripper cerrado"
        else:
            estado_str = "SIN DETECCIÓN (-1) -> En espera"

        self.get_logger().info(f'Recibido: {val} | Acción: {estado_str}')

def main(args=None):
    rclpy.init(args=args)
    node = HandReaderNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
