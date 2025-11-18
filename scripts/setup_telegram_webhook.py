#!/usr/bin/env python3
"""
Script to setup Telegram webhook for the bot
"""

import requests
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent.parent / 'backend'
load_dotenv(ROOT_DIR / '.env')

TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
WEBHOOK_URL = "https://f0400318-1da8-4e00-87d0-3fc7828ff448.preview.emergentagent.com/api/telegram/webhook"

def setup_webhook():
    """Setup Telegram webhook"""
    if not TELEGRAM_BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not found in .env file")
        return False
    
    # Set webhook
    webhook_setup_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/setWebhook"
    
    data = {
        "url": WEBHOOK_URL,
        "allowed_updates": ["message", "callback_query"]
    }
    
    response = requests.post(webhook_setup_url, json=data)
    
    if response.json().get('ok'):
        print(f"✅ Webhook установлен успешно!")
        print(f"🔗 URL: {WEBHOOK_URL}")
        return True
    else:
        print(f"❌ Ошибка установки webhook: {response.text}")
        return False

def get_webhook_info():
    """Get current webhook info"""
    info_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getWebhookInfo"
    response = requests.get(info_url)
    
    if response.json().get('ok'):
        info = response.json()['result']
        print(f"📋 Информация о webhook:")
        print(f"   URL: {info.get('url', 'Не установлен')}")
        print(f"   Pending updates: {info.get('pending_update_count', 0)}")
        print(f"   Last error: {info.get('last_error_message', 'Нет')}")
    else:
        print(f"❌ Ошибка получения информации: {response.text}")

def delete_webhook():
    """Delete webhook"""
    delete_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/deleteWebhook"
    response = requests.post(delete_url)
    
    if response.json().get('ok'):
        print("✅ Webhook удален успешно!")
        return True
    else:
        print(f"❌ Ошибка удаления webhook: {response.text}")
        return False

if __name__ == "__main__":
    print("🤖 Настройка Telegram Webhook")
    print("=" * 40)
    
    print("\n1. Текущая информация о webhook:")
    get_webhook_info()
    
    print("\n2. Настройка нового webhook:")
    if setup_webhook():
        print("\n3. Проверка установки:")
        get_webhook_info()
        
        print("\n🎉 Готово! Теперь можете написать боту /start")
        print("🔗 Найдите вашего бота в Telegram и начните диалог")
    else:
        print("\n❌ Настройка не удалась")