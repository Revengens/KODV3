"""
🖥️ HACKER CONSOLE — Кинематографичный терминал для AmoCRM Light Client
Интегрируется с Flask для логирования реальных запросов
🎵 Со звуком!
"""

import sys
import time
import random
import threading
import logging
from datetime import datetime
from functools import wraps

# ===== ЗВУКОВОЙ МОДУЛЬ =====
SOUND_ENABLED = False
try:
    import winsound
    SOUND_ENABLED = True
except ImportError:
    pass


def play_startup_sound():
    """Хакерская мелодия при запуске 🎵"""
    if not SOUND_ENABLED:
        return
    
    def _play():
        try:
            winsound.Beep(150, 100)
            time.sleep(0.05)
            for freq in [200, 250, 300, 350, 400]:
                winsound.Beep(freq, 50)
                time.sleep(0.02)
            time.sleep(0.1)
            winsound.Beep(523, 100)
            time.sleep(0.05)
            winsound.Beep(659, 100)
            time.sleep(0.05)
            winsound.Beep(784, 150)
            time.sleep(0.1)
            winsound.Beep(1047, 200)
            time.sleep(0.1)
            winsound.Beep(784, 80)
            winsound.Beep(1047, 300)
        except Exception:
            pass
    
    threading.Thread(target=_play, daemon=True).start()


def play_success_sound():
    """Короткий звук успеха"""
    if not SOUND_ENABLED:
        return
    def _play():
        try:
            winsound.Beep(880, 100)
            winsound.Beep(1100, 150)
        except Exception:
            pass
    threading.Thread(target=_play, daemon=True).start()


def play_error_sound():
    """Звук ошибки"""
    if not SOUND_ENABLED:
        return
    def _play():
        try:
            winsound.Beep(400, 150)
            winsound.Beep(300, 200)
        except Exception:
            pass
    threading.Thread(target=_play, daemon=True).start()


def play_shutdown_sound():
    """Звук выключения"""
    if not SOUND_ENABLED:
        return
    def _play():
        try:
            winsound.Beep(800, 100)
            winsound.Beep(600, 100)
            winsound.Beep(400, 150)
            winsound.Beep(200, 200)
        except Exception:
            pass
    threading.Thread(target=_play, daemon=True).start()


# ===== ЦВЕТА ANSI =====
class Colors:
    GREEN = '\033[92m'
    BRIGHT_GREEN = '\033[1;92m'
    DARK_GREEN = '\033[32m'
    CYAN = '\033[96m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    MAGENTA = '\033[95m'
    BLUE = '\033[94m'
    WHITE = '\033[97m'
    GRAY = '\033[90m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    RESET = '\033[0m'


# ===== ASCII БАННЕР =====
BANNER = f"""
{Colors.BRIGHT_GREEN}
    ╔═══════════════════════════════════════════════════════════════════════════╗
    ║  █████╗ ███╗   ███╗ ██████╗  ██████╗██████╗ ███╗   ███╗                   ║
    ║ ██╔══██╗████╗ ████║██╔═══██╗██╔════╝██╔══██╗████╗ ████║                   ║
    ║ ███████║██╔████╔██║██║   ██║██║     ██████╔╝██╔████╔██║                   ║
    ║ ██╔══██║██║╚██╔╝██║██║   ██║██║     ██╔══██╗██║╚██╔╝██║                   ║
    ║ ██║  ██║██║ ╚═╝ ██║╚██████╔╝╚██████╗██║  ██║██║ ╚═╝ ██║                   ║
    ║ ╚═╝  ╚═╝╚═╝     ╚═╝ ╚═════╝  ╚═════╝╚═╝  ╚═╝╚═╝     ╚═╝                   ║
    ║                                                                           ║
    ║  {Colors.CYAN}██╗     ██╗ ██████╗ ██╗  ██╗████████╗     ██████╗██╗     ██╗{Colors.BRIGHT_GREEN}           ║
    ║  {Colors.CYAN}██║     ██║██╔════╝ ██║  ██║╚══██╔══╝    ██╔════╝██║     ██║{Colors.BRIGHT_GREEN}           ║
    ║  {Colors.CYAN}██║     ██║██║  ███╗███████║   ██║       ██║     ██║     ██║{Colors.BRIGHT_GREEN}           ║
    ║  {Colors.CYAN}██║     ██║██║   ██║██╔══██║   ██║       ██║     ██║     ██║{Colors.BRIGHT_GREEN}           ║
    ║  {Colors.CYAN}███████╗██║╚██████╔╝██║  ██║   ██║       ╚██████╗███████╗██║{Colors.BRIGHT_GREEN}           ║
    ║  {Colors.CYAN}╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═╝   ╚═╝        ╚═════╝╚══════╝╚═╝{Colors.BRIGHT_GREEN}           ║
    ╚═══════════════════════════════════════════════════════════════════════════╝
{Colors.RESET}"""


# ===== ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ =====
_request_count = 0
_start_time = None


def get_timestamp():
    """Получить красивый timestamp"""
    return datetime.now().strftime("%H:%M:%S.") + f"{random.randint(100, 999)}"


def random_hex(length=8):
    """Случайная hex строка"""
    return ''.join(random.choices('0123456789ABCDEF', k=length))


def get_uptime():
    """Получить время работы"""
    global _start_time
    if _start_time is None:
        return "0:00:00"
    elapsed = int(time.time() - _start_time)
    hours = elapsed // 3600
    minutes = (elapsed % 3600) // 60
    seconds = elapsed % 60
    return f"{hours}:{minutes:02d}:{seconds:02d}"


# ===== АНИМАЦИИ =====

def animate_progress_bar(text, duration=1.0, width=40):
    """Анимированный прогресс-бар"""
    steps = 50
    for i in range(steps + 1):
        progress = i / steps
        filled = int(width * progress)
        bar = '█' * filled + '░' * (width - filled)
        percent = int(progress * 100)
        
        if percent < 30:
            color = Colors.RED
        elif percent < 70:
            color = Colors.YELLOW
        else:
            color = Colors.GREEN
        
        sys.stdout.write(f'\r  {Colors.GRAY}[{color}{bar}{Colors.GRAY}]{Colors.WHITE} {percent:3d}% {Colors.CYAN}{text}{Colors.RESET}')
        sys.stdout.flush()
        time.sleep(duration / steps)
    
    sys.stdout.write(f'\r  {Colors.GRAY}[{Colors.BRIGHT_GREEN}{"█" * width}{Colors.GRAY}]{Colors.WHITE} 100% {Colors.BRIGHT_GREEN}{text} ✓{Colors.RESET}\n')
    sys.stdout.flush()


def animate_decrypt(final_text, iterations=10):
    """Эффект 'расшифровки' текста"""
    length = len(final_text)
    revealed = [False] * length
    
    for _ in range(iterations):
        output = ""
        for i, char in enumerate(final_text):
            if revealed[i]:
                output += f"{Colors.BRIGHT_GREEN}{char}{Colors.RESET}"
            elif char == ' ':
                output += ' '
            else:
                output += f"{Colors.DARK_GREEN}{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*')}{Colors.RESET}"
        
        for _ in range(length // iterations + 1):
            idx = random.randint(0, length - 1)
            revealed[idx] = True
        
        sys.stdout.write(f'\r  {output}')
        sys.stdout.flush()
        time.sleep(0.05)
    
    sys.stdout.write(f'\r  {Colors.BRIGHT_GREEN}{final_text}{Colors.RESET}\n')
    sys.stdout.flush()


# ===== ЛОГИРОВАНИЕ ЗАПРОСОВ =====

def log_request(method, path, status_code, duration_ms):
    """Логирует HTTP запрос в хакерском стиле"""
    global _request_count
    _request_count += 1
    
    # Цвет статуса
    if status_code < 300:
        status_color = Colors.GREEN
        status_icon = "✓"
    elif status_code < 400:
        status_color = Colors.YELLOW
        status_icon = "→"
    elif status_code < 500:
        status_color = Colors.YELLOW
        status_icon = "⚠"
    else:
        status_color = Colors.RED
        status_icon = "✗"
    
    # Обрезаем длинные пути
    display_path = path[:50] + "..." if len(path) > 50 else path
    
    log = (
        f"{Colors.GRAY}[{get_timestamp()}]{Colors.RESET} "
        f"{Colors.BRIGHT_GREEN}HTTP{Colors.RESET} "
        f"{Colors.WHITE}{method:6}{Colors.RESET} "
        f"{Colors.CYAN}{display_path:53}{Colors.RESET} "
        f"{status_color}{status_icon} {status_code}{Colors.RESET} "
        f"{Colors.GRAY}({duration_ms}ms){Colors.RESET}"
    )
    print(log)


# ===== FLASK MIDDLEWARE =====

class HackerConsoleMiddleware:
    """WSGI middleware для логирования запросов"""
    
    def __init__(self, app):
        self.app = app
    
    def __call__(self, environ, start_response):
        start_time = time.time()
        
        # Перехватываем статус код
        response_status = [None]
        
        def custom_start_response(status, headers, exc_info=None):
            response_status[0] = int(status.split()[0])
            return start_response(status, headers, exc_info)
        
        # Выполняем запрос
        result = self.app(environ, custom_start_response)
        
        # Логируем
        duration_ms = int((time.time() - start_time) * 1000)
        method = environ.get('REQUEST_METHOD', 'GET')
        path = environ.get('PATH_INFO', '/')
        status = response_status[0] or 200
        
        # Пропускаем статические файлы
        if not path.startswith('/static'):
            log_request(method, path, status, duration_ms)
        
        return result


def setup_flask_logging(app):
    """Настраивает Flask для работы с hacker console"""
    
    # Отключаем стандартные логи Flask
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    
    # Добавляем middleware
    app.wsgi_app = HackerConsoleMiddleware(app.wsgi_app)
    
    return app


# ===== STARTUP/SHUTDOWN =====

def show_startup_sequence(host='127.0.0.1', port=5000, base_url='https://kodland.amocrm.ru'):
    """Показать последовательность запуска"""
    global _start_time
    _start_time = time.time()
    
    # Очищаем экран
    print('\033[2J\033[H', end='')
    
    # 🎵 Музыка!
    play_startup_sound()
    
    # Баннер
    print(BANNER)
    time.sleep(0.5)
    
    # Инфо
    print(f"  {Colors.GRAY}{'─' * 70}{Colors.RESET}")
    animate_decrypt("KODLAND SALES DIVISION // SECURE TERMINAL v2.0", iterations=15)
    print(f"  {Colors.GRAY}{'─' * 70}{Colors.RESET}")
    print()
    
    # Загрузка
    steps = [
        ("Initializing core modules", 0.3),
        ("Loading encryption keys", 0.2),
        ("Establishing secure tunnel", 0.4),
        ("Connecting to AmoCRM API", 0.5),
        ("Synchronizing pipelines", 0.3),
        ("Loading user session", 0.2),
        ("Starting Flask server", 0.3),
    ]
    
    print(f"  {Colors.YELLOW}▶ BOOT SEQUENCE INITIATED{Colors.RESET}\n")
    
    for text, duration in steps:
        animate_progress_bar(text, duration, width=35)
        time.sleep(0.05)
    
    print()
    print(f"  {Colors.BRIGHT_GREEN}✓ ALL SYSTEMS OPERATIONAL{Colors.RESET}")
    play_success_sound()
    print()
    
    # URL сервера
    print(f"  {Colors.WHITE}🌐 SERVER READY{Colors.RESET}")
    print(f"  {Colors.GRAY}├─{Colors.RESET} Local:   {Colors.CYAN}http://{host}:{port}{Colors.RESET}")
    print(f"  {Colors.GRAY}├─{Colors.RESET} Network: {Colors.CYAN}http://0.0.0.0:{port}{Colors.RESET}")
    print(f"  {Colors.GRAY}└─{Colors.RESET} Target:  {Colors.YELLOW}{base_url}{Colors.RESET}")
    print()
    print(f"  {Colors.GRAY}{'─' * 70}{Colors.RESET}")
    print(f"  {Colors.DIM}Press Ctrl+C to shutdown // Request logs below{Colors.RESET}")
    print(f"  {Colors.GRAY}{'─' * 70}{Colors.RESET}")
    print()


def show_shutdown_sequence():
    """Показать последовательность выключения"""
    play_shutdown_sound()
    
    print()
    print(f"\n  {Colors.YELLOW}▶ SHUTDOWN SEQUENCE{Colors.RESET}")
    print(f"  {Colors.GRAY}├─{Colors.RESET} Requests handled: {Colors.WHITE}{_request_count}{Colors.RESET}")
    print(f"  {Colors.GRAY}├─{Colors.RESET} Uptime: {Colors.WHITE}{get_uptime()}{Colors.RESET}")
    print(f"  {Colors.GRAY}└─{Colors.RESET} Status: {Colors.RED}OFFLINE{Colors.RESET}")
    print()
    print(f"  {Colors.RED}◉ TERMINAL OFFLINE{Colors.RESET}")
    print(f"  {Colors.GRAY}Session terminated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.RESET}")
    print()


# ===== ТЕСТ =====
if __name__ == "__main__":
    show_startup_sequence()
    
    print(f"\n  {Colors.YELLOW}[TEST MODE] Simulating requests...{Colors.RESET}\n")
    
    # Имитация запросов
    test_requests = [
        ("GET", "/api/status", 200, 15),
        ("GET", "/api/tasks/12263821", 200, 234),
        ("POST", "/api/lead/12345/update", 200, 156),
        ("GET", "/api/pipelines", 200, 89),
        ("POST", "/api/note/123/delete", 401, 45),
        ("GET", "/api/lead/99999", 404, 67),
    ]
    
    for method, path, status, duration in test_requests:
        log_request(method, path, status, duration)
        time.sleep(0.5)
    
    time.sleep(1)
    show_shutdown_sequence()
