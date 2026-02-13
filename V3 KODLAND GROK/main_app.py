#!/usr/bin/env python3
"""
🚀 AmoCRM Light Client — Точка входа
Лёгкий клиент для работы со сделками AmoCRM

Использование:
    python main_app.py          # Продакшен режим с hacker console
    python main_app.py --dev    # Режим разработки с debug=True
"""

import sys
import os
import threading

# Добавляем текущую директорию в путь для импортов
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import BASE_URL, EMPLOYEES_FILE, validate_config
from api_routes import bp as api_bp


def create_app(dev_mode=False):
    """
    Создаёт и настраивает Flask приложение.
    """
    app = Flask(__name__)
    
    # Регистрируем blueprint с роутами
    app.register_blueprint(api_bp)
    
    # В dev режиме не используем hacker console
    if not dev_mode:
        try:
            from hacker_console import setup_flask_logging
            app = setup_flask_logging(app)
        except ImportError:
            print("⚠️ Hacker Console не найден, используется стандартное логирование")
    
    return app


def ensure_employees_file():
    """Создаёт файл сотрудников если его нет"""
    if not os.path.exists(EMPLOYEES_FILE):
        import json
        with open(EMPLOYEES_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f)


def warmup_cache():
    """
    Прогрев кеша при старте.
    Загружает справочники в фоне, чтобы интерфейс открывался мгновенно.
    """
    def _warmup():
        try:
            from amocrm.api import get_api
            api = get_api()
            
            # Загружаем справочники в память
            print("🔥 Прогрев кеша: Загрузка справочников...")
            api.get_tags()
            api.get_users()
            api.get_pipelines()
            
            # Часто используемые custom fields (чтобы они осели в кеше)
            # ID полей взяты из config.py (LeadField)
            common_fields = [320185, 1283914, 1307032, 716874, 1307956]
            for field_id in common_fields:
                try:
                    api.get_custom_field(field_id)
                except:
                    pass
            
            print("✅ Кеш успешно прогрет")
        except Exception as e:
            print(f"⚠️ Ошибка прогрева кеша (не критично): {e}")
    
    # Запускаем в отдельном потоке
    thread = threading.Thread(target=_warmup, daemon=True)
    thread.start()


def main():
    """Главная функция запуска"""
    
    # Проверяем аргументы запуска
    dev_mode = '--dev' in sys.argv or '-d' in sys.argv
    
    # Проверяем конфигурацию
    errors = validate_config()
    if errors:
        print("⚠️  ОШИБКИ КОНФИГУРАЦИИ:")
        for e in errors:
            print(f"   - {e}")
        print("\nЗаполните config.json корректными данными!")
        # Не выходим, даем шанс запуститься, но предупреждаем
    
    # Создаём файл сотрудников
    ensure_employees_file()
    
    # Запускаем прогрев кеша
    warmup_cache()
    
    # Создаём приложение
    app = create_app(dev_mode=dev_mode)
    
    # Параметры сервера
    host = '127.0.0.1'
    port = 5000
    
    if dev_mode:
        print("=" * 60)
        print("🔧 DEV MODE — Flask debug enabled")
        print("=" * 60)
        print(f"🌐 URL: http://{host}:{port}")
        
        app.run(
            host=host,
            port=port,
            debug=True,
            use_reloader=True
        )
    else:
        # Продакшен режим — hacker console
        try:
            from hacker_console import show_startup_sequence, show_shutdown_sequence
            show_startup_sequence(host=host, port=port, base_url=BASE_URL)
            
            app.run(
                host=host,
                port=port,
                debug=False,
                use_reloader=False,
                threaded=True
            )
            
        except ImportError:
            # Если нет hacker_console, запускаем обычно
            print(f"🌐 Server running at http://{host}:{port}")
            app.run(host=host, port=port)
            
        except KeyboardInterrupt:
            pass
        finally:
            if 'show_shutdown_sequence' in locals():
                show_shutdown_sequence()


if __name__ == '__main__':
    main()