from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import threading
import time
import json
from datetime import datetime

from config import config, Config
from services.image_recognition import ImageRecognitionService
from services.monitoring import MonitoringService
from services.kafka_service import KafkaService

# 导入API路由
from api.routes import api_bp

def create_app(config_name='default'):
    """应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # 初始化扩展
    CORS(app)
    socketio = SocketIO(app, cors_allowed_origins="*")
    
    # 注册API蓝图
    app.register_blueprint(api_bp)
    
    # 初始化目录
    Config.init_directories()
    
    # 初始化服务
    image_service = ImageRecognitionService()
    kafka_service = KafkaService()
    monitoring_service = MonitoringService(image_service, kafka_service, socketio)
    
    # 路由定义
    @app.route('/')
    def index():
        """主页"""
        return render_template('index.html')
    
    # API路由已移至 api/routes.py 模块
    
    # WebSocket事件处理
    @socketio.on('connect')
    def handle_connect():
        """客户端连接"""
        print('客户端已连接')
        emit('status', {'message': '连接成功'})
    
    @socketio.on('disconnect')
    def handle_disconnect():
        """客户端断开连接"""
        print('客户端已断开连接')
    
    # 将服务实例绑定到应用
    app.monitoring_service = monitoring_service
    app.kafka_service = kafka_service
    app.image_service = image_service
    app.socketio = socketio
    
    return app, socketio

if __name__ == '__main__':
    app, socketio = create_app('development')
    
    print("启动超市货架智能监测系统...")
    print(f"访问地址: http://{Config.HOST}:{Config.PORT}")
    
    # 启动应用
    socketio.run(app, 
                host=Config.HOST, 
                port=Config.PORT, 
                debug=Config.DEBUG)