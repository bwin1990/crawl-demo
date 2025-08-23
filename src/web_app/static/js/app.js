/**
 * 爬虫管理系统前端脚本
 */

class CrawlerApp {
    constructor() {
        this.tasks = [];
        this.currentFilter = 'all';
        this.currentTaskId = null;
        this.websocket = null;
        this.refreshInterval = null;
        this.settings = {
            maxConcurrentTasks: 3,
            refreshIntervalSeconds: 5,
            enableWebSocket: true
        };
        
        this.init();
    }
    
    init() {
        this.loadSettings();
        this.connectWebSocket();
        this.loadTasks();
        this.loadStats();
        this.startAutoRefresh();
    }
    
    // WebSocket连接
    connectWebSocket() {
        if (!this.settings.enableWebSocket) return;
        
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onopen = () => {
            console.log('WebSocket连接已建立');
        };
        
        this.websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('WebSocket收到消息:', data.type);
            
            if (data.type === 'tasks_update') {
                // 全量任务更新（来自WebSocket定时推送）
                this.tasks = data.data;
                this.renderTasks();
                this.updateStats();
            } else if (data.type === 'task_update') {
                // 单个任务更新（来自任务状态变化）
                const updatedTask = data.data;
                const index = this.tasks.findIndex(t => t.id === updatedTask.id);
                if (index >= 0) {
                    this.tasks[index] = updatedTask;
                } else {
                    this.tasks.push(updatedTask);
                }
                this.renderTasks();
                this.updateStats();
                console.log(`任务 ${updatedTask.id} 状态更新为: ${updatedTask.status}`);
            } else if (data.type === 'log_update') {
                // 日志更新
                console.log('任务日志更新:', data.data);
            }
        };
        
        this.websocket.onclose = () => {
            console.log('WebSocket连接已关闭');
            // 5秒后重连
            setTimeout(() => this.connectWebSocket(), 5000);
        };
        
        this.websocket.onerror = (error) => {
            console.error('WebSocket错误:', error);
        };
    }
    
    // 加载任务列表
    async loadTasks() {
        try {
            const response = await fetch('/api/v1/tasks/');
            const tasks = await response.json();
            this.tasks = tasks;
            this.renderTasks();
        } catch (error) {
            console.error('加载任务失败:', error);
            this.showAlert('加载任务失败', 'danger');
        }
    }
    
    // 加载统计信息
    async loadStats() {
        try {
            const response = await fetch('/api/v1/tasks/stats/summary');
            const stats = await response.json();
            this.updateStatsDisplay(stats);
        } catch (error) {
            console.error('加载统计信息失败:', error);
        }
    }
    
    // 更新统计信息显示
    updateStatsDisplay(stats) {
        document.getElementById('total-tasks').textContent = stats.total;
        document.getElementById('pending-tasks').textContent = stats.pending;
        document.getElementById('running-tasks').textContent = stats.running;
        document.getElementById('completed-tasks').textContent = stats.completed;
        document.getElementById('failed-tasks').textContent = stats.failed;
    }
    
    // 从当前任务数据更新统计
    updateStats() {
        const stats = {
            total: this.tasks.length,
            pending: this.tasks.filter(t => t.status === 'pending').length,
            running: this.tasks.filter(t => t.status === 'running').length,
            completed: this.tasks.filter(t => t.status === 'completed').length,
            failed: this.tasks.filter(t => t.status === 'failed').length,
            cancelled: this.tasks.filter(t => t.status === 'cancelled').length
        };
        this.updateStatsDisplay(stats);
    }
    
    // 渲染任务列表
    renderTasks() {
        const container = document.getElementById('tasks-container');
        const filteredTasks = this.filterTasks(this.tasks, this.currentFilter);
        
        if (filteredTasks.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted py-5">
                    <i class="bi bi-inbox" style="font-size: 3rem;"></i>
                    <p class="mt-2">暂无任务</p>
                </div>
            `;
            return;
        }
        
        const tasksHtml = filteredTasks.map(task => this.renderTaskCard(task)).join('');
        container.innerHTML = tasksHtml;
    }
    
    // 渲染单个任务卡片
    renderTaskCard(task) {
        const statusIcon = this.getStatusIcon(task.status);
        const statusClass = `status-${task.status}`;
        const progressPercent = task.progress_percent || 0;
        const duration = task.duration ? this.formatDuration(task.duration) : '-';
        
        return `
            <div class="card task-card mb-3">
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-8">
                            <h5 class="card-title">
                                <i class="bi ${statusIcon} ${statusClass}"></i>
                                ${task.name}
                            </h5>
                            <p class="card-text text-muted">
                                创建时间: ${this.formatDateTime(task.created_at)}
                                ${task.duration ? '| 执行时长: ' + duration : ''}
                            </p>
                            <div class="progress mb-2" style="height: 8px;">
                                <div class="progress-bar bg-info" style="width: ${progressPercent}%"></div>
                            </div>
                            <small class="text-muted">
                                进度: ${task.processed_urls}/${task.total_urls} 
                                (成功: ${task.successful_urls}, 失败: ${task.failed_urls})
                            </small>
                        </div>
                        <div class="col-md-4 text-end">
                            <div class="mb-2">
                                <span class="badge bg-secondary">${task.status}</span>
                            </div>
                            <div class="btn-group">
                                <button class="btn btn-sm btn-outline-primary" onclick="app.showTaskDetail('${task.id}')">
                                    <i class="bi bi-eye"></i> 详情
                                </button>
                                ${task.status === 'running' || task.status === 'pending' ? 
                                    `<button class="btn btn-sm btn-outline-warning" onclick="app.cancelTask('${task.id}')">
                                        <i class="bi bi-x-circle"></i> 取消
                                    </button>` : ''
                                }
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    // 过滤任务
    filterTasks(tasks, filter) {
        if (filter === 'all') return tasks;
        return tasks.filter(task => task.status === filter);
    }
    
    // 获取状态图标
    getStatusIcon(status) {
        const icons = {
            pending: 'bi-clock',
            running: 'bi-play-circle',
            completed: 'bi-check-circle',
            failed: 'bi-x-circle',
            cancelled: 'bi-dash-circle'
        };
        return icons[status] || 'bi-question-circle';
    }
    
    // 格式化日期时间
    formatDateTime(dateTimeStr) {
        const date = new Date(dateTimeStr);
        return date.toLocaleString('zh-CN');
    }
    
    // 格式化持续时间
    formatDuration(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        
        if (hours > 0) {
            return `${hours}时${minutes}分${secs}秒`;
        } else if (minutes > 0) {
            return `${minutes}分${secs}秒`;
        } else {
            return `${secs}秒`;
        }
    }
    
    // 创建任务
    async createTask() {
        const form = document.getElementById('createTaskForm');
        const formData = new FormData(form);
        
        const name = document.getElementById('taskName').value.trim();
        const urlsText = document.getElementById('taskUrls').value.trim();
        const depth = parseInt(document.getElementById('taskDepth').value);
        const concurrency = parseInt(document.getElementById('taskConcurrency').value);
        const outputDir = document.getElementById('outputDir').value.trim();
        
        if (!name || !urlsText) {
            this.showAlert('请填写必填项', 'warning');
            return;
        }
        
        const urls = urlsText.split('\n')
            .map(url => url.trim())
            .filter(url => url.length > 0);
        
        if (urls.length === 0) {
            this.showAlert('请至少输入一个URL', 'warning');
            return;
        }
        
        const taskData = {
            name,
            urls,
            depth,
            concurrency,
            output_dir: outputDir || null,
            config: {}
        };
        
        try {
            const response = await fetch('/api/v1/tasks/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(taskData)
            });
            
            if (response.ok) {
                this.showAlert('任务创建成功', 'success');
                bootstrap.Modal.getInstance(document.getElementById('createTaskModal')).hide();
                form.reset();
                this.loadTasks();
                this.loadStats();
            } else {
                const error = await response.json();
                this.showAlert(`创建任务失败: ${error.detail}`, 'danger');
            }
        } catch (error) {
            console.error('创建任务失败:', error);
            this.showAlert('创建任务失败', 'danger');
        }
    }
    
    // 显示任务详情
    async showTaskDetail(taskId) {
        this.currentTaskId = taskId;
        
        try {
            const response = await fetch(`/api/v1/tasks/${taskId}`);
            const task = await response.json();
            
            const detailHtml = this.renderTaskDetail(task);
            document.getElementById('taskDetailContent').innerHTML = detailHtml;
            
            // 设置按钮状态
            const cancelBtn = document.getElementById('cancelTaskBtn');
            const deleteBtn = document.getElementById('deleteTaskBtn');
            
            if (task.status === 'running' || task.status === 'pending') {
                cancelBtn.style.display = 'inline-block';
            } else {
                cancelBtn.style.display = 'none';
            }
            
            new bootstrap.Modal(document.getElementById('taskDetailModal')).show();
            
            // 加载任务日志
            this.loadTaskLogs(taskId);
            
        } catch (error) {
            console.error('加载任务详情失败:', error);
            this.showAlert('加载任务详情失败', 'danger');
        }
    }
    
    // 渲染任务详情
    renderTaskDetail(task) {
        const progressPercent = task.progress_percent || 0;
        
        return `
            <div class="row">
                <div class="col-md-6">
                    <h6>基本信息</h6>
                    <table class="table table-sm">
                        <tr><td>任务名称</td><td>${task.name}</td></tr>
                        <tr><td>状态</td><td><span class="badge bg-secondary">${task.status}</span></td></tr>
                        <tr><td>创建时间</td><td>${this.formatDateTime(task.created_at)}</td></tr>
                        <tr><td>开始时间</td><td>${task.started_at ? this.formatDateTime(task.started_at) : '-'}</td></tr>
                        <tr><td>结束时间</td><td>${task.finished_at ? this.formatDateTime(task.finished_at) : '-'}</td></tr>
                        <tr><td>执行时长</td><td>${task.duration ? this.formatDuration(task.duration) : '-'}</td></tr>
                    </table>
                </div>
                <div class="col-md-6">
                    <h6>配置信息</h6>
                    <table class="table table-sm">
                        <tr><td>爬取深度</td><td>${task.depth}</td></tr>
                        <tr><td>并发数</td><td>${task.concurrency}</td></tr>
                        <tr><td>URL数量</td><td>${task.urls.length}</td></tr>
                        <tr><td>输出目录</td><td>${task.output_dir || '默认'}</td></tr>
                    </table>
                </div>
            </div>
            
            <div class="row mt-3">
                <div class="col-12">
                    <h6>进度信息</h6>
                    <div class="progress mb-2">
                        <div class="progress-bar" style="width: ${progressPercent}%">${progressPercent.toFixed(1)}%</div>
                    </div>
                    <div class="row text-center">
                        <div class="col-3">
                            <div class="card bg-primary text-white">
                                <div class="card-body p-2">
                                    <h5>${task.total_urls}</h5>
                                    <small>总数</small>
                                </div>
                            </div>
                        </div>
                        <div class="col-3">
                            <div class="card bg-info text-white">
                                <div class="card-body p-2">
                                    <h5>${task.processed_urls}</h5>
                                    <small>已处理</small>
                                </div>
                            </div>
                        </div>
                        <div class="col-3">
                            <div class="card bg-success text-white">
                                <div class="card-body p-2">
                                    <h5>${task.successful_urls}</h5>
                                    <small>成功</small>
                                </div>
                            </div>
                        </div>
                        <div class="col-3">
                            <div class="card bg-danger text-white">
                                <div class="card-body p-2">
                                    <h5>${task.failed_urls}</h5>
                                    <small>失败</small>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="row mt-3">
                <div class="col-12">
                    <h6>URL列表</h6>
                    <div class="list-group" style="max-height: 200px; overflow-y: auto;">
                        ${task.urls.map(url => `<div class="list-group-item py-1 px-2"><small>${url}</small></div>`).join('')}
                    </div>
                </div>
            </div>
            
            ${task.error_message ? `
            <div class="row mt-3">
                <div class="col-12">
                    <h6>错误信息</h6>
                    <div class="alert alert-danger">
                        <small>${task.error_message}</small>
                    </div>
                </div>
            </div>
            ` : ''}
            
            <div class="row mt-3">
                <div class="col-12">
                    <h6>任务日志</h6>
                    <div id="taskLogs" class="log-container">
                        <div class="text-center">
                            <div class="spinner-border spinner-border-sm" role="status"></div>
                            加载中...
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    // 加载任务日志
    async loadTaskLogs(taskId) {
        try {
            const response = await fetch(`/api/v1/tasks/${taskId}/logs?limit=200`);
            const data = await response.json();
            
            const logsContainer = document.getElementById('taskLogs');
            if (data.logs && data.logs.length > 0) {
                logsContainer.innerHTML = data.logs.map(log => `<div>${log}</div>`).join('');
                logsContainer.scrollTop = logsContainer.scrollHeight;
            } else {
                logsContainer.innerHTML = '<div class="text-muted">暂无日志</div>';
            }
        } catch (error) {
            console.error('加载日志失败:', error);
            document.getElementById('taskLogs').innerHTML = '<div class="text-danger">加载日志失败</div>';
        }
    }
    
    // 取消任务
    async cancelTask(taskId) {
        if (!confirm('确定要取消这个任务吗？')) return;
        
        try {
            const response = await fetch(`/api/v1/tasks/${taskId}/cancel`, {
                method: 'POST'
            });
            
            if (response.ok) {
                this.showAlert('任务已取消', 'success');
                this.loadTasks();
            } else {
                const error = await response.json();
                this.showAlert(`取消任务失败: ${error.detail}`, 'danger');
            }
        } catch (error) {
            console.error('取消任务失败:', error);
            this.showAlert('取消任务失败', 'danger');
        }
    }
    
    // 取消当前任务（在详情模态框中）
    async cancelCurrentTask() {
        if (this.currentTaskId) {
            await this.cancelTask(this.currentTaskId);
            bootstrap.Modal.getInstance(document.getElementById('taskDetailModal')).hide();
        }
    }
    
    // 删除当前任务
    async deleteCurrentTask() {
        if (!this.currentTaskId) return;
        
        if (!confirm('确定要删除这个任务吗？此操作不可恢复！')) return;
        
        try {
            const response = await fetch(`/api/v1/tasks/${this.currentTaskId}`, {
                method: 'DELETE'
            });
            
            if (response.ok) {
                this.showAlert('任务已删除', 'success');
                bootstrap.Modal.getInstance(document.getElementById('taskDetailModal')).hide();
                this.loadTasks();
                this.loadStats();
            } else {
                const error = await response.json();
                this.showAlert(`删除任务失败: ${error.detail}`, 'danger');
            }
        } catch (error) {
            console.error('删除任务失败:', error);
            this.showAlert('删除任务失败', 'danger');
        }
    }
    
    // 显示提示信息
    showAlert(message, type = 'info') {
        const alertHtml = `
            <div class="alert alert-${type} alert-dismissible fade show position-fixed" 
                 style="top: 20px; right: 20px; z-index: 9999; max-width: 400px;">
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        document.body.insertAdjacentHTML('beforeend', alertHtml);
        
        // 3秒后自动隐藏
        setTimeout(() => {
            const alerts = document.querySelectorAll('.alert');
            if (alerts.length > 0) {
                const lastAlert = alerts[alerts.length - 1];
                bootstrap.Alert.getInstance(lastAlert)?.close();
            }
        }, 3000);
    }
    
    // 自动刷新
    startAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
        
        if (!this.settings.enableWebSocket) {
            this.refreshInterval = setInterval(() => {
                this.loadTasks();
                this.loadStats();
            }, this.settings.refreshIntervalSeconds * 1000);
        }
    }
    
    // 设置相关
    loadSettings() {
        const saved = localStorage.getItem('crawler-settings');
        if (saved) {
            this.settings = { ...this.settings, ...JSON.parse(saved) };
        }
    }
    
    saveSettings() {
        const maxConcurrent = parseInt(document.getElementById('maxConcurrentTasks').value);
        const refreshInterval = parseInt(document.getElementById('refreshInterval').value);
        const enableWebSocket = document.getElementById('enableWebSocket').checked;
        
        this.settings = {
            maxConcurrentTasks: maxConcurrent,
            refreshIntervalSeconds: refreshInterval,
            enableWebSocket: enableWebSocket
        };
        
        localStorage.setItem('crawler-settings', JSON.stringify(this.settings));
        
        // 重新连接WebSocket
        if (enableWebSocket && !this.websocket) {
            this.connectWebSocket();
        } else if (!enableWebSocket && this.websocket) {
            this.websocket.close();
            this.websocket = null;
        }
        
        // 重启自动刷新
        this.startAutoRefresh();
        
        bootstrap.Modal.getInstance(document.getElementById('settingsModal')).hide();
        this.showAlert('设置已保存', 'success');
    }
}

// 全局变量和函数
let app;

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', () => {
    app = new CrawlerApp();
});

// 全局函数
function showCreateTaskModal() {
    new bootstrap.Modal(document.getElementById('createTaskModal')).show();
}

function showSettingsModal() {
    // 加载当前设置到表单
    document.getElementById('maxConcurrentTasks').value = app.settings.maxConcurrentTasks;
    document.getElementById('refreshInterval').value = app.settings.refreshIntervalSeconds;
    document.getElementById('enableWebSocket').checked = app.settings.enableWebSocket;
    
    new bootstrap.Modal(document.getElementById('settingsModal')).show();
}

function refreshTasks() {
    app.loadTasks();
    app.loadStats();
}

function filterTasks(filter) {
    app.currentFilter = filter;
    app.renderTasks();
    
    // 更新按钮状态
    document.querySelectorAll('[onclick^="filterTasks"]').forEach(btn => {
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-outline-primary');
    });
    event.target.classList.remove('btn-outline-primary');
    event.target.classList.add('btn-primary');
}

function createTask() {
    app.createTask();
}

function cancelCurrentTask() {
    app.cancelCurrentTask();
}

function deleteCurrentTask() {
    app.deleteCurrentTask();
}

function saveSettings() {
    app.saveSettings();
}