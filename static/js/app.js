/**
 * 超市货架智能监测系统 - 前端应用逻辑
 */

class ShelfMonitoringApp {
    constructor() {
        this.socket = null;
        this.isMonitoring = false;
        this.shelvesData = {};
        this.alertsData = [];
        this.refreshInterval = null;
        
        this.init();
    }

    /**
     * 初始化应用
     */
    init() {
        this.initWebSocket();
        this.bindEvents();
        this.loadInitialData();
        this.startAutoRefresh();
    }

    /**
     * 初始化WebSocket连接
     */
    initWebSocket() {
        try {
            this.socket = io();
            
            this.socket.on('connect', () => {
                console.log('WebSocket连接成功');
                this.updateConnectionStatus(true);
            });

            this.socket.on('disconnect', () => {
                console.log('WebSocket连接断开');
                this.updateConnectionStatus(false);
            });

            this.socket.on('shelf_update', (data) => {
                this.handleShelfUpdate(data);
            });

            this.socket.on('new_alert', (data) => {
                this.handleNewAlert(data);
            });

            this.socket.on('system_status', (data) => {
                this.handleSystemStatus(data);
            });

        } catch (error) {
            console.error('WebSocket初始化失败:', error);
            this.updateConnectionStatus(false);
        }
    }

    /**
     * 绑定事件监听器
     */
    bindEvents() {
        // 监测控制按钮
        document.getElementById('startBtn')?.addEventListener('click', () => this.startMonitoring());
        document.getElementById('stopBtn')?.addEventListener('click', () => this.stopMonitoring());
        
        // 刷新按钮
        document.querySelector('[onclick="refreshShelves()"]')?.addEventListener('click', () => this.refreshData());
        
        // 图片上传
        document.querySelector('[onclick="uploadAndAnalyze()"]')?.addEventListener('click', () => this.uploadAndAnalyze());
        
        // 文件选择变化
        document.getElementById('imageUpload')?.addEventListener('change', this.handleFileSelect.bind(this));
        
        // 键盘快捷键
        document.addEventListener('keydown', this.handleKeyboardShortcuts.bind(this));
        
        // 页面可见性变化
        document.addEventListener('visibilitychange', this.handleVisibilityChange.bind(this));
    }

    /**
     * 加载初始数据
     */
    async loadInitialData() {
        try {
            await Promise.all([
                this.fetchSystemStatus(),
                this.fetchShelves(),
                this.fetchAlerts()
            ]);
        } catch (error) {
            console.error('加载初始数据失败:', error);
            this.showNotification('数据加载失败，请刷新页面', 'error');
        }
    }

    /**
     * 开始自动刷新
     */
    startAutoRefresh() {
        // 每30秒刷新一次数据
        this.refreshInterval = setInterval(() => {
            if (!document.hidden) {
                this.fetchSystemStatus();
                this.fetchShelves();
                this.fetchAlerts();
            }
        }, 30000);
    }

    /**
     * 停止自动刷新
     */
    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }

    /**
     * 获取系统状态
     */
    async fetchSystemStatus() {
        try {
            const response = await fetch('/api/status');
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            this.isMonitoring = data.monitoring_active;
            this.updateMonitoringButtons();
            
            return data;
        } catch (error) {
            console.error('获取系统状态失败:', error);
            throw error;
        }
    }

    /**
     * 获取货架数据
     */
    async fetchShelves() {
        try {
            const response = await fetch('/api/shelves');
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            this.shelvesData = data;
            this.updateShelvesDisplay();
            this.updateStats();
            
            return data;
        } catch (error) {
            console.error('获取货架数据失败:', error);
            throw error;
        }
    }

    /**
     * 获取告警数据
     */
    async fetchAlerts() {
        try {
            const response = await fetch('/api/alerts');
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            this.alertsData = data.alerts || [];
            this.updateAlertsDisplay();
            
            return data;
        } catch (error) {
            console.error('获取告警数据失败:', error);
            throw error;
        }
    }

    /**
     * 启动监测
     */
    async startMonitoring() {
        try {
            this.showLoading('启动监测中...');
            
            const response = await fetch('/api/start_monitoring', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            
            if (data.success) {
                this.isMonitoring = true;
                this.updateMonitoringButtons();
                this.showNotification('监测已启动', 'success');
            } else {
                throw new Error(data.message || '启动失败');
            }
        } catch (error) {
            console.error('启动监测失败:', error);
            this.showNotification('启动失败: ' + error.message, 'error');
        } finally {
            this.hideLoading();
        }
    }

    /**
     * 停止监测
     */
    async stopMonitoring() {
        try {
            this.showLoading('停止监测中...');
            
            const response = await fetch('/api/stop_monitoring', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            
            if (data.success) {
                this.isMonitoring = false;
                this.updateMonitoringButtons();
                this.showNotification('监测已停止', 'success');
            } else {
                throw new Error(data.message || '停止失败');
            }
        } catch (error) {
            console.error('停止监测失败:', error);
            this.showNotification('停止失败: ' + error.message, 'error');
        } finally {
            this.hideLoading();
        }
    }

    /**
     * 手动检测货架
     */
    async manualCheckShelf(shelfId) {
        try {
            this.showNotification(`正在检测货架 ${shelfId}...`, 'info');
            
            // 模拟检测过程
            await new Promise(resolve => setTimeout(resolve, 2000));
            
            await this.fetchShelves();
            this.showNotification(`货架 ${shelfId} 检测完成`, 'success');
            
        } catch (error) {
            console.error('手动检测失败:', error);
            this.showNotification('检测失败: ' + error.message, 'error');
        }
    }

    /**
     * 上传并分析图片
     */
    async uploadAndAnalyze() {
        const fileInput = document.getElementById('imageUpload');
        const resultDiv = document.getElementById('analysisResult');
        
        if (!fileInput?.files[0]) {
            this.showNotification('请选择图片文件', 'error');
            return;
        }
        
        const formData = new FormData();
        formData.append('image', fileInput.files[0]);
        
        try {
            resultDiv.innerHTML = '<div class="text-center"><div class="loading"></div> 分析中...</div>';
            
            const response = await fetch('/api/upload_image', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) throw new Error('网络请求失败');
            
            const data = await response.json();
            
            if (data.success) {
                this.displayAnalysisResult(data.result);
                this.showNotification('图片分析完成', 'success');
            } else {
                throw new Error(data.message || '分析失败');
            }
        } catch (error) {
            console.error('图片分析失败:', error);
            resultDiv.innerHTML = `<div class="alert alert-danger">分析失败: ${error.message}</div>`;
        }
    }

    /**
     * 显示分析结果
     */
    displayAnalysisResult(result) {
        const resultDiv = document.getElementById('analysisResult');
        
        if (result.error) {
            resultDiv.innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
            return;
        }
        
        const alerts = result.alerts || [];
        const alertsHtml = alerts.map(alert => 
            `<div class="alert alert-${this.getSeverityClass(alert.severity)} alert-sm mb-2">
                <i class="${this.getSeverityIcon(alert.severity)} me-2"></i>
                ${alert.message}
            </div>`
        ).join('');
        
        resultDiv.innerHTML = `
            <div class="analysis-result fade-in">
                <h6 class="mb-3"><i class="fas fa-chart-bar me-2"></i>分析结果</h6>
                <div class="row text-center mb-3">
                    <div class="col-4">
                        <div class="stat-item">
                            <div class="stat-value">${result.product_detection?.count || 0}</div>
                            <div class="stat-label">商品数量</div>
                        </div>
                    </div>
                    <div class="col-4">
                        <div class="stat-item">
                            <div class="stat-value">${((result.empty_areas?.empty_ratio || 0) * 100).toFixed(1)}%</div>
                            <div class="stat-label">空货架比例</div>
                        </div>
                    </div>
                    <div class="col-4">
                        <div class="stat-item">
                            <div class="stat-value">${(result.tidiness_score?.score || 0).toFixed(2)}</div>
                            <div class="stat-label">整齐度评分</div>
                        </div>
                    </div>
                </div>
                ${alertsHtml ? `<div class="alerts-section">${alertsHtml}</div>` : ''}
            </div>
        `;
    }

    /**
     * 更新货架显示
     */
    updateShelvesDisplay() {
        const container = document.getElementById('shelvesContainer');
        if (!container) return;
        
        container.innerHTML = '';
        
        if (!this.shelvesData.shelves || this.shelvesData.shelves.length === 0) {
            container.innerHTML = `
                <div class="col-12 text-center py-5">
                    <i class="fas fa-store fa-3x text-muted mb-3"></i>
                    <h5 class="text-muted">暂无货架数据</h5>
                </div>
            `;
            return;
        }
        
        this.shelvesData.shelves.forEach(shelf => {
            const shelfCard = this.createShelfCard(shelf);
            container.appendChild(shelfCard);
        });
    }

    /**
     * 创建货架卡片
     */
    createShelfCard(shelf) {
        const col = document.createElement('div');
        col.className = 'col-md-6 shelf-card';
        
        const statusClass = this.getStatusClass(shelf.status);
        const statusText = this.getStatusText(shelf.status);
        const statusIcon = this.getStatusIcon(shelf.status);
        
        col.innerHTML = `
            <div class="card card-custom slide-up">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-center mb-3">
                        <h6 class="card-title mb-0">
                            <i class="fas fa-store me-2 text-primary"></i>
                            ${shelf.id}
                        </h6>
                        <span class="shelf-status ${statusClass}">
                            <i class="${statusIcon} me-1"></i>
                            ${statusText}
                        </span>
                    </div>
                    
                    <div class="shelf-image mb-3">
                        <i class="fas fa-camera fa-3x text-muted"></i>
                        <div class="position-absolute top-0 end-0 p-2">
                            <span class="badge ${shelf.is_online ? 'bg-success' : 'bg-danger'}">
                                <i class="fas fa-circle"></i>
                            </span>
                        </div>
                    </div>
                    
                    <div class="row text-center mb-3">
                        <div class="col-4">
                            <div class="stat-item">
                                <div class="stat-value text-primary">${shelf.product_count}</div>
                                <div class="stat-label">商品数量</div>
                            </div>
                        </div>
                        <div class="col-4">
                            <div class="stat-item">
                                <div class="stat-value ${shelf.is_online ? 'text-success' : 'text-danger'}">
                                    <i class="fas fa-circle"></i>
                                </div>
                                <div class="stat-label">${shelf.is_online ? '在线' : '离线'}</div>
                            </div>
                        </div>
                        <div class="col-4">
                            <div class="stat-item">
                                <div class="stat-value text-info">${this.formatTime(shelf.last_check)}</div>
                                <div class="stat-label">最后检测</div>
                            </div>
                        </div>
                    </div>
                    
                    <button class="btn btn-outline-primary btn-sm w-100" 
                            onclick="app.manualCheckShelf('${shelf.id}')">
                        <i class="fas fa-sync-alt me-1"></i>
                        手动检测
                    </button>
                </div>
            </div>
        `;
        
        return col;
    }

    /**
     * 更新告警显示
     */
    updateAlertsDisplay() {
        const container = document.getElementById('alertsContainer');
        const badge = document.getElementById('alertBadge');
        
        if (!container || !badge) return;
        
        badge.textContent = this.alertsData.length;
        container.innerHTML = '';
        
        if (this.alertsData.length === 0) {
            container.innerHTML = `
                <div class="text-center py-4">
                    <i class="fas fa-check-circle fa-3x text-success mb-3"></i>
                    <h6 class="text-muted">暂无告警</h6>
                    <p class="text-muted small">系统运行正常</p>
                </div>
            `;
            return;
        }
        
        this.alertsData.forEach(alert => {
            const alertEl = this.createAlertElement(alert);
            container.appendChild(alertEl);
        });
    }

    /**
     * 创建告警元素
     */
    createAlertElement(alert) {
        const div = document.createElement('div');
        div.className = `alert-item ${alert.severity} p-3 rounded mb-3 fade-in`;
        
        const severityIcon = this.getSeverityIcon(alert.severity);
        const timeAgo = this.getTimeAgo(alert.timestamp);
        
        div.innerHTML = `
            <div class="d-flex justify-content-between align-items-start">
                <div class="flex-grow-1">
                    <div class="fw-bold mb-1">
                        <i class="${severityIcon} me-2"></i>
                        ${alert.message}
                    </div>
                    <div class="d-flex justify-content-between align-items-center">
                        <small class="text-muted">
                            <i class="fas fa-store me-1"></i>货架: ${alert.shelf_id}
                        </small>
                        <small class="text-muted">
                            <i class="fas fa-clock me-1"></i>${timeAgo}
                        </small>
                    </div>
                </div>
                <span class="badge bg-${this.getSeverityClass(alert.severity)} ms-2">
                    ${alert.severity.toUpperCase()}
                </span>
            </div>
        `;
        
        return div;
    }

    /**
     * 更新统计数据
     */
    updateStats() {
        if (!this.shelvesData.shelves) return;
        
        const totalShelves = this.shelvesData.shelves.length;
        const onlineShelves = this.shelvesData.shelves.filter(s => s.is_online).length;
        const normalShelves = this.shelvesData.shelves.filter(s => s.status === 'normal').length;
        const alertCount = this.alertsData.length;
        
        this.updateStatElement('totalShelves', totalShelves);
        this.updateStatElement('onlineShelves', onlineShelves);
        this.updateStatElement('normalShelves', normalShelves);
        this.updateStatElement('alertCount', alertCount);
    }

    /**
     * 更新统计元素
     */
    updateStatElement(elementId, value) {
        const element = document.getElementById(elementId);
        if (element && element.textContent !== value.toString()) {
            element.style.transform = 'scale(1.2)';
            element.textContent = value;
            setTimeout(() => {
                element.style.transform = 'scale(1)';
            }, 200);
        }
    }

    /**
     * 更新连接状态
     */
    updateConnectionStatus(connected) {
        const statusEl = document.getElementById('connectionStatus');
        if (!statusEl) return;
        
        if (connected) {
            statusEl.className = 'alert alert-success alert-sm';
            statusEl.innerHTML = '<i class="fas fa-wifi me-2"></i>已连接';
        } else {
            statusEl.className = 'alert alert-danger alert-sm';
            statusEl.innerHTML = '<i class="fas fa-wifi-slash me-2"></i>连接断开';
        }
    }

    /**
     * 更新监测按钮状态
     */
    updateMonitoringButtons() {
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');
        
        if (!startBtn || !stopBtn) return;
        
        if (this.isMonitoring) {
            startBtn.disabled = true;
            stopBtn.disabled = false;
            startBtn.classList.add('btn-secondary');
            startBtn.classList.remove('btn-success');
            stopBtn.classList.add('btn-danger');
            stopBtn.classList.remove('btn-secondary');
        } else {
            startBtn.disabled = false;
            stopBtn.disabled = true;
            startBtn.classList.add('btn-success');
            startBtn.classList.remove('btn-secondary');
            stopBtn.classList.add('btn-secondary');
            stopBtn.classList.remove('btn-danger');
        }
    }

    /**
     * WebSocket事件处理
     */
    handleShelfUpdate(data) {
        if (this.shelvesData.shelves) {
            const shelf = this.shelvesData.shelves.find(s => s.id === data.shelf_id);
            if (shelf) {
                Object.assign(shelf, data);
                this.updateShelvesDisplay();
                this.updateStats();
            }
        }
    }

    handleNewAlert(alert) {
        this.alertsData.unshift(alert);
        if (this.alertsData.length > 50) {
            this.alertsData = this.alertsData.slice(0, 50);
        }
        this.updateAlertsDisplay();
        this.updateStats();
        
        // 显示新告警通知
        this.showNotification(`新告警: ${alert.message}`, 'warning');
    }

    handleSystemStatus(data) {
        this.isMonitoring = data.monitoring_active;
        this.updateMonitoringButtons();
    }

    /**
     * 事件处理方法
     */
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (file) {
            // 验证文件类型
            if (!file.type.startsWith('image/')) {
                this.showNotification('请选择图片文件', 'error');
                event.target.value = '';
                return;
            }
            
            // 验证文件大小（最大10MB）
            if (file.size > 10 * 1024 * 1024) {
                this.showNotification('图片文件过大，请选择小于10MB的文件', 'error');
                event.target.value = '';
                return;
            }
        }
    }

    handleKeyboardShortcuts(event) {
        // Ctrl+R: 刷新数据
        if (event.ctrlKey && event.key === 'r') {
            event.preventDefault();
            this.refreshData();
        }
        
        // Space: 启动/停止监测
        if (event.code === 'Space' && event.target.tagName !== 'INPUT') {
            event.preventDefault();
            if (this.isMonitoring) {
                this.stopMonitoring();
            } else {
                this.startMonitoring();
            }
        }
    }

    handleVisibilityChange() {
        if (document.hidden) {
            // 页面隐藏时减少刷新频率
            this.stopAutoRefresh();
        } else {
            // 页面显示时恢复正常刷新
            this.startAutoRefresh();
            this.refreshData();
        }
    }

    /**
     * 工具方法
     */
    refreshData() {
        Promise.all([
            this.fetchSystemStatus(),
            this.fetchShelves(),
            this.fetchAlerts()
        ]).then(() => {
            this.showNotification('数据已刷新', 'success');
        }).catch(error => {
            this.showNotification('刷新失败: ' + error.message, 'error');
        });
    }

    showLoading(message = '加载中...') {
        // 实现加载提示
        const loadingEl = document.createElement('div');
        loadingEl.id = 'globalLoading';
        loadingEl.className = 'position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center';
        loadingEl.style.cssText = 'background: rgba(0,0,0,0.5); z-index: 9999;';
        loadingEl.innerHTML = `
            <div class="bg-white p-4 rounded text-center">
                <div class="loading-large mb-3"></div>
                <div>${message}</div>
            </div>
        `;
        document.body.appendChild(loadingEl);
    }

    hideLoading() {
        const loadingEl = document.getElementById('globalLoading');
        if (loadingEl) {
            loadingEl.remove();
        }
    }

    showNotification(message, type = 'info', duration = 3000) {
        const alertClass = {
            'success': 'alert-success',
            'error': 'alert-danger',
            'warning': 'alert-warning',
            'info': 'alert-info'
        }[type] || 'alert-info';
        
        const notification = document.createElement('div');
        notification.className = `alert ${alertClass} notification`;
        notification.innerHTML = `
            <div class="d-flex align-items-center">
                <i class="fas fa-${this.getNotificationIcon(type)} me-2"></i>
                <span>${message}</span>
                <button type="button" class="btn-close ms-auto" onclick="this.parentElement.parentElement.remove()"></button>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, duration);
    }

    getNotificationIcon(type) {
        const icons = {
            'success': 'check-circle',
            'error': 'exclamation-circle',
            'warning': 'exclamation-triangle',
            'info': 'info-circle'
        };
        return icons[type] || 'info-circle';
    }

    getStatusText(status) {
        const statusMap = {
            'normal': '正常',
            'low_stock': '库存不足',
            'empty': '缺货',
            'offline': '离线',
            'unknown': '未知'
        };
        return statusMap[status] || status;
    }

    getStatusClass(status) {
        const classMap = {
            'normal': 'normal',
            'low_stock': 'low-stock',
            'empty': 'empty',
            'offline': 'offline',
            'unknown': 'offline'
        };
        return classMap[status] || 'offline';
    }

    getStatusIcon(status) {
        const iconMap = {
            'normal': 'fas fa-check-circle',
            'low_stock': 'fas fa-exclamation-triangle',
            'empty': 'fas fa-times-circle',
            'offline': 'fas fa-wifi-slash',
            'unknown': 'fas fa-question-circle'
        };
        return iconMap[status] || 'fas fa-question-circle';
    }

    getSeverityIcon(severity) {
        const iconMap = {
            'high': 'fas fa-exclamation-circle',
            'medium': 'fas fa-exclamation-triangle',
            'low': 'fas fa-info-circle'
        };
        return iconMap[severity] || 'fas fa-info-circle';
    }

    getSeverityClass(severity) {
        const classMap = {
            'high': 'danger',
            'medium': 'warning',
            'low': 'info'
        };
        return classMap[severity] || 'info';
    }

    formatTime(timestamp) {
        if (!timestamp) return '未知';
        const date = new Date(timestamp);
        return date.toLocaleTimeString('zh-CN', { hour12: false });
    }

    getTimeAgo(timestamp) {
        if (!timestamp) return '未知';
        
        const now = new Date();
        const time = new Date(timestamp);
        const diffMs = now - time;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMins / 60);
        const diffDays = Math.floor(diffHours / 24);
        
        if (diffMins < 1) return '刚刚';
        if (diffMins < 60) return `${diffMins}分钟前`;
        if (diffHours < 24) return `${diffHours}小时前`;
        if (diffDays < 7) return `${diffDays}天前`;
        
        return time.toLocaleDateString('zh-CN');
    }
}

// 全局应用实例
let app;

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', function() {
    app = new ShelfMonitoringApp();
    
    // 将一些方法暴露到全局作用域以供HTML调用
    window.startMonitoring = () => app.startMonitoring();
    window.stopMonitoring = () => app.stopMonitoring();
    window.refreshShelves = () => app.refreshData();
    window.uploadAndAnalyze = () => app.uploadAndAnalyze();
    window.manualCheck = (shelfId) => app.manualCheckShelf(shelfId);
});