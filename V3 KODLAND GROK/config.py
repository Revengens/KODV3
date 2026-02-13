"""
⚙️ Конфигурация AmoCRM Light Client
Все настройки, константы полей и ID в одном месте
"""

import os
import json

# ===== ЗАГРУЗКА CONFIG.JSON =====

CONFIG_FILE = "config.json"
EMPLOYEES_FILE = "employees.json"

def load_json_config():
    """Загружает config.json"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

_config = load_json_config()
_amocrm = _config.get("amocrm", {})
_auth = _amocrm.get("auth", {})
_settings = _config.get("settings", {})


# ===== ОСНОВНЫЕ НАСТРОЙКИ =====

# AmoCRM подключение
BASE_URL = os.getenv("AMOCRM_URL", _amocrm.get("base_url", "https://kodland.amocrm.ru"))
ACCOUNT_ID = _amocrm.get("account_id", "21075490")

# Авторизация
LOGIN = os.getenv("AMOCRM_LOGIN", _auth.get("login", ""))
PASSWORD = os.getenv("AMOCRM_PASSWORD", _auth.get("password", ""))
SESSION_TIMEOUT = _auth.get("session_timeout", 1800)  # 30 минут

# Приложение
AUTO_REFRESH_INTERVAL = _settings.get("auto_refresh_interval", 30000)
DEFAULT_THEME = _settings.get("default_theme", "dark")
DEBUG_MODE = os.getenv("DEBUG", "false").lower() == "true"


# ===== ТЕКУЩИЙ ПОЛЬЗОВАТЕЛЬ =====
# Меняется при передаче софта другому менеджеру

CURRENT_USER_ID = "12263821"
CURRENT_USER_NAME = "Алина Иванова"


# ===== ВОРОНКИ И СТАТУСЫ =====

class Pipeline:
    """Онлайн воронка"""
    ID = 1292188
    NAME = "Онлайн Воронка"
    
    class Status:
        DISTRIBUTION = 42029172        # Распределение
        NOT_REACHED_M1 = 22302139      # не дозвонились М1
        CONTACT = 21658573             # Связаться
        RESERVE_M1 = 66255713          # Резерв М1
        BOOKED_MK = 21075499           # Записан на МК
        MK_CONFIRMED = 21075502        # Посещение мк подтверждено
        MK_CONFIRMED_15MIN = 65675621  # МК Подтвержден (15 мин)
        NO_SHOW = 40679499             # Невыход на МК
        BACKLOG_NO_SHOW = 64746789     # Бэклог НЕВЫХОДОВ
        VISITED_MK = 21075505          # Посетил МК
        BACKLOG_BEFORE = 64683365      # Бэклог до записи
        SUCCESS = 142                  # Успешно реализовано
        CLOSED = 143                   # Закрыто и не реализовано


# ===== ID КАСТОМНЫХ ПОЛЕЙ (СДЕЛКА) =====

class LeadField:
    """ID полей сделки — константы аккаунта Kodland"""
    
    # Ребёнок
    CHILD_NAME = 307273           # (Child Name) Имя Ребенка
    CHILD_LAST_NAME = 307275      # (Child Last name) Фамилия Ребенка
    CHILD_AGE = 307399            # (Child Age) Возраст ребенка
    CHILD_PHONE = 712108          # (Child's phone) Тел. Ребенка
    CHILD_GENDER = 1298778        # Child gender
    DATE_OF_BIRTH = 682089        # (Date of birth) Дата рождения
    
    # Мастер-класс
    MK_DATE = 307355              # (MK Date) Дата МК
    MK_TIME = 310321              # (MK Time) Время МК
    MK_DATETIME = 1299602         # (Date and time MC) Дата и время МК
    MK_AREA = 320185              # (MK Area) Площадка МК
    
    # Первое занятие
    FIRST_LESSON_DATE = 307415    # (Date of 1-st lesson) Дата первого занятия
    FIRST_LESSON_TIME = 320311    # (Time of 1-st lesson) Время первого занятия
    FIRST_LESSON_DATETIME = 1304222  # (Datetime of 1st lesson)
    LESSON_AREA = 320313          # (Lesson Area) Адрес площадки
    
    # Статусы и причины
    REASON_OF_RESERVE = 307511    # (Reason of reserve) Причина переноса в резерв
    REASON_OF_REJECT = 716874     # (Reason of reject) Причина отказа
    REASON_OF_NON_ATTENDANCE = 1307032  # Reason of non-attendance
    
    # Подтверждения
    CONFIRMED_1H = 1299574        # (Confirmed TC 1 hour prior)
    CONFIRMED_24H = 1299576       # (Confirmed TC 24 hours prior)
    CONFIRMED_AUTOBOOKING = 1307956  # Подтвердил Автобукинг (М1 Запись)
    
    # Контакт
    HAS_WHATSAPP = 1300688        # Есть WhatsApp?
    MSK_DIFFERENCE = 1283914      # (Difference from MSK) Разница с МСК
    TIMEZONE = 1282490            # (Timezone) Час. пояс
    TIMEZONE_OFFSET = 1303884     # (Client Timezone Offset) в секундах
    
    # Курс и группа
    COURSE = 716280               # (Course) Курс
    GROUP = 394425                # (Group) Группа
    TRACK = 1300172               # (Track) Трек
    DEMAND = 711994               # (Demand) Потребность
    
    # Оплата
    MONTHLY_TUITION = 583009      # (Monthly tuition) Ежемесячная сумма
    PAYMENT_LINK = 665817         # (Payment link) Ссылка на оплату
    CURRENCY = 1282056            # (Сurrency) Валюта
    
    # UTM
    UTM_SOURCE = 310803
    UTM_MEDIUM = 310805
    UTM_CAMPAIGN = 310807
    UTM_CONTENT = 310809
    UTM_TERM = 310811
    UTM_REFERRER = 680229
    
    # Прочее
    COMMENTS = 318535             # (Comments) Комментарии
    MISSED_CALLS = 1281830        # (Number of missed calls)
    LAST_TOUCH_DATE = 1281832     # Дата послед. касания
    BOOKING_ID = 1299864          # BOOKING_ID
    CALL_RESULT = 1300032         # (Call result) Результат звонка
    ZOOM_LINK = 1301448           # Zoom link
    PROMO_CODE = 1304208          # (Promocode) Промокод


# ===== ID ПОЛЕЙ КОНТАКТА =====

class ContactField:
    """ID полей контакта"""
    PHONE = 306207                # Телефон (мультиполе)
    EMAIL = 306209                # Email (мультиполе)


# ===== ENUM ЗНАЧЕНИЯ =====

class PhoneType:
    """Типы телефонов (enum_id для поля 306207)"""
    WORK = 602721
    MOBILE = 602725
    HOME = 602729
    OTHER = 602731


class EmailType:
    """Типы email (enum_id для поля 306209)"""
    WORK = 602733
    PRIVATE = 602735
    OTHER = 602737


class WhatsAppEnum:
    """Enum для поля "Есть WhatsApp?" (1300688)"""
    YES = 1353868
    NO = 1353870


# ===== ТИПЫ СУЩНОСТЕЙ =====

class EntityType:
    """Типы сущностей AmoCRM"""
    CONTACT = 1
    LEAD = 2
    COMPANY = 3
    TASK = 4


# ===== ТИПЫ ЗАДАЧ =====

class TaskType:
    """Типы задач"""
    CALL = 1       # Звонок
    MEETING = 2    # Встреча
    EMAIL = 3      # Письмо


# ===== TELEGRAM BOT =====

BOT_TOKEN = "7444175044:AAFU9aTRodMNPWEhJx3pioG6rrT5Zh_T9Is"
BOT_AUTHORIZED_USERS_FILE = "bot_authorized_users.json"


# ===== ВАЛИДАЦИЯ =====

def validate_config():
    """Проверяет наличие обязательных настроек"""
    errors = []
    
    if not LOGIN:
        errors.append("Не задан AMOCRM_LOGIN")
    if not PASSWORD:
        errors.append("Не задан AMOCRM_PASSWORD")
    if not BASE_URL:
        errors.append("Не задан BASE_URL")
    
    return errors


if __name__ == "__main__":
    # Тест конфигурации
    print("=== AmoCRM Light Client Config ===")
    print(f"BASE_URL: {BASE_URL}")
    print(f"LOGIN: {LOGIN[:3]}***" if LOGIN else "LOGIN: NOT SET")
    print(f"CURRENT_USER: {CURRENT_USER_NAME} (ID: {CURRENT_USER_ID})")
    print(f"Pipeline: {Pipeline.NAME} (ID: {Pipeline.ID})")
    
    errors = validate_config()
    if errors:
        print("\n⚠️ Ошибки конфигурации:")
        for e in errors:
            print(f"  - {e}")
    else:
        print("\n✅ Конфигурация OK")
