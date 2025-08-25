import cv2
import numpy as np
from PIL import Image
import torch
import torchvision.transforms as transforms
from datetime import datetime
import os
import json
from config import Config

class ImageRecognitionService:
    """图像识别服务类"""
    
    def __init__(self):
        self.confidence_threshold = Config.DETECTION_CONFIDENCE_THRESHOLD
        self.empty_threshold = Config.EMPTY_SHELF_THRESHOLD
        self.messy_threshold = Config.MESSY_SHELF_THRESHOLD
        
        # 初始化模型（这里使用OpenCV的预训练模型作为示例）
        self.net = None
        self.classes = []
        self._load_model()
        
    def _load_model(self):
        """加载预训练模型"""
        try:
            # 这里可以加载YOLO或其他目标检测模型
            # 为了演示，我们使用OpenCV的DNN模块
            model_path = os.path.join(Config.MODEL_PATH, 'yolo')
            if not os.path.exists(model_path):
                print("警告: 模型文件不存在，使用基础图像处理方法")
                return
                
            # 加载YOLO模型（需要下载相应的权重文件）
            # self.net = cv2.dnn.readNet('yolo.weights', 'yolo.cfg')
            # with open('coco.names', 'r') as f:
            #     self.classes = [line.strip() for line in f.readlines()]
            
        except Exception as e:
            print(f"模型加载失败: {e}")
            print("将使用基础图像处理方法")
    
    def analyze_shelf_image(self, image_path):
        """分析货架图片"""
        try:
            # 读取图片
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError("无法读取图片文件")
            
            # 获取图片基本信息
            height, width, channels = image.shape
            
            # 执行各种检测
            product_detection = self._detect_products(image)
            empty_areas = self._detect_empty_areas(image)
            tidiness_score = self._calculate_tidiness_score(image)
            
            # 生成分析结果
            result = {
                'timestamp': datetime.now().isoformat(),
                'image_info': {
                    'width': width,
                    'height': height,
                    'channels': channels
                },
                'product_detection': product_detection,
                'empty_areas': empty_areas,
                'tidiness_score': tidiness_score,
                'alerts': self._generate_alerts(product_detection, empty_areas, tidiness_score)
            }
            
            return result
            
        except Exception as e:
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _detect_products(self, image):
        """检测商品"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 使用边缘检测找到商品轮廓
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        products = []
        for i, contour in enumerate(contours):
            # 过滤小的轮廓
            area = cv2.contourArea(contour)
            if area > 1000:  # 最小面积阈值
                x, y, w, h = cv2.boundingRect(contour)
                products.append({
                    'id': i,
                    'bbox': [x, y, w, h],
                    'area': area,
                    'confidence': min(area / 10000, 1.0)  # 简单的置信度计算
                })
        
        return {
            'count': len(products),
            'products': products[:20]  # 限制返回数量
        }
    
    def _detect_empty_areas(self, image):
        """检测空货架区域"""
        # 转换为HSV色彩空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # 定义货架背景色范围（通常是白色或浅色）
        lower_shelf = np.array([0, 0, 200])
        upper_shelf = np.array([180, 30, 255])
        
        # 创建掩码
        mask = cv2.inRange(hsv, lower_shelf, upper_shelf)
        
        # 形态学操作去除噪声
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        # 找到空区域轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        empty_areas = []
        total_empty_area = 0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 5000:  # 最小空区域阈值
                x, y, w, h = cv2.boundingRect(contour)
                empty_areas.append({
                    'bbox': [x, y, w, h],
                    'area': area
                })
                total_empty_area += area
        
        # 计算空货架比例
        total_image_area = image.shape[0] * image.shape[1]
        empty_ratio = total_empty_area / total_image_area
        
        return {
            'empty_areas': empty_areas,
            'total_empty_area': total_empty_area,
            'empty_ratio': empty_ratio,
            'is_critical': empty_ratio > self.empty_threshold
        }
    
    def _calculate_tidiness_score(self, image):
        """计算货架整齐度评分"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 计算图像的方差（衡量整齐度）
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # 检测直线（货架边缘应该有很多直线）
        edges = cv2.Canny(gray, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100, minLineLength=50, maxLineGap=10)
        
        line_count = len(lines) if lines is not None else 0
        
        # 计算整齐度评分（0-1之间）
        # 更多的直线和适中的方差表示更整齐
        tidiness_score = min((line_count / 50) * (1 - min(variance / 10000, 1)), 1.0)
        
        return {
            'score': tidiness_score,
            'variance': variance,
            'line_count': line_count,
            'is_messy': tidiness_score < self.messy_threshold
        }
    
    def _generate_alerts(self, product_detection, empty_areas, tidiness_score):
        """生成告警信息"""
        alerts = []
        
        # 缺货告警
        if empty_areas['is_critical']:
            alerts.append({
                'type': 'empty_shelf',
                'severity': 'high',
                'message': f'检测到大面积缺货，空货架比例: {empty_areas["empty_ratio"]:.2%}',
                'timestamp': datetime.now().isoformat()
            })
        
        # 商品稀少告警
        if product_detection['count'] < 5:
            alerts.append({
                'type': 'low_stock',
                'severity': 'medium',
                'message': f'商品数量较少，仅检测到 {product_detection["count"]} 个商品',
                'timestamp': datetime.now().isoformat()
            })
        
        # 摆放凌乱告警
        if tidiness_score['is_messy']:
            alerts.append({
                'type': 'messy_display',
                'severity': 'medium',
                'message': f'商品摆放凌乱，整齐度评分: {tidiness_score["score"]:.2f}',
                'timestamp': datetime.now().isoformat()
            })
        
        return alerts
    
    def process_camera_frame(self, frame):
        """处理摄像头帧"""
        # 这个方法用于实时处理摄像头数据
        try:
            # 快速检测（简化版本）
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 统计大轮廓数量作为商品数量估计
            product_count = sum(1 for contour in contours if cv2.contourArea(contour) > 1000)
            
            return {
                'product_count': product_count,
                'timestamp': datetime.now().isoformat(),
                'frame_processed': True
            }
            
        except Exception as e:
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat(),
                'frame_processed': False
            }