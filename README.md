# 超市货架智能监测系统

基于图像识别技术的超市货架智能优化系统，实时监测商品陈列情况，当发现商品摆放不整齐或缺货时，通过Kafka消息系统及时通知工作人员进行整理和补货。

## 功能特性

### 🔍 智能图像识别
- 商品检测与计数
- 空货架区域识别
- 商品陈列整齐度评估
- 支持多种图片格式（PNG, JPG, JPEG, GIF, BMP, WEBP）

### 📊 实时监测
- 多摄像头同时监控
- 可配置监测间隔
- 自动异常检测
- 货架状态实时更新

### 🚨 智能告警
- 缺货告警
- 库存不足提醒
- 陈列不整齐通知
- 摄像头离线检测
- 多级别告警（高/中/低）

### 📱 Web界面
- 实时监测仪表板
- 货架状态可视化
- 告警信息展示
- 图片上传分析
- 响应式设计

### 🔗 消息推送
- Kafka消息队列集成
- 实时告警推送
- 状态更新通知
- WebSocket实时通信

### 🛠️ RESTful API
- 完整的API接口
- 系统状态查询
- 货架管理操作
- 告警信息获取
- 配置管理

## 技术架构

### 后端技术栈
- **Python 3.8+**
- **Flask** - Web框架
- **OpenCV** - 图像处理
- **TensorFlow/PyTorch** - 深度学习
- **Kafka** - 消息队列
- **Flask-SocketIO** - WebSocket通信

### 前端技术栈
- **HTML5/CSS3/JavaScript**
- **Bootstrap 5** - UI框架
- **Socket.IO** - 实时通信
- **Chart.js** - 数据可视化

## 项目结构

```
supermarket-list/
├── app.py                 # 主应用入口
├── config.py             # 配置管理
├── requirements.txt      # 依赖包列表
├── .env                 # 环境变量
├── README.md            # 项目说明
├── api/                 # API接口模块
│   ├── __init__.py
│   └── routes.py        # API路由定义
├── services/            # 核心服务模块
│   ├── __init__.py
│   ├── image_recognition.py  # 图像识别服务
│   ├── monitoring.py         # 监测服务
│   └── kafka_service.py      # Kafka消息服务
├── templates/           # HTML模板
│   └── index.html       # 主页面
├── static/             # 静态资源
│   ├── css/
│   │   └── style.css   # 样式文件
│   └── js/
│       └── app.js      # 前端逻辑
├── uploads/            # 上传文件目录
├── models/             # AI模型文件
└── logs/               # 日志文件
```

## 快速开始

### 环境要求
- Python 3.8 或更高版本
- pip 包管理器
- Kafka 服务器（可选，支持模拟模式）

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd supermarket-list
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **配置环境变量**
   ```bash
   # 复制环境变量模板
   cp .env.example .env
   
   # 编辑 .env 文件，配置相关参数
   ```

4. **启动应用**
   ```bash
   python app.py
   ```

5. **访问系统**
   - 打开浏览器访问：http://localhost:5000
   - API文档：http://localhost:5000/api/health

### 配置说明

#### 环境变量配置 (.env)
```env
# 应用配置
FLASK_DEBUG=True
SECRET_KEY=your-secret-key
HOST=0.0.0.0
PORT=5000

# Kafka配置
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_ALERT_TOPIC=shelf_alerts
KAFKA_STATUS_TOPIC=shelf_status

# 摄像头配置
CAMERA_SOURCES=http://camera1/stream,http://camera2/stream

# 检测参数
DETECTION_THRESHOLD=0.5
TIDINESS_THRESHOLD=0.7
MONITORING_INTERVAL=30

# 文件路径
UPLOAD_FOLDER=uploads
MODEL_FOLDER=models
LOG_FOLDER=logs
```

## API接口文档

### 系统状态
- `GET /api/status` - 获取系统状态
- `GET /api/health` - 健康检查
- `GET /api/config` - 获取配置信息
- `PUT /api/config` - 更新配置

### 货架管理
- `GET /api/shelves` - 获取所有货架状态
- `GET /api/shelves/{shelf_id}` - 获取特定货架详情
- `POST /api/shelves/{shelf_id}/check` - 手动检查货架

### 告警管理
- `GET /api/alerts` - 获取告警列表
- `DELETE /api/alerts/{alert_id}` - 删除告警

### 监测控制
- `POST /api/start_monitoring` - 启动监测
- `POST /api/stop_monitoring` - 停止监测

### 图片分析
- `POST /api/upload_image` - 上传图片进行分析

## 使用指南

### 1. 系统监控
- 访问主页面查看实时监测状态
- 查看货架在线状态和商品数量
- 监控系统告警信息

### 2. 手动检测
- 点击货架卡片上的"手动检测"按钮
- 上传图片进行即时分析
- 查看分析结果和建议

### 3. 告警处理
- 查看告警列表和详细信息
- 根据告警类型采取相应措施
- 处理完成后可删除告警

### 4. 配置管理
- 通过API接口调整检测参数
- 配置监测间隔和阈值
- 管理摄像头源

## 开发指南

### 添加新的检测算法
1. 在 `services/image_recognition.py` 中添加新方法
2. 更新分析流程
3. 测试新算法效果

### 扩展API接口
1. 在 `api/routes.py` 中添加新路由
2. 实现业务逻辑
3. 更新API文档

### 自定义告警规则
1. 修改 `services/monitoring.py` 中的告警逻辑
2. 配置告警阈值
3. 测试告警触发条件

## 故障排除

### 常见问题

1. **Kafka连接失败**
   - 检查Kafka服务是否启动
   - 验证连接配置
   - 系统支持模拟模式运行

2. **摄像头无法连接**
   - 检查摄像头URL是否正确
   - 验证网络连接
   - 查看摄像头权限设置

3. **图像识别准确率低**
   - 调整检测阈值
   - 优化图像质量
   - 更新AI模型

4. **Web界面无法访问**
   - 检查端口是否被占用
   - 验证防火墙设置
   - 查看应用日志

### 日志查看
```bash
# 查看应用日志
tail -f logs/app.log

# 查看错误日志
tail -f logs/error.log
```

## 性能优化

### 系统优化建议
1. **图像处理优化**
   - 调整图像分辨率
   - 使用GPU加速
   - 批量处理图像

2. **监测频率优化**
   - 根据业务需求调整监测间隔
   - 实施智能监测策略
   - 优化资源使用

3. **数据存储优化**
   - 定期清理历史数据
   - 优化数据库查询
   - 实施数据压缩

## 贡献指南

欢迎提交Issue和Pull Request来改进项目！

### 开发流程
1. Fork项目
2. 创建功能分支
3. 提交代码
4. 创建Pull Request

### 代码规范
- 遵循PEP 8编码规范
- 添加适当的注释
- 编写单元测试
- 更新文档

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交Issue
- 发送邮件
- 项目讨论区

---

**注意**: 本系统仅供学习和研究使用，生产环境部署前请进行充分测试。