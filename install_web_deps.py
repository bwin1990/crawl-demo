#!/usr/bin/env python3
"""
安装Web应用依赖脚本
"""

import subprocess
import sys

def install_package(package):
    """安装Python包"""
    print(f"📦 安装 {package}...")
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
        print(f"✅ {package} 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {package} 安装失败: {e}")
        return False

def main():
    """主安装函数"""
    print("🚀 开始安装Web应用依赖...")
    
    # Web应用必需的包
    web_packages = [
        "fastapi==0.104.1",
        "uvicorn[standard]==0.24.0", 
        "jinja2==3.1.2",
        "python-multipart==0.0.6",
        "websockets==12.0",
        "pydantic==2.5.0",
        "pydantic-settings==2.1.0"
    ]
    
    success_count = 0
    total_count = len(web_packages)
    
    for package in web_packages:
        if install_package(package):
            success_count += 1
    
    print(f"\n📊 安装结果: {success_count}/{total_count} 包安装成功")
    
    if success_count == total_count:
        print("🎉 所有依赖安装完成！")
        print("\n✅ 现在可以运行Web应用:")
        print("python run_web_app.py")
        print("\n🧪 或运行测试:")
        print("python test_web_app_basic.py")
        return True
    else:
        print("⚠️ 部分依赖安装失败，请检查网络或权限")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)