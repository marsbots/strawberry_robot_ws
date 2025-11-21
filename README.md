# 자율주행 딸기 로봇 개발 문서

이 문서는 ROS2, Intel RealSense D405 카메라 및 UWB를 활용한 자율주행 딸기 로봇 개발 환경 설정 및 영상 인식 노드 개발 과정을 안내합니다.

## 1. 개발 환경 설정

### 1.1. ROS2 설치 및 설정 (Ubuntu 22.04 LTS 기준 - Humble)

현재 시스템에 ROS2 Humble이 설치되어 있다고 가정합니다.

#### 1.1.1. rosdep 업데이트

종속성 해결을 위해 `rosdep` 데이터베이스를 업데이트합니다.

```bash
rosdep update
```
**진행 상황:** `rosdep update` 성공.

### 1.2. Intel RealSense D405 카메라 설정

RealSense 카메라를 ROS2에서 사용하기 위한 SDK인 `librealsense`와 ROS2 래퍼를 설치합니다.

#### 1.2.1. librealsense 설치 및 문제 해결

**초기 `apt` 저장소 설정 시도 및 GPG 키 오류:**
처음에는 Intel RealSense의 `apt` 저장소를 추가하려 했으나, GPG 공개 키 문제로 인해 `E: The repository 'https://librealsense.intel.com/Debian/apt-repo jammy InRelease' is not signed.` 오류가 발생했습니다. `apt-key adv` 명령은 더 이상 권장되지 않으며 작동하지 않았습니다.

**해결 과정:**
올바른 방법으로 GPG 키를 추가하고 `librealsense`를 설치했습니다.

1.  **기존 `librealsense` 저장소 파일 제거:**
    ```bash
    sudo rm /etc/apt/sources.list.d/archive_uri-https_librealsense_intel_com_debian_apt-repo-jammy.list
    sudo rm /etc/apt/sources.list.d/librealsense.list
    ```
2.  **필수 패키지 설치:**
    ```bash
    sudo apt-get update && sudo apt-get install -y software-properties-common
    ```
3.  **키링 디렉토리 생성:**
    ```bash
    sudo mkdir -p /etc/apt/keyrings
    ```
4.  **RealSense 키링 다운로드 및 설치:**
    ```bash
    sudo wget -qO - https://librealsense.intel.com/Debian/apt-repo/pool/main/i/intel-realsense-keyring/intel-realsense-keyring_1.0.0_all.deb | sudo dpkg -i -
    ```
5.  **`librealsense` 저장소 추가:**
    ```bash
    echo "deb https://librealsense.intel.com/Debian/apt-repo $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/librealsense.list
    ```
6.  **`apt` 패키지 목록 업데이트:**
    ```bash
    sudo apt-get update
    ```
7.  **`librealsense` 패키지 설치:**
    ```bash
    sudo apt-get install -y librealsense2-dkms librealsense2-utils librealsense2-dev librealsense2-dbg
    ```
**진행 상황:** `librealsense` 버전 `2.56.5`가 성공적으로 설치되었습니다.

#### 1.2.2. RealSense ROS2 Wrapper 설치 및 문제 해결

ROS2에서 RealSense 카메라를 사용하기 위한 래퍼인 `realsense-ros`를 설치합니다.

**초기 `ros2-development` 브랜치 빌드 실패 (버전 불일치):**
최초 `ros2-development` 브랜치를 클론하여 빌드하려 했으나, 설치된 `librealsense` 버전(`2.56.5`)과 `realsense-ros` 래퍼가 요구하는 버전(`2.57.0`) 간의 불일치로 인해 빌드 오류가 발생했습니다.

**`r/4.56.4` 브랜치 시도 및 빌드 실패:**
`librealsense` `2.56.5`와 호환될 것으로 예상되는 `r/4.56.4` 브랜치로 변경하여 빌드를 시도했으나, 여전히 동일한 `realsense2` 버전(`2.57.0`) 요구로 인해 빌드에 실패했습니다.

**`CMakeLists.txt` 수정 시도 및 빌드 실패 (호환성 문제):**
`realsense-ros` 래퍼의 `CMakeLists.txt` 파일을 수정하여 `realsense2`의 최소 요구 버전을 `2.56.0`으로 낮췄지만, `RS2_STREAM_LABELED_POINT_CLOUD`, `RS2_STREAM_OCCUPANCY` 등 `librealsense` `2.56.5` 버전에 없는 기능들을 `realsense-ros` 코드가 사용하고 있어 컴파일 오류가 발생했습니다.

**최종 해결 과정 (`librealsense` 수동 빌드 및 설치):**
현재 설치된 `librealsense` 버전과 `realsense-ros` 래퍼의 `ros2-development` 브랜치 코드 간의 호환성 문제를 해결하기 위해, `librealsense`를 최신 버전으로 수동 빌드 및 설치하는 방법을 선택했습니다.

1.  **작업 공간 및 `realsense-ros` 디렉토리 정리:**
    ```bash
    cd ~/strawberry_robot_ws/src
    rm -rf realsense-ros
    ```
2.  **기존 `librealsense` 패키지 제거:**
    ```bash
    sudo apt-get purge -y librealsense2* && sudo apt-get autoremove -y
    ```
3.  **`librealsense` 저장소 클론 (최신 버전):**
    ```bash
    rm -rf /home/heo7743/librealsense && cd /home/heo7743 && git clone https://github.com/IntelRealSense/librealsense.git
    ```
4.  **`librealsense` 빌드 종속성 설치:**
    ```bash
    sudo apt-get update && sudo apt-get install -y cmake libusb-1.0-0-dev libglfw3-dev libssl-dev libudev-dev libjpeg-dev libpng-dev libtiff-dev libwebp-dev libgtk-3-dev
    ```
5.  **`librealsense` 빌드 및 설치:**
    ```bash
    cd /home/heo7743/librealsense && mkdir build && cd build && cmake ../ -DCMAKE_BUILD_TYPE=Release -DBUILD_PYTHON_BINDINGS=true -DBUILD_EXAMPLES=true -DBUILD_GRAPHICAL_EXAMPLES=true && sudo make uninstall && make clean && make -j$(nproc) && sudo make install
    ```
    **진행 상황:** `librealsense`가 최신 버전으로 성공적으로 빌드/설치되었습니다.

6.  **`realsense-ros` 저장소 클론 (`ros2-master` 브랜치로 변경):**
    `ros2-development` 브랜치와의 지속적인 호환성 문제로 인해, 더 안정적인 `ros2-master` 브랜치로 변경하여 클론했습니다.
    ```bash
    cd ~/strawberry_robot_ws/src
    git clone https://github.com/IntelRealSense/realsense-ros.git -b ros2-master
    ```
7.  **`realsense-ros` 래퍼 종속성 설치:**
    ```bash
    cd ~/strawberry_robot_ws
    rosdep install -i --from-path src --rosdistro humble -y
    ```
8.  **`realsense-ros` 래퍼 빌드:**
    `CMakeLists.txt` 파일의 `find_package(realsense2 2.57.0)` 부분을 **`find_package(realsense2 2.56.0)`으로 미리 수정**한 후 빌드를 진행했습니다.
    ```bash
    source /opt/ros/humble/setup.bash && colcon build --symlink-install
    ```
    **진행 상황:** `realsense2_camera` 패키지 빌드 성공.

#### 1.2.3. 카메라 기능 확인 및 문제 해결

카메라 노드와 컬러 스트림이 제대로 작동하는지 확인합니다.

1.  **`setup.bash` 파일 실행 권한 부여:**
    `strawberry_robot_ws/install/setup.bash` 파일에 실행 권한이 없어 `허가 거부` 오류가 발생했습니다. 이를 해결하기 위해 실행 권한을 부여했습니다.
    ```bash
    chmod +x /home/heo7743/strawberry_robot_ws/install/setup.bash
    ```
2.  **RealSense ROS2 노드 실행 (새 터미널):**
    `color/image_raw` 토픽 발행 문제를 해결하기 위해 `enable_color` 및 `rgb_camera.color_profile`, `rgb_camera.color_format`, `depth_module.color_profile`, `depth_module.color_format`, `device_type` 파라미터를 명시적으로 전달했습니다.
    ```bash
    source /opt/ros/humble/setup.bash
    source /home/heo7743/strawberry_robot_ws/install/setup.bash
    ros2 launch realsense2_camera rs_launch.py enable_color:=true rgb_camera.color_profile:="640,480,30" rgb_camera.color_format:=RGB8 depth_module.color_profile:="640,480,30" depth_module.color_format:=RGB8 device_type:=d405 log_level:=debug
    ```
    **발생한 문제:**
    *   초기 `ros2 topic info /camera/color/image_raw` 결과 `Publisher count: 0`으로 컬러 스트림이 발행되지 않음.
    *   RealSense 노드 로그 분석 결과, `depth_module.color_profile`이 `848x480x30`으로 열리는 것을 확인. `rgb_camera` 파라미터가 D405에서는 무시되고 `depth_module` 파라미터가 컬러 스트림을 제어하는 것으로 판단.
    **해결 과정:** `strawberry_detector` 노드의 구독 토픽을 RealSense 노드가 실제로 발행하는 `/camera/camera/color/image_rect_raw`로 변경.
    **진행 상황:** RealSense 노드 성공적으로 실행 및 `/camera/camera/color/image_rect_raw` 토픽 발행 확인.
3.  **ROS2 토픽 목록 및 정보 확인 (새 터미널):**
    ```bash
    source /opt/ros/humble/setup.bash
    source ~/strawberry_robot_ws/install/setup.bash
    ros2 topic list
    ros2 topic info /camera/color/image_raw
    ```
    **진행 상황:** `ros2 topic list`에 `/camera/color/image_raw`가 보였으나, `ros2 topic info`에서는 `Publisher count: 0`으로 실제 데이터 발행은 없었음. `/camera/camera/color/image_rect_raw` 토픽이 실제로 발행되고 있음을 확인.
4.  **RealSense Viewer를 통한 확인 (선택 사항):**
    ```bash
    realsense-viewer
    ```
    **진행 상황:** 카메라 영상이 정상적으로 출력됨을 확인했습니다.

### 1.4. ROS2 환경 자동 소싱 설정

새로운 터미널을 열 때마다 ROS2 환경을 수동으로 소싱하는 불편함을 해결하기 위해 `~/.bashrc` 파일에 자동 소싱 설정을 추가했습니다.

1.  **`~/.bashrc` 파일 열기:**
    ```bash
    gedit ~/.bashrc
    ```
2.  **파일 끝에 다음 두 줄 추가:**
    ```bash
    source /opt/ros/humble/setup.bash
    source /home/heo7743/strawberry_robot_ws/install/setup.bash
    ```
3.  **변경 사항 적용:**
    ```bash
    source ~/.bashrc
    ```
    **진행 상황:** 새로운 터미널에서 ROS2 환경이 자동으로 소싱되도록 설정 완료.

### 1.5. UWB (Ultra-Wideband) 설정

UWB 모듈은 특정 하드웨어에 따라 설정 방법이 크게 달라집니다. 여기서는 일반적인 접근 방식과 고려 사항을 설명합니다.

#### 1.5.1. 하드웨어 선택 및 연결

*   **모듈 선택:** Decawave DWM1000, Pozyx, OpenUWB 등 ROS2와 연동 가능한 UWB 모듈을 선택합니다.
*   **연결:** 선택한 모듈의 데이터시트를 참조하여 로봇의 제어 보드(예: Raspberry Pi, NVIDIA Jetson)에 연결합니다. 일반적으로 UART, SPI 또는 USB를 통해 연결됩니다.

#### 1.5.2. ROS2 패키지 설치 및 설정

*   **기존 패키지 검색:** GitHub, ROS Wiki 등에서 선택한 UWB 모듈을 지원하는 ROS2 패키지를 검색합니다.
    *   예시 검색어: `ros2 uwb decawave`, `ros2 pozyx`
*   **패키지 클론 및 빌드:** 적절한 패키지를 찾으면 `strawberry_robot_ws/src` 디렉토리에 클론하고 빌드합니다.
    ```bash
    cd ~/strawberry_robot_ws/src
    git clone <UWB_ROS2_PACKAGE_URL>
    cd ..
    rosdep install -i --from-path src --rosdistro humble -y
    colcon build --symlink-install
    source install/setup.bash
    ```
*   **설정 파일 수정:** UWB 패키지의 `launch` 파일이나 `config` 파일을 수정하여 사용 중인 UWB 모듈의 설정(예: 시리얼 포트, 통신 속도, 앵커 위치)에 맞게 조정합니다.

#### 1.5.3. UWB 데이터 확인

UWB 노드가 실행되고 데이터를 발행하는지 확인합니다.

```bash
# UWB ROS2 노드 실행 (예시)
ros2 launch <UWB_PACKAGE_NAME> <UWB_LAUNCH_FILE>.launch.py

# 새 터미널에서 토픽 확인
ros2 topic list
ros2 topic echo /uwb/data # 예시 토픽
```

**참고:** UWB 모듈의 실제 설치 및 설정은 선택한 하드웨어와 해당 ROS2 드라이버에 따라 크게 달라집니다. 위 지침은 일반적인 가이드라인이며, 특정 UWB 모듈에 대한 자세한 내용은 해당 제조사의 문서나 ROS2 커뮤니티 자료를 참조해야 합니다.

## 2. 영상 인식 노드 개발 (Python + OpenCV)

카메라 영상을 인식하여 딸기를 감지하는 ROS2 노드를 파이썬과 OpenCV를 사용하여 개발합니다.

### 2.1. `strawberry_perception` ROS2 파이썬 패키지 생성

`rclpy`, `cv_bridge`, `sensor_msgs`를 의존성으로 하는 `strawberry_perception` 패키지를 생성했습니다.
```bash
source /opt/ros/humble/setup.bash && source ~/strawberry_robot_ws/install/setup.bash && cd ~/strawberry_robot_ws/src && ros2 pkg create --build-type ament_python strawberry_perception --dependencies rclpy cv_bridge sensor_msgs
```
**진행 상황:** 패키지 성공적으로 생성.

### 2.2. `strawberry_detector.py` 노드 작성 및 수정

`strawberry_perception` 패키지 내부에 `strawberry_detector.py` 스크립트를 생성하여 카메라 영상 처리 로직을 구현했습니다.

**초기 구현 및 목적:**
*   `/camera/color/image_raw` 토픽 구독.
*   `cv_bridge`를 사용하여 ROS 이미지 메시지를 OpenCV 이미지(NumPy 배열)로 변환.
*   간단한 HSV 색상 기반 필터링을 통해 붉은색 영역(딸기) 감지.
*   감지된 영역에 원과 "Strawberry" 텍스트를 표시.
*   처리된 이미지를 `/strawberry_detector/output_image` 토픽으로 발행.

**디버깅을 위한 수정 (원본 이미지 발행):**
RealSense 카메라 노드에서 `/camera/color/image_raw` 토픽이 발행되지 않는 문제로 인해 `strawberry_detector` 노드가 입력 영상을 받지 못하는 상황이었습니다. 이를 진단하기 위해 `strawberry_detector.py`의 감지 로직을 일시적으로 주석 처리하고, 입력으로 받은 이미지를 변경 없이 그대로 `/strawberry_detector/output_image` 토픽으로 발행하도록 수정했습니다.

**최종 수정 (구독 토픽 변경 및 감지 로직 활성화):**
RealSense 노드가 `/camera/color/image_raw` 대신 `/camera/camera/color/image_rect_raw` 토픽을 발행하는 것을 확인한 후, `strawberry_detector` 노드의 구독 토픽을 `/camera/camera/color/image_rect_raw`로 변경했습니다. 이후 딸기 감지 로직을 다시 활성화했습니다.
```python
# ~/strawberry_robot_ws/src/strawberry_perception/strawberry_perception/strawberry_detector.py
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
            '/camera/camera/color/image_rect_raw', # 구독 토픽 변경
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

        # 딸기 감지 로직 (활성화됨)
        hsv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)

        # 붉은색 범위 정의 (딸기 색상)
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
```
**진행 상황:** `strawberry_detector.py` 파일 성공적으로 수정.

### 2.3. 패키지 설정 파일 수정

`strawberry_perception` 패키지가 올바르게 동작하도록 `setup.py`와 `package.xml` 파일을 수정했습니다.

1.  **`setup.py` 수정:** `entry_points`에 `strawberry_detector` 노드를 추가하여 `ros2 run` 명령으로 실행 가능하도록 설정.
    ```python
    # ~/strawberry_robot_ws/src/strawberry_perception/setup.py
    # ... (생략) ...
        entry_points={
            'console_scripts': [
                'strawberry_detector = strawberry_perception.strawberry_detector:main',
            ],
        },
    )
    ```
2.  **`package.xml` 수정:** `python3-opencv` 의존성 추가.
    ```xml
    <!-- ~/strawberry_robot_ws/src/strawberry_perception/package.xml -->
    <!-- ... (생략) ... -->
      <depend>sensor_msgs</depend>
      <depend>python3-opencv</depend>
    <!-- ... (생략) ... -->
    ```
**진행 상황:** `setup.py` 및 `package.xml` 파일 성공적으로 수정.

### 2.4. 패키지 빌드 및 테스트

수정된 노드 및 설정 파일을 적용하고 기능을 테스트했습니다.

1.  **`strawberry_perception` 패키지 빌드:**
    ```bash
    source /opt/ros/humble/setup.bash
    source ~/strawberry_robot_ws/install/setup.bash
    cd ~/strawberry_robot_ws
    colcon build --packages-select strawberry_perception
    ```
    **진행 상황:** 패키지 성공적으로 빌드.
2.  **노드 실행 및 시각화 시도:**
    *   **RealSense 노드 실행:**
        ```bash
        source /opt/ros/humble/setup.bash
        source ~/strawberry_robot_ws/install/setup.bash
        ros2 launch realsense2_camera rs_launch.py enable_color:=true rgb_camera.color_profile:="640,480,30" rgb_camera.color_format:=RGB8 depth_module.color_profile:="640,480,30" depth_module.color_format:=RGB8 device_type:=d405 log_level:=debug
        ```
    *   **`strawberry_detector` 노드 실행:**
        ```bash
        source /opt/ros/humble/setup.bash
        source ~/strawberry_robot_ws/install/setup.bash
        ros2 run strawberry_perception strawberry_detector
        ```
    *   **`rqt_image_view`로 결과 확인:**
        ```bash
        source /opt/ros/humble/setup.bash
        source ~/strawberry_robot_ws/install/setup.bash
        /opt/ros/humble/lib/rqt_image_view/rqt_image_view /strawberry_detector/output_image
        ```
    **발생한 문제 및 해결:**
    *   `rqt_image_view` 명령을 찾을 수 없는 문제: 환경 소싱 문제로 확인되어 전체 경로를 사용하여 실행했습니다.
    *   `realsense2_camera_node`에서 `/camera/color/image_raw` 토픽 발행 안 되는 문제: `rqt_graph`에서도 해당 토픽과 노드 간의 연결이 확인되지 않았습니다. `enable_color` 및 관련 파라미터들을 명시적으로 전달했음에도 해결되지 않았습니다. RealSense 노드 로그 분석 결과, D405 카메라의 컬러 스트림은 `depth_module.color_profile` 파라미터에 의해 제어되며, `/camera/camera/color/image_rect_raw` 토픽으로 발행됨을 확인했습니다.
    *   **최종 확인:** `strawberry_detector` 노드의 구독 토픽을 `/camera/camera/color/image_rect_raw`로 변경하고, 감지 로직을 활성화한 후 `rqt_image_view`를 통해 카메라 앞에 놓인 딸기가 성공적으로 인식되는 것을 확인했습니다.

## 3. 딥러닝 기반 객체 감지 노드 개발 (Python + YOLOv8)

다양한 사물 인식을 위해 딥러닝 기반의 YOLOv8 모델을 ROS2 환경에 통합하는 노드를 개발합니다.

### 3.1. `strawberry_yolo_perception` ROS2 파이썬 패키지 생성

`rclpy`, `cv_bridge`, `sensor_msgs`, `vision_msgs`를 의존성으로 하는 `strawberry_yolo_perception` 패키지를 생성했습니다.
```bash
source /opt/ros/humble/setup.bash
source ~/strawberry_robot_ws/install/setup.bash
cd ~/strawberry_robot_ws/src
ros2 pkg create --build-type ament_python strawberry_yolo_perception --dependencies rclpy cv_bridge sensor_msgs vision_msgs
```
**진행 상황:** 패키지 성공적으로 생성.

### 3.2. `ultralytics` 라이브러리 설치

YOLOv8 모델 사용을 위해 `ultralytics` 라이브러리를 설치했습니다.
```bash
pip install ultralytics
```
**진행 상황:** `ultralytics` 및 관련 종속성(numpy, torch, torchvision, opencv-python 등) 성공적으로 설치.

### 3.3. `yolo_detector_node.py` 노드 작성 및 수정

`strawberry_yolo_perception` 패키지 내부에 `yolo_detector_node.py` 스크립트를 생성하여 YOLOv8 기반 객체 감지 로직을 구현했습니다.

**구현 목적:**
*   RealSense 카메라의 컬러 이미지 토픽 (`/camera/camera/color/image_rect_raw`) 구독.
*   `ultralytics` 라이브러리를 사용하여 YOLOv8 nano 모델 (`yolov8n.pt`) 로드 및 추론 수행.
*   감지된 객체(바운딩 박스, 클래스 이름, 신뢰도)를 이미지에 시각화.
*   시각화된 이미지를 `/strawberry_yolo_perception/output_image` 토픽으로 발행.
*   감지된 객체 정보를 `vision_msgs/Detection2DArray` 메시지 형태로 `/strawberry_yolo_perception/detections` 토픽으로 발행.

```python
# ~/strawberry_robot_ws/src/strawberry_yolo_perception/strawberry_yolo_perception/yolo_detector_node.py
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
        
        self.model = YOLO('yolov8n.pt') 
        self.get_logger().info('YOLOv8 Detector Node has been started and model loaded.')

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except Exception as e:
            self.get_logger().error(f'Error converting image: {e}')
            return

        results = self.model(cv_image, verbose=False)

        output_image = cv_image.copy()
        detections_array_msg = Detection2DArray()
        detections_array_msg.header = msg.header

        for r in results:
            for *xyxy, conf, cls in r.boxes.data:
                x1, y1, x2, y2 = map(int, xyxy)
                confidence = float(conf)
                class_id = int(cls)
                class_name = self.model.names[class_id]

                detection = Detection2D()
                detection.header = msg.header

                bbox = BoundingBox2D()
                bbox.center.position.x = float((x1 + x2) / 2)
                bbox.center.position.y = float((y1 + y2) / 2)
                bbox.size_x = float(x2 - x1)
                bbox.size_y = float(y2 - y1)
                detection.bbox = bbox

                hypothesis = ObjectHypothesisWithPose()
                hypothesis.hypothesis.class_id = class_name
                hypothesis.hypothesis.score = confidence
                detection.results.append(hypothesis)
                
                detections_array_msg.detections.append(detection)

                color = (0, 255, 0)
                cv2.rectangle(output_image, (x1, y1), (x2, y2), color, 2)
                label = f'{class_name} {confidence:.2f}'
                cv2.putText(output_image, label, (x1, y1 - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        try:
            self.image_publisher.publish(self.bridge.cv2_to_imgmsg(output_image, 'bgr8'))
        except Exception as e:
            self.get_logger().error(f'Error converting and publishing output image: {e}')

        self.detection_publisher.publish(detections_array_msg)


def main(args=None):
    rclpy.init(args=args)
    yolo_detector = YOLODetector()
    rclpy.spin(yolo_detector)
    yolo_detector.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
**진행 상황:** `yolo_detector_node.py` 파일 성공적으로 생성.

### 3.4. 패키지 설정 파일 수정

`strawberry_yolo_perception` 패키지가 올바르게 동작하도록 `setup.py`와 `package.xml` 파일을 수정했습니다.

1.  **`setup.py` 수정:** `entry_points`에 `yolo_detector_node`를 추가하여 `ros2 run` 명령으로 실행 가능하도록 설정.
    ```python
    # ~/strawberry_robot_ws/src/strawberry_yolo_perception/setup.py
    # ... (생략) ...
        entry_points={
            'console_scripts': [
                'yolo_detector_node = strawberry_yolo_perception.yolo_detector_node:main',
            ],
        },
    )
    ```
2.  **`package.xml` 수정:** `ultralytics` 및 `vision_msgs` 의존성 추가.
    ```xml
    <!-- ~/strawberry_robot_ws/src/strawberry_yolo_perception/package.xml -->
    <!-- ... (생략) ... -->
      <depend>sensor_msgs</depend>
      <depend>vision_msgs</depend>
      <exec_depend>ultralytics</exec_depend>
    <!-- ... (생략) ... -->
    ```
**진행 상황:** `setup.py` 및 `package.xml` 파일 성공적으로 수정.

### 3.5. 패키지 빌드 및 테스트

수정된 노드 및 설정 파일을 적용하고 기능을 테스트했습니다.

1.  **`strawberry_yolo_perception` 패키지 빌드:**
    ```bash
    source /opt/ros/humble/setup.bash
    source ~/strawberry_robot_ws/install/setup.bash
    cd ~/strawberry_robot_ws
    colcon build --packages-select strawberry_yolo_perception
    ```
    **발생한 문제:**
    *   `Package 'strawberry_yolo_perception' not found` 오류: `colcon build` 후 `AMENT_PREFIX_PATH` 환경 변수에 새로 빌드된 패키지 경로가 포함되지 않아 발생.
    *   NumPy 버전 불일치 오류 (`A module that was compiled using NumPy 1.x cannot be run in NumPy 2.2.6`): `cv_bridge`와 `ultralytics`의 내부 모듈이 NumPy 1.x로 컴파일되었으나, 시스템에 NumPy 2.2.6이 설치되어 발생.
    *   `cv_bridge` 오류 (`AttributeError: _ARRAY_API not found`): NumPy 버전 불일치로 인해 `cv_bridge`가 예상하는 API와 현재 NumPy API가 달라 발생.
    *   `vision_msgs` 모듈을 찾을 수 없음 (`ModuleNotFoundError: No module named 'vision_msgs'`): `vision_msgs` ROS2 패키지가 시스템에 설치되지 않아 발생.
    *   `AttributeError: 'Pose2D' object has no attribute 'x'` 오류: `vision_msgs/msg/BoundingBox2D` 메시지의 `center` 필드가 `vision_msgs/Pose2D` 타입이며, `x`와 `y`에 직접 접근하는 것이 아니라 `center.position.x`로 접근해야 하는데 잘못 사용.

    **해결 과정:**
    *   **작업 공간 전체 재빌드:** `build` 및 `install` 디렉토리를 제거하고 전체 작업 공간을 재빌드하여 `setup.bash` 파일이 모든 패키지를 올바르게 포함하도록 강제.
    *   **NumPy 버전 다운그레이드:** `pip install numpy==1.26.4` 명령으로 NumPy를 1.x 버전으로 다운그레이드.
    *   **`vision_msgs` 설치:** `sudo apt-get install -y ros-humble-vision-msgs` 명령으로 `vision_msgs` ROS2 패키지 설치.
    *   **`yolo_detector_node.py` 수정:** `bbox.center.x`를 `bbox.center.position.x`로, `bbox.center.y`를 `bbox.center.position.y`로 수정하고, `vision_msgs/Pose2D`, `vision_msgs/Point2D`를 임포트.
    *   **`strawberry_yolo_perception` 패키지 재빌드:** 위 변경 사항들을 적용하기 위해 패키지 재빌드.

    **진행 상황:** 모든 문제 해결 후 `strawberry_yolo_perception` 패키지 성공적으로 빌드.

2.  **노드 실행 및 시각화 시도:**
    *   **RealSense 노드 실행 (낮은 해상도 및 15FPS):**
        ```bash
        source /opt/ros/humble/setup.bash
        source ~/strawberry_robot_ws/install/setup.bash
        ros2 launch realsense2_camera rs_launch.py enable_color:=true rgb_camera.color_profile:="640,480,15" rgb_camera.color_format:=RGB8 depth_module.color_profile:="640,480,15" depth_module.color_format:=RGB8 device_type:=d405 log_level:=debug
        ```
    *   **`yolo_detector_node` 실행:**
        ```bash
        source /opt/ros/humble/setup.bash
        source ~/strawberry_robot_ws/install/setup.bash
        ros2 run strawberry_yolo_perception yolo_detector_node
        ```
    *   **`rqt_image_view`로 결과 확인:**
        ```bash
        source /opt/ros/humble/setup.bash
        source ~/strawberry_robot_ws/install/setup.bash
        /opt/ros/humble/lib/rqt_image_view/rqt_image_view /strawberry_yolo_perception/output_image
        ```
    **최종 확인:** `rqt_image_view`를 통해 YOLOv8이 감지한 객체에 바운딩 박스와 라벨이 그려진 영상이 성공적으로 보이는 것을 확인했습니다. 다만, CPU 환경에서는 처리 속도가 느리고, COCO 데이터셋으로 사전 학습된 모델이므로 딸기 외의 다양한 객체에 박스가 그려지는 것을 확인했습니다.

## 4. 로봇 소프트웨어 개발 개요

### 4.1. ROS2 노드 구성 (예시)

*   **`realsense_node`:** RealSense 카메라 데이터를 발행 (이미 `realsense-ros` 래퍼가 제공).
*   **`uwb_node`:** UWB 모듈로부터 거리 또는 위치 데이터를 수신하여 ROS2 토픽으로 발행.
*   **`localization_node`:** RealSense의 시각 정보(Visual Odometry)와 UWB의 거리/위치 데이터를 융합하여 로봇의 정확한 위치를 추정 (Extended Kalman Filter, Particle Filter 등 활용).
*   **`navigation_node`:** 추정된 위치와 목표 지점을 기반으로 로봇의 경로를 계획하고 이동 명령을 발행.
*   **`perception_node`:** RealSense의 깊이 및 컬러 이미지를 사용하여 딸기 감지, 장애물 회피 등 환경 인식을 수행. (현재 `strawberry_detector` 노드 및 `yolo_detector_node` 개발 중)
*   **`motor_control_node`:** `navigation_node`로부터 받은 이동 명령을 로봇의 모터 드라이버에 전달하여 실제 움직임을 제어.

### 4.2. 개발 워크플로우

1.  **개별 센서 테스트:** RealSense 및 UWB가 각각 독립적으로 ROS2에서 잘 작동하는지 확인합니다.
2.  **데이터 융합:** `localization_node`를 개발하여 RealSense와 UWB 데이터를 통합합니다.
3.  **매핑 및 내비게이션:** SLAM (Simultaneous Localization and Mapping) 기술을 사용하여 환경 지도를 구축하고, 이 지도를 기반으로 자율 내비게이션을 구현합니다.
4.  **딸기 인식 및 수확:** RealSense 데이터를 활용하여 딸기를 인식하고, 로봇 팔 또는 수확 메커니즘을 제어하는 노드를 개발합니다.

## 5. 추가 고려사항

*   **로봇 하드웨어:** 로봇 플랫폼, 모터, 배터리, 제어 보드(예: Raspberry Pi, Jetson Nano) 등을 명확히 정의해야 합니다.
*   **전원 관리:** 모든 센서와 제어 보드에 안정적인 전원 공급이 중요합니다.
*   **안전:** 로봇이 안전하게 작동하도록 비상 정지 기능 및 충돌 방지 로직을 구현해야 합니다.
*   **데이터 로깅:** 개발 및 디버깅을 위해 ROS2 `rosbag`를 사용하여 센서 데이터를 기록하고 재생하는 것이 유용합니다.

## 6. 개발 환경 설정 팁

### 6.1. ROS2 환경 자동 소싱

새로운 터미널을 열 때마다 ROS2 환경을 수동으로 소싱하는 불편함을 해결하기 위해 `~/.bashrc` 파일에 다음 내용을 추가하여 자동 소싱을 설정할 수 있습니다.

1.  **`~/.bashrc` 파일 열기:**
    ```bash
    gedit ~/.bashrc
    # 또는 nano ~/.bashrc
    ```
2.  **파일 끝에 다음 두 줄 추가:**
    ```bash
    source /opt/ros/humble/setup.bash
    source /home/heo7743/strawberry_robot_ws/install/setup.bash
    ```
3.  **변경 사항 적용:**
    ```bash
    source ~/.bashrc
    ```
    이렇게 설정하면 앞으로 새로운 터미널을 열 때마다 자동으로 ROS2 환경이 소싱되어 `ros2` 명령어를 바로 사용할 수 있습니다.

### 6.2. 터미널 명령어 복사/붙여넣기

`source` 명령은 현재 쉘의 환경을 변경하므로, 일반적으로 한 줄씩 실행하는 것이 가장 안전합니다. 하지만 `source` 명령과 다른 `ros2` 명령을 함께 실행할 때는 다음과 같이 `&&`로 연결하여 한 줄에 실행할 수 있습니다.

```bash
source /opt/ros/humble/setup.bash && source /home/heo7743/strawberry_robot_ws/install/setup.bash && ros2 run strawberry_yolo_perception yolo_detector_node
```

## 7. 영상 인식 노드 비교 및 향후 계획

현재 두 가지 영상 인식 노드(`strawberry_detector` - OpenCV 기반, `yolo_detector_node` - YOLOv8 기반)가 모두 성공적으로 작동하는 것을 확인했습니다. 각 노드의 특성과 향후 개발 방향은 다음과 같습니다.

### 7.1. OpenCV 기반 딸기 감지 (`strawberry_detector`)

*   **장점:**
    *   **빠른 속도:** 특정 목표(붉은색 딸기)에 최적화된 단순한 색상 기반 알고리즘으로, CPU 환경에서도 매우 빠르게 작동합니다.
    *   **낮은 계산량:** 리소스가 제한적인 임베디드 시스템에 적합합니다.
    *   **직접적인 제어:** 알고리즘의 모든 단계를 직접 제어하고 미세 조정하기 용이합니다.
*   **단점:**
    *   **환경 변화에 취약:** 조명 조건, 배경, 딸기의 익은 정도 등에 따라 감지 성능이 크게 달라질 수 있습니다.
    *   **특정 특징에 한정:** 붉은색이라는 특정 색상에만 반응하므로, 다른 종류의 객체 인식에는 부적합합니다.
*   **향후 계획:**
    *   현재 목표(자율주행 딸기 로봇)에 가장 빠르고 효율적으로 도달할 수 있는 방법이므로, 이 노드를 우선적으로 최적화하고 개선합니다.
    *   감지된 딸기의 위치, 크기, 개수 등을 ROS2 메시지로 발행하도록 노드를 확장합니다.

### 7.2. YOLOv8 기반 객체 감지 (`yolo_detector_node`)

*   **장점:**
    *   **범용성 및 다중 객체 인식:** COCO 데이터셋으로 사전 학습되어 딸기 외에 사람, 컵, 의자 등 80가지 다양한 객체를 동시에 인식할 수 있습니다.
    *   **환경 강인성:** 다양한 조명, 배경, 사물의 자세 변화에도 강인하게 작동합니다.
    *   **높은 정확도:** 복잡한 시나리오에서도 높은 감지 정확도를 제공합니다.
*   **단점:**
    *   **느린 속도 (CPU 환경):** 딥러닝 모델이므로 CPU만으로는 실시간 처리가 어렵고, GPU가 필요합니다.
    *   **높은 계산량:** 리소스 소모가 큽니다.
    *   **범용성으로 인한 불필요한 감지:** 딸기 외의 모든 COCO 클래스 객체를 감지하여 표시하므로, 특정 목표에 집중하기 어렵습니다.
*   **향후 계획:**
    *   **성능 개선:** RealSense 카메라의 출력 해상도/FPS 추가 조정, YOLO 모델 경량화, GPU 사용 고려.
    *   **딸기 전용 미세 조정:** 딸기 이미지로 구성된 커스텀 데이터셋을 구축하고, 이 데이터셋으로 `yolov8n.pt` 모델을 미세 조정하여 'strawberry' 클래스만 정확하게 감지하도록 학습시킵니다. 이것이 YOLO를 딸기 로봇에 효과적으로 활용하기 위한 핵심 단계입니다.
    *   **선택적 사용:** 런치 파일을 통해 필요에 따라 OpenCV 노드 또는 YOLO 노드를 선택적으로 실행하거나, 두 노드의 결과를 융합하여 사용하는 방안을 고려합니다.

## 8. 다음 작업 준비

내일 개발을 이어나가기 위해, 현재까지의 모든 작업 내용을 바탕으로 환경이 잘 설정되었음을 확인했습니다. 다음 작업은 주로 선택한 영상 인식 노드의 기능 개선 및 로봇 시스템 통합에 초점을 맞출 수 있습니다.

---
