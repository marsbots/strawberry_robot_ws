import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class StrawberryDetector(Node):

    def __init__(self):
        super().__init__('strawberry_detector')
        self.subscription = self.create_subscription(
            Image,
            '/camera/camera/color/image_rect_raw',
            self.image_callback,
            10)
        self.publisher = self.create_publisher(Image, '/strawberry_detector/output_image', 10)
        self.bridge = CvBridge()
        self.get_logger().info('Strawberry Detector Node has been started.')

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except Exception as e:
            self.get_logger().error(f'Error converting image: {e}')
            return

        # 딸기 감지 로직 (간단한 색상 기반 필터링)
        hsv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)

        # 붉은색 범위 정의 (딸기 색상)
        # OpenCV에서 H(색조)는 0-179 범위이므로, 붉은색은 두 개의 범위로 나뉨
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([179, 255, 255])

        mask1 = cv2.inRange(hsv_image, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv_image, lower_red2, upper_red2)
        mask = cv2.bitwise_or(mask1, mask2)

        # 노이즈 제거 (선택 사항)
        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)

        # 윤곽선 찾기
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        output_image = cv_image.copy()
        for contour in contours:
            # 작은 영역 무시 (노이즈 필터링)
            if cv2.contourArea(contour) > 500:
                # 윤곽선을 둘러싸는 최소한의 원 그리기
                ((x, y), radius) = cv2.minEnclosingCircle(contour)
                if radius > 10: # 너무 작은 원 무시
                    cv2.circle(output_image, (int(x), int(y)), int(radius), (0, 255, 0), 2)
                    cv2.putText(output_image, "Strawberry", (int(x) - 50, int(y) - 20),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # 처리된 이미지를 ROS2 메시지로 변환하여 발행
        try:
            self.publisher.publish(self.bridge.cv2_to_imgmsg(output_image, 'bgr8'))
        except Exception as e:
            self.get_logger().error(f'Error converting and publishing image: {e}')

def main(args=None):
    rclpy.init(args=args)
    strawberry_detector = StrawberryDetector()
    rclpy.spin(strawberry_detector)
    strawberry_detector.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
