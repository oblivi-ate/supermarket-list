"""API路由模块 - 处理所有RESTful接口请求"""

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
import logging

# 创建API蓝图
api_bp = Blueprint('api', __name__, url_prefix='/api')

# 配置日志
logger = logging.getLogger(__name__)

# 允许的图片文件扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_services():
    """获取服务实例"""
    from flask import current_app
    return current_app.image_service, current_app.monitoring_service, current_app.kafka_service

@api_bp.route('/status', methods=['GET'])
def get_system_status():
    """获取系统状态"""
    try:
        _, monitoring_service, kafka_service = get_services()
        
        # 获取系统状态信息
        status = {
            'timestamp': datetime.now().isoformat(),
            'monitoring_active': monitoring_service.is_monitoring,
            'kafka_connected': kafka_service.test_connection(),
            'total_shelves': len(monitoring_service.shelves_status),
            'online_shelves': sum(1 for shelf in monitoring_service.shelves_status.values() 
                                if shelf.get('is_online', False)),
            'recent_alerts_count': len(monitoring_service.recent_alerts),
            'uptime': monitoring_service.get_uptime() if hasattr(monitoring_service, 'get_uptime') else 0
        }
        
        return jsonify({
            'success': True,
            'data': status
        })
        
    except Exception as e:
        logger.error(f"获取系统状态失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取系统状态失败: {str(e)}'
        }), 500

@api_bp.route('/shelves', methods=['GET'])
def get_shelves():
    """获取所有货架状态"""
    try:
        _, monitoring_service, _ = get_services()
        
        # 获取货架数据
        shelves_data = []
        for shelf_id, shelf_info in monitoring_service.shelves_status.items():
            shelf_data = {
                'id': shelf_id,
                'status': shelf_info.get('status', 'unknown'),
                'is_online': shelf_info.get('is_online', False),
                'product_count': shelf_info.get('product_count', 0),
                'last_check': shelf_info.get('last_check'),
                'tidiness_score': shelf_info.get('tidiness_score', 0.0),
                'empty_ratio': shelf_info.get('empty_ratio', 0.0),
                'camera_url': shelf_info.get('camera_url', ''),
                'alerts_count': len([alert for alert in monitoring_service.recent_alerts 
                                   if alert.get('shelf_id') == shelf_id])
            }
            shelves_data.append(shelf_data)
        
        # 按货架ID排序
        shelves_data.sort(key=lambda x: x['id'])
        
        return jsonify({
            'success': True,
            'shelves': shelves_data,
            'total_count': len(shelves_data),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"获取货架数据失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取货架数据失败: {str(e)}'
        }), 500

@api_bp.route('/shelves/<shelf_id>', methods=['GET'])
def get_shelf_detail(shelf_id):
    """获取特定货架详细信息"""
    try:
        _, monitoring_service, _ = get_services()
        
        if shelf_id not in monitoring_service.shelf_status:
            return jsonify({
                'success': False,
                'message': f'货架 {shelf_id} 不存在'
            }), 404
        
        shelf_info = monitoring_service.shelf_status[shelf_id]
        
        # 获取该货架的相关告警
        shelf_alerts = [alert for alert in monitoring_service.recent_alerts 
                       if alert.get('shelf_id') == shelf_id]
        
        shelf_detail = {
            'id': shelf_id,
            'status': shelf_info.get('status', 'unknown'),
            'is_online': shelf_info.get('is_online', False),
            'product_count': shelf_info.get('product_count', 0),
            'last_check': shelf_info.get('last_check'),
            'tidiness_score': shelf_info.get('tidiness_score', 0.0),
            'empty_ratio': shelf_info.get('empty_ratio', 0.0),
            'camera_url': shelf_info.get('camera_url', ''),
            'recent_alerts': shelf_alerts[-10:],  # 最近10条告警
            'check_history': shelf_info.get('check_history', [])[-20:]  # 最近20次检查记录
        }
        
        return jsonify({
            'success': True,
            'shelf': shelf_detail
        })
        
    except Exception as e:
        logger.error(f"获取货架详情失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取货架详情失败: {str(e)}'
        }), 500

@api_bp.route('/shelves/<shelf_id>/check', methods=['POST'])
def manual_check_shelf(shelf_id):
    """手动检查特定货架"""
    try:
        _, monitoring_service, _ = get_services()
        
        if shelf_id not in monitoring_service.shelf_status:
            return jsonify({
                'success': False,
                'message': f'货架 {shelf_id} 不存在'
            }), 404
        
        # 执行手动检查
        result = monitoring_service.check_shelf(shelf_id)
        
        return jsonify({
            'success': True,
            'message': f'货架 {shelf_id} 检查完成',
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"手动检查货架失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'手动检查失败: {str(e)}'
        }), 500

@api_bp.route('/alerts', methods=['GET'])
def get_alerts():
    """获取告警信息"""
    try:
        _, monitoring_service, _ = get_services()
        
        # 获取查询参数
        limit = request.args.get('limit', 50, type=int)
        severity = request.args.get('severity')  # high, medium, low
        shelf_id = request.args.get('shelf_id')
        
        # 过滤告警
        alerts = list(monitoring_service.recent_alerts)
        
        if severity:
            alerts = [alert for alert in alerts if alert.get('severity') == severity]
        
        if shelf_id:
            alerts = [alert for alert in alerts if alert.get('shelf_id') == shelf_id]
        
        # 限制数量
        alerts = alerts[:limit]
        
        # 统计信息
        stats = {
            'total': len(monitoring_service.recent_alerts),
            'high': len([a for a in monitoring_service.recent_alerts if a.get('severity') == 'high']),
            'medium': len([a for a in monitoring_service.recent_alerts if a.get('severity') == 'medium']),
            'low': len([a for a in monitoring_service.recent_alerts if a.get('severity') == 'low'])
        }
        
        return jsonify({
            'success': True,
            'alerts': alerts,
            'stats': stats,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"获取告警信息失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取告警信息失败: {str(e)}'
        }), 500

@api_bp.route('/alerts/<alert_id>', methods=['DELETE'])
def dismiss_alert(alert_id):
    """删除/忽略告警"""
    try:
        _, monitoring_service, _ = get_services()
        
        # 查找并删除告警
        original_count = len(monitoring_service.recent_alerts)
        monitoring_service.recent_alerts = [
            alert for alert in monitoring_service.recent_alerts 
            if alert.get('id') != alert_id
        ]
        
        if len(monitoring_service.recent_alerts) == original_count:
            return jsonify({
                'success': False,
                'message': f'告警 {alert_id} 不存在'
            }), 404
        
        return jsonify({
            'success': True,
            'message': '告警已删除'
        })
        
    except Exception as e:
        logger.error(f"删除告警失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'删除告警失败: {str(e)}'
        }), 500

@api_bp.route('/start_monitoring', methods=['POST'])
def start_monitoring():
    """启动监测服务"""
    try:
        _, monitoring_service, _ = get_services()
        
        if monitoring_service.is_monitoring:
            return jsonify({
                'success': False,
                'message': '监测服务已在运行中'
            })
        
        # 启动监测
        success = monitoring_service.start()
        
        if success:
            logger.info("监测服务已启动")
            return jsonify({
                'success': True,
                'message': '监测服务已启动',
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'message': '启动监测服务失败'
            }), 500
        
    except Exception as e:
        logger.error(f"启动监测服务失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'启动失败: {str(e)}'
        }), 500

@api_bp.route('/stop_monitoring', methods=['POST'])
def stop_monitoring():
    """停止监测服务"""
    try:
        _, monitoring_service, _ = get_services()
        
        if not monitoring_service.is_monitoring:
            return jsonify({
                'success': False,
                'message': '监测服务未在运行'
            })
        
        # 停止监测
        monitoring_service.stop()
        
        logger.info("监测服务已停止")
        return jsonify({
            'success': True,
            'message': '监测服务已停止',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"停止监测服务失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'停止失败: {str(e)}'
        }), 500

@api_bp.route('/upload_image', methods=['POST'])
def upload_and_analyze_image():
    """上传并分析图片"""
    try:
        # 检查是否有文件上传
        if 'image' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有上传文件'
            }), 400
        
        file = request.files['image']
        
        # 检查文件名
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
        
        # 检查文件类型
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'message': '不支持的文件类型，请上传图片文件'
            }), 400
        
        # 保存文件
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        
        upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)
        
        # 分析图片
        image_service, _, _ = get_services()
        analysis_result = image_service.analyze_shelf_image(filepath)
        
        # 清理临时文件（可选）
        # os.remove(filepath)
        
        return jsonify({
            'success': True,
            'message': '图片分析完成',
            'result': analysis_result,
            'filename': filename,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"图片上传分析失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'分析失败: {str(e)}'
        }), 500

@api_bp.route('/config', methods=['GET'])
def get_config():
    """获取系统配置信息（非敏感信息）"""
    try:
        config_info = {
            'monitoring_interval': current_app.config.get('MONITORING_INTERVAL', 30),
            'detection_threshold': current_app.config.get('DETECTION_THRESHOLD', 0.5),
            'tidiness_threshold': current_app.config.get('TIDINESS_THRESHOLD', 0.7),
            'max_alerts': current_app.config.get('MAX_ALERTS', 100),
            'camera_timeout': current_app.config.get('CAMERA_TIMEOUT', 10),
            'supported_formats': list(ALLOWED_EXTENSIONS),
            'max_file_size': '10MB'
        }
        
        return jsonify({
            'success': True,
            'config': config_info
        })
        
    except Exception as e:
        logger.error(f"获取配置信息失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取配置失败: {str(e)}'
        }), 500

@api_bp.route('/config', methods=['PUT'])
def update_config():
    """更新系统配置"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '没有提供配置数据'
            }), 400
        
        # 可更新的配置项
        updatable_configs = {
            'monitoring_interval': int,
            'detection_threshold': float,
            'tidiness_threshold': float,
            'camera_timeout': int
        }
        
        updated_configs = {}
        
        for key, value_type in updatable_configs.items():
            if key in data:
                try:
                    # 类型转换和验证
                    new_value = value_type(data[key])
                    
                    # 范围验证
                    if key in ['detection_threshold', 'tidiness_threshold']:
                        if not 0 <= new_value <= 1:
                            raise ValueError(f"{key} 必须在0-1之间")
                    elif key in ['monitoring_interval', 'camera_timeout']:
                        if new_value <= 0:
                            raise ValueError(f"{key} 必须大于0")
                    
                    current_app.config[key.upper()] = new_value
                    updated_configs[key] = new_value
                    
                except (ValueError, TypeError) as e:
                    return jsonify({
                        'success': False,
                        'message': f'配置项 {key} 值无效: {str(e)}'
                    }), 400
        
        if not updated_configs:
            return jsonify({
                'success': False,
                'message': '没有有效的配置更新'
            }), 400
        
        logger.info(f"配置已更新: {updated_configs}")
        
        return jsonify({
            'success': True,
            'message': '配置更新成功',
            'updated_configs': updated_configs
        })
        
    except Exception as e:
        logger.error(f"更新配置失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'更新配置失败: {str(e)}'
        }), 500

@api_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    try:
        image_service, monitoring_service, kafka_service = get_services()
        
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'image_recognition': 'ok' if image_service else 'error',
                'monitoring': 'ok' if monitoring_service else 'error',
                'kafka': 'ok' if kafka_service.test_connection() else 'warning'
            },
            'version': '1.0.0'
        }
        
        # 检查是否有服务异常
        if 'error' in health_status['services'].values():
            health_status['status'] = 'unhealthy'
            return jsonify(health_status), 503
        elif 'warning' in health_status['services'].values():
            health_status['status'] = 'degraded'
        
        return jsonify(health_status)
        
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 503

@api_bp.errorhandler(404)
def api_not_found(error):
    """API 404错误处理"""
    return jsonify({
        'success': False,
        'message': 'API接口不存在',
        'error': 'Not Found'
    }), 404

@api_bp.errorhandler(405)
def method_not_allowed(error):
    """方法不允许错误处理"""
    return jsonify({
        'success': False,
        'message': 'HTTP方法不允许',
        'error': 'Method Not Allowed'
    }), 405

@api_bp.errorhandler(500)
def internal_server_error(error):
    """内部服务器错误处理"""
    logger.error(f"API内部错误: {str(error)}")
    return jsonify({
        'success': False,
        'message': '内部服务器错误',
        'error': 'Internal Server Error'
    }), 500