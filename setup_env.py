#!/usr/bin/env python3
"""
快速配置脚本 - 帮助你设置环境变量

使用方法:
    python setup_env.py
"""

import os
import sys
from pathlib import Path


def main():
    print("=" * 60)
    print("🚀 LifeAssistantAgent v2.0 - 环境配置向导")
    print("=" * 60)
    print()

    # 检查 .env 文件是否存在
    env_file = Path(".env")

    if env_file.exists():
        print("✅ 发现 .env 文件")
        print()

        # 读取现有配置
        with open(env_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否已配置 API Key
        if "YOUR_API_KEY_HERE" in content:
            print("⚠️  检测到 API Key 尚未配置")
            print()
            print("请按照以下步骤配置:")
            print()
            print("1. 获取 DeepSeek API Key:")
            print("   访问: https://platform.deepseek.com/")
            print("   注册并获取 API Key")
            print()
            print("2. 打开 .env 文件:")
            print(f"   文件位置: {env_file.absolute()}")
            print()
            print("3. 找到这一行:")
            print("   DEEPSEEK_API_KEY=YOUR_API_KEY_HERE")
            print()
            print("4. 替换为你的实际 API Key:")
            print("   DEEPSEEK_API_KEY=sk-你的真实key")
            print()
            print("5. 保存文件")
            print()

            # 提供快捷方式
            print("=" * 60)
            print("快捷操作:")
            print("=" * 60)

            if sys.platform == "win32":
                print("Windows 用户:")
                print(f"  notepad .env")
            else:
                print("Mac/Linux 用户:")
                print(f"  nano .env")
                print(f"  或")
                print(f"  vim .env")

            print()
            print("=" * 60)
            print("⚠️  安全提醒:")
            print("=" * 60)
            print("• 不要将 API Key 分享给任何人")
            print("• 不要将 .env 文件提交到 Git")
            print("• 定期更换 API Key")
            print("• 监控 API 使用情况")
            print()

        else:
            print("✅ API Key 已配置")
            print()
            print("下一步:")
            print("1. 安装依赖: pip install -r requirements.txt")
            print("2. 启动后端: uvicorn backend.main:app --reload")
            print("3. 访问文档: http://localhost:8000/docs")
            print()

    else:
        print("❌ 未找到 .env 文件")
        print()
        print("请先运行:")
        print("  copy .env.example .env")
        print()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
