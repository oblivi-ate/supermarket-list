#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
超市货架智能监测系统 - 消息推送演示脚本

本脚本演示如何向系统推送各种类型的消息：
1. 货架状态更新消息
2. 告警消息
3. 系统状态消息
"""

import requests
import json
import time
from datetime import datetime
import threading

class MessagePushDemo:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        
    def test_connection(self):
        """测试与系统的连接"""
        try:
            response = requests.get(f"{self.api_url}/health", timeout=5)
            if response.status_code == 200:
                print("✅ 系统连接正常")
                return True
            else:
                print(f"❌ 系统连接异常: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
    
    def start_monitoring(self):
        """启动监测服务"""
        try:
            response = requests.post(f"{self.api_url}/start_monitoring")
            if response.status_code == 200:
                result = response.json()
                print(f"✅ 监测服务启动成功: {result.get('message', '')}")
                return True
            else:
                print(f"❌ 启动监测服务失败: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ 启动监测服务异常: {e}")
            return False
    
    def get_system_status(self):
        """获取系统状态"""
        try:
            response = requests.get(f"{self.api_url}/status")
            if response.status_code == 200:
                data = response.json()
                print("\n📊 系统状态:")
                status = data.get('data', {})
                print(f"  监测状态: {'运行中' if status.get('monitoring_active') else '已停止'}")
                print(f"  Kafka连接: {'正常' if status.get('kafka_connected') else '异常'}")
                print(f"  货架总数: {status.get('total_shelves', 0)}")
                print(f"  在线货架: {status.get('online_shelves', 0)}")
                print(f"  最近告警: {status.get('recent_alerts_count', 0)}条")
                return status
            else:
                print(f"❌ 获取系统状态失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ 获取系统状态异常: {e}")
            return None
    
    def get_shelves_status(self):
        """获取货架状态"""
        try:
            response = requests.get(f"{self.api_url}/shelves")
            if response.status_code == 200:
                data = response.json()
                print("\n🏪 货架状态:")
                shelves = data.get('shelves', [])
                for shelf in shelves:
                    status_text = {
                        'normal': '正常',
                        'low_stock': '库存不足', 
                        'empty': '缺货',
                        'messy': '陈列不整齐',
                        'offline': '离线',
                        'unknown': '未知'
                    }.get(shelf.get('status'), '未知')
                    
                    print(f"  货架 {shelf.get('id')}: {status_text}")
                    print(f"    商品数量: {shelf.get('product_count', 0)}")
                    print(f"    整齐度: {shelf.get('tidiness_score', 0):.2f}")
                    print(f"    空置率: {shelf.get('empty_ratio', 0):.2f}")
                    print(f"    告警数: {shelf.get('alerts_count', 0)}")
                return shelves
            else:
                print(f"❌ 获取货架状态失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ 获取货架状态异常: {e}")
            return None
    
    def get_alerts(self):
        """获取告警信息"""
        try:
            response = requests.get(f"{self.api_url}/alerts")
            if response.status_code == 200:
                data = response.json()
                print("\n🚨 告警信息:")
                alerts = data.get('alerts', [])
                if not alerts:
                    print("  暂无告警")
                else:
                    for alert in alerts[:5]:  # 显示最近5条
                        severity_text = {
                            'high': '高',
                            'medium': '中', 
                            'low': '低'
                        }.get(alert.get('severity'), '未知')
                        
                        print(f"  [{severity_text}] {alert.get('message', '')}")
                        print(f"    货架: {alert.get('shelf_id', 'N/A')}")
                        print(f"    时间: {alert.get('timestamp', 'N/A')}")
                return alerts
            else:
                print(f"❌ 获取告警信息失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ 获取告警信息异常: {e}")
            return None
    
    def manual_check_shelf(self, shelf_id):
        """手动检测货架"""
        try:
            print(f"\n🔍 手动检测货架 {shelf_id}...")
            response = requests.post(f"{self.api_url}/shelves/{shelf_id}/check")
            if response.status_code == 200:
                result = response.json()
                print(f"✅ 检测完成: {result.get('message', '')}")
                
                # 显示检测结果
                if 'analysis_result' in result:
                    analysis = result['analysis_result']
                    print(f"  检测结果:")
                    print(f"    商品数量: {analysis.get('product_count', 0)}")
                    print(f"    整齐度评分: {analysis.get('tidiness_score', 0):.2f}")
                    print(f"    空置率: {analysis.get('empty_ratio', 0):.2f}")
                    print(f"    状态: {analysis.get('status', 'unknown')}")
                
                return True
            else:
                print(f"❌ 检测失败: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ 检测异常: {e}")
            return False
    
    def simulate_continuous_monitoring(self, duration=60):
        """模拟持续监测"""
        print(f"\n🔄 开始模拟持续监测 ({duration}秒)...")
        print("监测过程中会自动推送消息到系统")
        
        start_time = time.time()
        check_count = 0
        
        while time.time() - start_time < duration:
            check_count += 1
            print(f"\n--- 第 {check_count} 次检测 ---")
            
            # 随机检测一个货架
            shelf_ids = ['shelf_1', 'shelf_2', 'shelf_3']
            import random
            shelf_id = random.choice(shelf_ids)
            
            self.manual_check_shelf(shelf_id)
            
            # 获取最新状态
            self.get_system_status()
            
            # 等待下次检测
            time.sleep(10)
        
        print(f"\n✅ 模拟监测完成，共进行了 {check_count} 次检测")
    
    def run_demo(self):
        """运行完整演示"""
        print("=" * 60)
        print("🏪 超市货架智能监测系统 - 消息推送演示")
        print("=" * 60)
        
        # 1. 测试连接
        print("\n1️⃣ 测试系统连接...")
        if not self.test_connection():
            print("❌ 系统连接失败，请确保服务器已启动")
            return
        
        # 2. 启动监测服务
        print("\n2️⃣ 启动监测服务...")
        self.start_monitoring()
        time.sleep(2)
        
        # 3. 获取初始状态
        print("\n3️⃣ 获取系统初始状态...")
        self.get_system_status()
        self.get_shelves_status()
        self.get_alerts()
        
        # 4. 手动触发检测
        print("\n4️⃣ 手动触发货架检测...")
        for shelf_id in ['shelf_1', 'shelf_2', 'shelf_3']:
            self.manual_check_shelf(shelf_id)
            time.sleep(1)
        
        # 5. 查看更新后的状态
        print("\n5️⃣ 查看更新后的状态...")
        time.sleep(2)
        self.get_system_status()
        self.get_shelves_status()
        self.get_alerts()
        
        # 6. 模拟持续监测
        print("\n6️⃣ 模拟持续监测...")
        user_input = input("是否要模拟持续监测30秒？(y/n): ")
        if user_input.lower() == 'y':
            self.simulate_continuous_monitoring(30)
        
        print("\n=" * 60)
        print("✅ 演示完成！")
        print("\n💡 消息推送说明:")
        print("  - 系统会自动通过Kafka推送告警消息")
        print("  - WebSocket实时推送状态更新到前端")
        print("  - 可以在浏览器中查看实时更新")
        print("  - 访问 http://localhost:5000 查看Web界面")
        print("=" * 60)

def main():
    """主函数"""
    demo = MessagePushDemo()
    
    try:
        demo.run_demo()
    except KeyboardInterrupt:
        print("\n\n⏹️ 演示被用户中断")
    except Exception as e:
        print(f"\n❌ 演示过程中出现异常: {e}")

if __name__ == "__main__":
    main()