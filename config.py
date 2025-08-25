import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """应用配置类"""
    
    # 基础配置
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')
    
    # 服务器配置
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    
    # Kafka配置
    KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    KAFKA_TOPIC_ALERTS = os.getenv('KAFKA_TOPIC_ALERTS', 'shelf-alerts')
    KAFKA_TOPIC_STATUS = os.getenv('KAFKA_TOPIC_STATUS', 'shelf-status')
    
    # 图像识别配置
    CAMERA_SOURCES = {
        'shelf_1': os.getenv('CAMERA_1_URL', 'http://localhost:8080/video'),
        'shelf_2': os.getenv('CAMERA_2_URL', 'http://localhost:8081/video'),
        'shelf_3': os.getenv('CAMERA_3_URL', 'http://localhost:8082/video')
    }
    
    # 检测阈值配置
    DETECTION_CONFIDENCE_THRESHOLD = float(os.getenv('DETECTION_CONFIDENCE_THRESHOLD', '0.7'))
    EMPTY_SHELF_THRESHOLD = float(os.getenv('EMPTY_SHELF_THRESHOLD', '0.3'))
    MESSY_SHELF_THRESHOLD = float(os.getenv('MESSY_SHELF_THRESHOLD', '0.6'))
    
    # 监测间隔（秒）
    MONITORING_INTERVAL = int(os.getenv('MONITORING_INTERVAL', '30'))
    
    # 文件路径配置
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'uploads')
    MODEL_PATH = os.getenv('MODEL_PATH', 'models')
    LOG_PATH = os.getenv('LOG_PATH', 'logs')
    
    # 创建必要的目录
    @staticmethod
    def init_directories():
        """初始化必要的目录"""
        directories = [Config.UPLOAD_FOLDER, Config.MODEL_PATH, Config.LOG_PATH]
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory)

# 开发环境配置
class DevelopmentConfig(Config):
    DEBUG = True
    KAFKA_BOOTSTRAP_SERVERS = 'localhost:9092'

# 生产环境配置
class ProductionConfig(Config):
    DEBUG = False
    
# 配置字典
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}