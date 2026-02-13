"""
🔐 Модуль авторизации AmoCRM
Управление сессией через cookies с автообновлением и сохранением на диск
"""

import requests
import time
import os
import pickle
from threading import Lock
from typing import Optional

from config import BASE_URL, LOGIN, PASSWORD, SESSION_TIMEOUT

# ===== ГЛОБАЛЬНОЕ СОСТОЯНИЕ СЕССИИ =====

_session: Optional[requests.Session] = None
_last_auth_time: float = 0
_session_lock = Lock()

SESSION_FILE = "session.pkl"


def save_session_to_disk(session: requests.Session):
    """Сохраняет куки сессии на диск"""
    try:
        with open(SESSION_FILE, 'wb') as f:
            data = {
                'cookies': session.cookies,
                'timestamp': time.time()
            }
            pickle.dump(data, f)
        print("💾 Сессия сохранена на диск")
    except Exception as e:
        print(f"⚠️ Не удалось сохранить сессию: {e}")


def load_session_from_disk() -> Optional[requests.Session]:
    """Загружает сессию с диска, если она не протухла"""
    if not os.path.exists(SESSION_FILE):
        return None
        
    try:
        with open(SESSION_FILE, 'rb') as f:
            data = pickle.load(f)
            
        cookies = data.get('cookies')
        timestamp = data.get('timestamp', 0)
        
        # Проверяем срок жизни
        age = time.time() - timestamp
        if age > SESSION_TIMEOUT:
            print("⚠️ Сохраненная сессия устарела")
            return None
            
        session = requests.Session()
        session.cookies.update(cookies)
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        
        print(f"📂 Загружена сессия с диска (возраст: {int(age)} сек)")
        return session, timestamp
    except Exception as e:
        print(f"⚠️ Ошибка загрузки сессии: {e}")
        return None


def is_session_valid() -> bool:
    """Проверяет, валидна ли текущая сессия"""
    global _session, _last_auth_time
    
    if _session is None:
        return False
    
    elapsed = time.time() - _last_auth_time
    return elapsed < SESSION_TIMEOUT


def authorize(force: bool = False) -> Optional[requests.Session]:
    """
    Авторизуется в AmoCRM и возвращает сессию.
    """
    global _session, _last_auth_time
    
    # Быстрая проверка без блокировки
    if not force and is_session_valid():
        return _session
    
    with _session_lock:
        # Повторная проверка
        if not force and is_session_valid():
            return _session
            
        # Попытка загрузить с диска (только если не force)
        if not force and _session is None:
            loaded = load_session_from_disk()
            if loaded:
                _session, _last_auth_time = loaded
                return _session
        
        print("🔐 Авторизация в AmoCRM...")
        
        if not LOGIN or not PASSWORD:
            print("❌ Не заданы LOGIN и PASSWORD")
            return None
        
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        
        try:
            # 1. Получаем CSRF токен
            r = session.get(f"{BASE_URL}/", timeout=10)
            csrf_token = session.cookies.get('csrf_token')
            
            if not csrf_token:
                print("❌ Не удалось получить CSRF токен")
                return None
            
            # 2. Авторизуемся
            auth_data = {
                "csrf_token": csrf_token,
                "username": LOGIN,
                "password": PASSWORD,
                "temporary_auth": "N"
            }
            
            auth_headers = {
                "Content-Type": "application/json",
                "X-Requested-With": "XMLHttpRequest",
                "Origin": BASE_URL,
                "Referer": f"{BASE_URL}/"
            }
            
            r = session.post(
                f"{BASE_URL}/oauth2/authorize",
                json=auth_data,
                headers=auth_headers,
                timeout=10
            )
            
            if r.status_code == 200:
                print("✅ Авторизация успешна!")
                _session = session
                _last_auth_time = time.time()
                save_session_to_disk(_session) # Сохраняем!
                return session
            else:
                print(f"❌ Ошибка авторизации: {r.status_code}")
                return None
                
        except requests.RequestException as e:
            print(f"❌ Ошибка сети при авторизации: {e}")
            return None


def get_session() -> Optional[requests.Session]:
    """Возвращает текущую сессию"""
    if is_session_valid():
        return _session
    return authorize()


def invalidate_session():
    """Принудительно инвалидирует сессию"""
    global _session, _last_auth_time
    
    with _session_lock:
        _session = None
        _last_auth_time = 0
        # Удаляем файл сессии
        if os.path.exists(SESSION_FILE):
            try:
                os.remove(SESSION_FILE)
            except:
                pass


def get_session_info() -> dict:
    """Возвращает информацию о текущей сессии"""
    global _session, _last_auth_time
    
    if _session is None:
        return {
            "active": False,
            "age_seconds": None,
            "expires_in": None
        }
    
    age = int(time.time() - _last_auth_time)
    expires_in = max(0, SESSION_TIMEOUT - age)
    
    return {
        "active": True,
        "age_seconds": age,
        "expires_in": expires_in,
        "base_url": BASE_URL
    }


def check_credentials(login: str, password: str) -> bool:
    return login == LOGIN and password == PASSWORD