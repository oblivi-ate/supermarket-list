#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
超市货架智能监测系统 - API调用演示
简化版本，直接演示如何调用系统API
"""

import time
import subprocess
import json

def run_curl_command(url, method="GET", data=None):
    """执行curl命令"""
    cmd = ["curl", "-s"]
    
    if method == "POST":
        cmd.extend(["-X", "POST"])
        if data:
            cmd.extend(["-H", "Content-Type: application/json"])
            cmd.extend(["-d", json.dumps(data)])
    
    cmd.append(url)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return result.stdout
        else:
            return f"Error: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Error: Request timeout"
    except Exception as e:
        return f"Error: {str(e)}"

def demo_api_calls():
    """演示API调用"""
    base_url = "http://localhost:5000/api"
    
    print("=" * 60)
    print("🏪 超市货架智能监测系统 - API调用演示")
    print("=" * 60)
    
    # 1. 健康检查
    print("\n1️⃣ 系统健康检查")
    print(f"curl {base_url}/health")
    result = run_curl_command(f"{base_url}/health")
    print(f"响应: {result}")
    
    # 2. 获取系统状态
    print("\n2️⃣ 获取系统状态")
    print(f"curl {base_url}/status")
    result = run_curl_command(f"{base_url}/status")
    print(f"响应: {result}")
    
    # 3. 启动监测服务
    print("\n3️⃣ 启动监测服务")
    print(f"curl -X POST {base_url}/start_monitoring")
    result = run_curl_command(f"{base_url}/start_monitoring", "POST")
    print(f"响应: {result}")
    
    time.sleep(2)
    
    # 4. 获取货架状态
    print("\n4️⃣ 获取货架状态")
    print(f"curl {base_url}/shelves")
    result = run_curl_command(f"{base_url}/shelves")
    print(f"响应: {result}")
    
    # 5. 手动检测货架
    print("\n5️⃣ 手动检测货架 shelf_1")
    print(f"curl -X POST {base_url}/shelves/shelf_1/check")
    result = run_curl_command(f"{base_url}/shelves/shelf_1/check", "POST")
    print(f"响应: {result}")
    
    time.sleep(1)
    
    # 6. 获取告警信息
    print("\n6️⃣ 获取告警信息")
    print(f"curl {base_url}/alerts")
    result = run_curl_command(f"{base_url}/alerts")
    print(f"响应: {result}")
    
    # 7. 获取配置信息
    print("\n7️⃣ 获取配置信息")
    print(f"curl {base_url}/config")
    result = run_curl_command(f"{base_url}/config")
    print(f"响应: {result}")
    
    print("\n=" * 60)
    print("✅ API调用演示完成！")
    print("\n💡 消息推送机制说明:")
    print("  1. 当调用 /start_monitoring 时，系统开始监测")
    print("  2. 监测过程中发现异常会通过Kafka推送告警消息")
    print("  3. 前端通过WebSocket接收实时更新")
    print("  4. 可以通过 /alerts 接口查看所有告警")
    print("  5. 手动检测 /shelves/{id}/check 会立即触发检测和消息推送")
    print("=" * 60)

if __name__ == "__main__":
    demo_api_calls()