import threading
import time
import cv2
import requests
from datetime import datetime, timedelta
from collections import deque
import json
from config import Config

class MonitoringService:
    """监测服务类"""
    
    def __init__(self, image_service, kafka_service, socketio=None):
        self.image_service = image_service
        self.kafka_service = kafka_service
        self.socketio = socketio
        
        # 监测状态
        self.is_monitoring = False
        self.monitoring_thread = None
        
        # 货架状态存储
        self.shelves_status = {}
        self.recent_alerts = deque(maxlen=100)  # 最近100条告警
        
        # 监测配置
        self.monitoring_interval = Config.MONITORING_INTERVAL
        self.camera_sources = Config.CAMERA_SOURCES
        
        # 初始化货架状态
        self._init_shelves_status()
    
    def _init_shelves_status(self):
        """初始化货架状态"""
        for shelf_id in self.camera_sources.keys():
            self.shelves_status[shelf_id] = {
                'id': shelf_id,
                'status': 'unknown',
                'last_check': None,
                'product_count': 0,
                'empty_ratio': 0.0,
                'tidiness_score': 0.0,
                'alerts': [],
                'camera_url': self.camera_sources[shelf_id],
                'is_online': False
            }
    
    def start(self):
        """启动监测服务"""
        if self.is_monitoring:
            print("监测服务已在运行中")
            return False
        
        print("启动货架监测服务...")
        self.is_monitoring = True
        
        # 启动监测线程
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        # 启动Kafka消息监听
        self.kafka_service.start_message_listener(self._handle_kafka_message)
        
        print("监测服务启动成功")
        return True
    
    def stop(self):
        """停止监测服务"""
        print("停止货架监测服务...")
        self.is_monitoring = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        print("监测服务已停止")
    
    def is_running(self):
        """检查监测服务是否运行中"""
        return self.is_monitoring
    
    def _monitoring_loop(self):
        """监测主循环"""
        print(f"开始监测循环，间隔: {self.monitoring_interval}秒")
        
        while self.is_monitoring:
            try:
                # 检测所有货架
                for shelf_id in self.camera_sources.keys():
                    if not self.is_monitoring:
                        break
                    
                    self._check_shelf(shelf_id)
                
                # 等待下一次检测
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                print(f"监测循环出错: {e}")
                time.sleep(5)  # 出错后短暂等待
    
    def _check_shelf(self, shelf_id):
        """检测单个货架"""
        try:
            shelf_status = self.shelves_status[shelf_id]
            camera_url = shelf_status['camera_url']
            
            print(f"检测货架 {shelf_id}...")
            
            # 获取摄像头图像
            frame = self._capture_frame(camera_url)
            
            if frame is None:
                # 摄像头离线
                shelf_status['is_online'] = False
                shelf_status['status'] = 'offline'
                self._send_camera_offline_alert(shelf_id)
                return
            
            shelf_status['is_online'] = True
            
            # 处理图像
            analysis_result = self.image_service.process_camera_frame(frame)
            
            if 'error' in analysis_result:
                print(f"货架 {shelf_id} 图像分析失败: {analysis_result['error']}")
                return
            
            # 更新货架状态
            self._update_shelf_status(shelf_id, analysis_result)
            
            # 检查是否需要发送告警
            self._check_and_send_alerts(shelf_id)
            
            # 通过WebSocket发送实时更新
            self._send_realtime_update(shelf_id)
            
        except Exception as e:
            print(f"检测货架 {shelf_id} 时出错: {e}")
    
    def _capture_frame(self, camera_url):
        """从摄像头捕获帧"""
        try:
            # 如果是HTTP流
            if camera_url.startswith('http'):
                response = requests.get(camera_url, timeout=10, stream=True)
                if response.status_code == 200:
                    # 这里简化处理，实际应该解析MJPEG流
                    # 返回模拟帧
                    return self._create_mock_frame()
                else:
                    return None
            
            # 如果是本地摄像头
            elif camera_url.isdigit():
                cap = cv2.VideoCapture(int(camera_url))
                ret, frame = cap.read()
                cap.release()
                return frame if ret else None
            
            # 如果是文件路径
            else:
                return cv2.imread(camera_url)
                
        except Exception as e:
            print(f"捕获摄像头帧失败: {e}")
            return None
    
    def _create_mock_frame(self):
        """创建模拟帧（用于演示）"""
        import numpy as np
        
        # 创建一个模拟的货架图像
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # 添加一些矩形模拟商品
        for i in range(5):
            x = np.random.randint(50, 500)
            y = np.random.randint(50, 400)
            w = np.random.randint(30, 80)
            h = np.random.randint(40, 100)
            color = (np.random.randint(0, 255), np.random.randint(0, 255), np.random.randint(0, 255))
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, -1)
        
        return frame
    
    def _update_shelf_status(self, shelf_id, analysis_result):
        """更新货架状态"""
        shelf_status = self.shelves_status[shelf_id]
        
        # 更新基本信息
        shelf_status['last_check'] = datetime.now().isoformat()
        shelf_status['product_count'] = analysis_result.get('product_count', 0)
        
        # 根据商品数量判断状态
        if shelf_status['product_count'] == 0:
            shelf_status['status'] = 'empty'
        elif shelf_status['product_count'] < 3:
            shelf_status['status'] = 'low_stock'
        else:
            shelf_status['status'] = 'normal'
        
        # 发送状态更新到Kafka
        self.kafka_service.send_status_update({
            'shelf_id': shelf_id,
            'status': shelf_status['status'],
            'product_count': shelf_status['product_count'],
            'timestamp': shelf_status['last_check']
        }, shelf_id)
    
    def _check_and_send_alerts(self, shelf_id):
        """检查并发送告警"""
        shelf_status = self.shelves_status[shelf_id]
        current_time = datetime.now()
        
        # 检查是否需要发送告警
        alerts_to_send = []
        
        # 缺货告警
        if shelf_status['status'] == 'empty':
            alerts_to_send.append({
                'type': 'empty_shelf',
                'message': f'货架 {shelf_id} 已空，需要立即补货',
                'severity': 'high'
            })
        
        # 库存不足告警
        elif shelf_status['status'] == 'low_stock':
            alerts_to_send.append({
                'type': 'low_stock',
                'message': f'货架 {shelf_id} 库存不足，仅剩 {shelf_status["product_count"]} 个商品',
                'severity': 'medium'
            })
        
        # 发送告警
        for alert in alerts_to_send:
            # 检查是否是重复告警（避免频繁发送）
            if not self._is_duplicate_alert(shelf_id, alert['type']):
                self._send_alert(shelf_id, alert)
    
    def _is_duplicate_alert(self, shelf_id, alert_type, time_window_minutes=30):
        """检查是否是重复告警"""
        cutoff_time = datetime.now() - timedelta(minutes=time_window_minutes)
        
        for alert in self.recent_alerts:
            if (alert['shelf_id'] == shelf_id and 
                alert['type'] == alert_type and 
                datetime.fromisoformat(alert['timestamp']) > cutoff_time):
                return True
        
        return False
    
    def _send_alert(self, shelf_id, alert_data):
        """发送告警"""
        # 添加时间戳和货架ID
        alert_data['shelf_id'] = shelf_id
        alert_data['timestamp'] = datetime.now().isoformat()
        
        # 发送到Kafka
        success = self.kafka_service.send_shelf_alert(
            shelf_id=shelf_id,
            alert_type=alert_data['type'],
            message=alert_data['message'],
            severity=alert_data['severity']
        )
        
        if success:
            # 添加到最近告警列表
            self.recent_alerts.append(alert_data)
            
            # 更新货架状态中的告警
            shelf_status = self.shelves_status[shelf_id]
            shelf_status['alerts'].append(alert_data)
            
            # 只保留最近10条告警
            shelf_status['alerts'] = shelf_status['alerts'][-10:]
            
            print(f"告警已发送: {alert_data['message']}")
    
    def _send_camera_offline_alert(self, shelf_id):
        """发送摄像头离线告警"""
        alert_data = {
            'type': 'camera_offline',
            'message': f'货架 {shelf_id} 摄像头离线，无法监测',
            'severity': 'high'
        }
        
        if not self._is_duplicate_alert(shelf_id, 'camera_offline', 60):  # 1小时内不重复发送
            self._send_alert(shelf_id, alert_data)
    
    def _send_realtime_update(self, shelf_id):
        """发送实时更新到前端"""
        if self.socketio:
            shelf_status = self.shelves_status[shelf_id]
            self.socketio.emit('shelf_update', {
                'shelf_id': shelf_id,
                'status': shelf_status['status'],
                'product_count': shelf_status['product_count'],
                'last_check': shelf_status['last_check'],
                'is_online': shelf_status['is_online']
            })
    
    def _handle_kafka_message(self, message):
        """处理Kafka消息"""
        try:
            print(f"收到Kafka消息: Topic={message['topic']}, Value={message['value']}")
            
            # 这里可以处理来自其他系统的消息
            # 例如：手动确认告警、更新货架信息等
            
        except Exception as e:
            print(f"处理Kafka消息时出错: {e}")
    
    def get_shelves_status(self):
        """获取所有货架状态"""
        return {
            'shelves': list(self.shelves_status.values()),
            'total_shelves': len(self.shelves_status),
            'online_shelves': sum(1 for shelf in self.shelves_status.values() if shelf['is_online']),
            'last_updated': datetime.now().isoformat()
        }
    
    def get_recent_alerts(self, limit=20):
        """获取最近的告警"""
        alerts = list(self.recent_alerts)[-limit:]
        alerts.reverse()  # 最新的在前面
        
        return {
            'alerts': alerts,
            'total_count': len(self.recent_alerts),
            'last_updated': datetime.now().isoformat()
        }
    
    def get_shelf_status(self, shelf_id):
        """获取单个货架状态"""
        return self.shelves_status.get(shelf_id)
    
    def manual_check_shelf(self, shelf_id):
        """手动检测货架"""
        if shelf_id in self.shelves_status:
            self._check_shelf(shelf_id)
            return True
        return False