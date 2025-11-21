import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np
from ultralytics import YOLO
from vision_msgs.msg import Detection2D, Detection2DArray, BoundingBox2D, ObjectHypothesisWithPose, Pose2D, Point2D

class YOLODetector(Node):
    def __init__(self):
        super().__init__('yolo_detector_node')
        self.subscription = self.create_subscription(
            Image,
            '/camera/camera/color/image_rect_raw',
            self.image_callback,
            10)
        self.image_publisher = self.create_publisher(Image, '/strawberry_yolo_perception/output_image', 10)
        self.detection_publisher = self.create_publisher(Detection2DArray, '/strawberry_yolo_perception/detections', 10)
        self.bridge = CvBridge()
        
        # YOLOv8 모델 로드 (사전 학습된 모델 사용)
        # 'yolov8n.pt'는 YOLOv8 nano 모델로, 가볍고 빠르게 작동합니다。
        # 다른 모델 (s, m, l, x)를 사용하려면 해당 파일로 변경하세요。
        self.model = YOLO('yolov8n.pt') 
        self.get_logger().info('YOLOv8 Detector Node has been started and model loaded.')

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except Exception as e:
            self.get_logger().error(f'Error converting image: {e}')
            return

        # YOLOv8 추론 수행
        results = self.model(cv_image, verbose=False) # verbose=False로 콘솔 출력 줄임

        output_image = cv_image.copy()
        detections_array_msg = Detection2DArray()
        detections_array_msg.header = msg.header

        for r in results:
            for *xyxy, conf, cls in r.boxes.data:
                # 감지된 객체 정보 추출
                x1, y1, x2, y2 = map(int, xyxy)
                confidence = float(conf)
                class_id = int(cls)
                class_name = self.model.names[class_id] # 클래스 이름 가져오기

                # ROS vision_msgs/Detection2D 메시지 생성
                detection = Detection2D()
                detection.header = msg.header

                # 바운딩 박스 설정
                bbox = BoundingBox2D()
                bbox.center.position.x = float((x1 + x2) / 2)
                bbox.center.position.y = float((y1 + y2) / 2)
                bbox.size_x = float(x2 - x1)
                bbox.size_y = float(y2 - y1)
                detection.bbox = bbox

                # 객체 가설 설정
                hypothesis = ObjectHypothesisWithPose()
                hypothesis.hypothesis.class_id = class_name
                hypothesis.hypothesis.score = confidence
                detection.results.append(hypothesis)
                
                detections_array_msg.detections.append(detection)

                # 이미지에 바운딩 박스와 라벨 그리기
                color = (0, 255, 0) # 초록색
                cv2.rectangle(output_image, (x1, y1), (x2, y2), color, 2)
                label = f'{class_name} {confidence:.2f}'
                cv2.putText(output_image, label, (x1, y1 - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        # 처리된 이미지 발행
        try:
            self.image_publisher.publish(self.bridge.cv2_to_imgmsg(output_image, 'bgr8'))
        except Exception as e:
            self.get_logger().error(f'Error converting and publishing output image: {e}')

        # 감지 결과 발행
        self.detection_publisher.publish(detections_array_msg)


def main(args=None):
    rclpy.init(args=args)
    yolo_detector = YOLODetector()
    rclpy.spin(yolo_detector)
    yolo_detector.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
