"""
🛡️ Decorators for AmoCRM
Логирование ошибок и защита от падений
"""

import functools
import logging
import traceback
import os
from datetime import datetime

# Настройка логирования в файл
LOG_FILE = "app.log"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def safe_api_request(error_msg="Ошибка API"):
    """
    Декоратор для методов API.
    Ловит ошибки, пишет их в лог и пробрасывает дальше в понятном виде.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # Формируем сообщение об ошибке
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                error_details = traceback.format_exc()
                
                log_message = (
                    f"\n{'='*50}\n"
                    f"❌ CRITICAL ERROR in {func.__name__} at {timestamp}\n"
                    f"Message: {str(e)}\n"
                    f"Args: {args}\n"
                    f"Kwargs: {kwargs}\n"
                    f"Traceback:\n{error_details}\n"
                    f"{'='*50}\n"
                )
                
                # Пишем в файл
                logging.error(log_message)
                
                # Дублируем в консоль (кратко)
                print(f"🔥 Ошибка в {func.__name__}: {e}. См. app.log")
                
                # Пробрасываем ошибку дальше, чтобы API вернул 500, а не молчал
                raise e
        return wrapper
    return decorator