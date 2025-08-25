from kafka import KafkaProducer, KafkaConsumer
import json
import threading
import time
from datetime import datetime
from config import Config

class KafkaService:
    """Kafka消息服务类"""
    
    def __init__(self):
        self.bootstrap_servers = Config.KAFKA_BOOTSTRAP_SERVERS
        self.alert_topic = Config.KAFKA_TOPIC_ALERTS
        self.status_topic = Config.KAFKA_TOPIC_STATUS
        
        self.producer = None
        self.consumer = None
        self.is_connected = False
        
        # 初始化连接
        self._init_producer()
    
    def _init_producer(self):
        """初始化Kafka生产者"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',  # 等待所有副本确认
                retries=3,   # 重试次数
                retry_backoff_ms=1000,  # 重试间隔
                request_timeout_ms=30000,  # 请求超时
                api_version=(0, 10, 1)
            )
            self.is_connected = True
            print(f"Kafka生产者连接成功: {self.bootstrap_servers}")
            
        except Exception as e:
            print(f"Kafka生产者连接失败: {e}")
            print("将使用模拟模式运行")
            self.is_connected = False
    
    def send_alert(self, alert_data, shelf_id=None):
        """发送告警消息"""
        try:
            # 构造告警消息
            message = {
                'type': 'alert',
                'shelf_id': shelf_id,
                'timestamp': datetime.now().isoformat(),
                'data': alert_data
            }
            
            if self.is_connected and self.producer:
                # 发送到Kafka
                future = self.producer.send(
                    self.alert_topic,
                    value=message,
                    key=shelf_id
                )
                
                # 等待发送完成
                record_metadata = future.get(timeout=10)
                
                print(f"告警消息已发送到Kafka: Topic={record_metadata.topic}, Partition={record_metadata.partition}, Offset={record_metadata.offset}")
                return True
                
            else:
                # 模拟模式：打印消息
                print(f"[模拟Kafka] 告警消息: {json.dumps(message, ensure_ascii=False, indent=2)}")
                return True
                
        except Exception as e:
            print(f"发送告警消息失败: {e}")
            return False
    
    def send_status_update(self, status_data, shelf_id=None):
        """发送状态更新消息"""
        try:
            # 构造状态消息
            message = {
                'type': 'status_update',
                'shelf_id': shelf_id,
                'timestamp': datetime.now().isoformat(),
                'data': status_data
            }
            
            if self.is_connected and self.producer:
                # 发送到Kafka
                future = self.producer.send(
                    self.status_topic,
                    value=message,
                    key=shelf_id
                )
                
                # 异步发送，不等待结果
                future.add_callback(self._on_send_success)
                future.add_errback(self._on_send_error)
                return True
                
            else:
                # 模拟模式：打印消息
                print(f"[模拟Kafka] 状态更新: {json.dumps(message, ensure_ascii=False)}")
                return True
                
        except Exception as e:
            print(f"发送状态更新失败: {e}")
            return False
    
    def _on_send_success(self, record_metadata):
        """发送成功回调"""
        print(f"状态消息发送成功: Topic={record_metadata.topic}, Partition={record_metadata.partition}")
    
    def _on_send_error(self, excp):
        """发送失败回调"""
        print(f"状态消息发送失败: {excp}")
    
    def send_shelf_alert(self, shelf_id, alert_type, message, severity='medium'):
        """发送货架告警"""
        alert_data = {
            'alert_type': alert_type,
            'message': message,
            'severity': severity,
            'shelf_id': shelf_id,
            'requires_action': True,
            'suggested_actions': self._get_suggested_actions(alert_type)
        }
        
        return self.send_alert(alert_data, shelf_id)
    
    def _get_suggested_actions(self, alert_type):
        """根据告警类型获取建议操作"""
        actions = {
            'empty_shelf': [
                '检查库存',
                '安排补货',
                '联系供应商'
            ],
            'low_stock': [
                '准备补货',
                '检查销售数据',
                '调整进货计划'
            ],
            'messy_display': [
                '整理商品陈列',
                '检查陈列标准',
                '培训员工'
            ],
            'product_fallen': [
                '重新摆放商品',
                '检查货架稳定性',
                '清理掉落商品'
            ]
        }
        
        return actions.get(alert_type, ['检查货架状态'])
    
    def create_consumer(self, topics=None, group_id='shelf-monitoring-group'):
        """创建Kafka消费者"""
        if not topics:
            topics = [self.alert_topic, self.status_topic]
        
        try:
            if self.is_connected:
                self.consumer = KafkaConsumer(
                    *topics,
                    bootstrap_servers=self.bootstrap_servers,
                    group_id=group_id,
                    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                    key_deserializer=lambda k: k.decode('utf-8') if k else None,
                    auto_offset_reset='latest',
                    enable_auto_commit=True,
                    api_version=(0, 10, 1)
                )
                print(f"Kafka消费者创建成功: Topics={topics}")
                return self.consumer
            else:
                print("Kafka未连接，无法创建消费者")
                return None
                
        except Exception as e:
            print(f"创建Kafka消费者失败: {e}")
            return None
    
    def start_message_listener(self, callback_func):
        """启动消息监听器"""
        def listen():
            consumer = self.create_consumer()
            if not consumer:
                return
            
            print("开始监听Kafka消息...")
            try:
                for message in consumer:
                    try:
                        # 调用回调函数处理消息
                        callback_func({
                            'topic': message.topic,
                            'partition': message.partition,
                            'offset': message.offset,
                            'key': message.key,
                            'value': message.value,
                            'timestamp': message.timestamp
                        })
                    except Exception as e:
                        print(f"处理消息时出错: {e}")
                        
            except Exception as e:
                print(f"消息监听出错: {e}")
            finally:
                if consumer:
                    consumer.close()
        
        # 在后台线程中启动监听
        listener_thread = threading.Thread(target=listen, daemon=True)
        listener_thread.start()
        return listener_thread
    
    def close(self):
        """关闭Kafka连接"""
        try:
            if self.producer:
                self.producer.flush()  # 确保所有消息都发送完成
                self.producer.close()
                print("Kafka生产者已关闭")
            
            if self.consumer:
                self.consumer.close()
                print("Kafka消费者已关闭")
                
        except Exception as e:
            print(f"关闭Kafka连接时出错: {e}")
    
    def test_connection(self):
        """测试Kafka连接"""
        try:
            if self.is_connected and self.producer:
                # 发送测试消息
                test_message = {
                    'type': 'test',
                    'message': 'Kafka连接测试',
                    'timestamp': datetime.now().isoformat()
                }
                
                future = self.producer.send(self.status_topic, value=test_message)
                future.get(timeout=5)
                
                print("Kafka连接测试成功")
                return True
            else:
                print("Kafka未连接")
                return False
                
        except Exception as e:
            print(f"Kafka连接测试失败: {e}")
            return False