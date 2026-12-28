import rclpy
from rclpy.node import Node
from arduinobot_msgs.srv import AddTwoints





class SimpleServiceServer(Node):
    def __init__(self):
        super().__init__('simple_service_server')
        self.service_ = self.create_service(AddTwoints, 'add_two_ints', self.serviceCallback)
        self.get_logger().info('Service server is ready to add two integers.')

    def serviceCallback(self, request, response):
        
        self.get_logger().info(f'Received request: a={request.a}, b={request.b}')
        response.sum = request.a + request.b
        self.get_logger().info(f' Sending response: sum={response.sum}')
        return response


def main():
    rclpy.init()
    node = SimpleServiceServer()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
        

    