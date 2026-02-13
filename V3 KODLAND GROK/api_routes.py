"""
🌐 API Routes — Flask Blueprint
Все HTTP эндпоинты приложения
"""

import os
import json
import re
import threading
from datetime import datetime
from flask import Blueprint, render_template, jsonify, request

from config import BASE_URL, EMPLOYEES_FILE, CURRENT_USER_ID
from amocrm import get_session
from amocrm.auth import get_session_info
from amocrm.api import get_api, AmoCRMError


bp = Blueprint('api', __name__)

# Блокировка для безопасной записи в файл при одновременных запросах
file_lock = threading.Lock()


# ===== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ =====

def load_employees():
    """Загружает список сотрудников из файла (потокобезопасно)"""
    if not os.path.exists(EMPLOYEES_FILE):
        return []
        
    with file_lock:
        try:
            with open(EMPLOYEES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []


def save_employees(employees):
    """Сохраняет список сотрудников в файл (потокобезопасно)"""
    with file_lock:
        with open(EMPLOYEES_FILE, 'w', encoding='utf-8') as f:
            json.dump(employees, f, ensure_ascii=False, indent=2)


def extract_lead_id(url_or_id):
    """Извлекает ID сделки из ссылки или возвращает как есть"""
    if not url_or_id:
        return None
    if str(url_or_id).isdigit():
        return str(url_or_id)
    match = re.search(r'/leads/detail/(\d+)', str(url_or_id))
    if match:
        return match.group(1)
    return None


# ===== СТРАНИЦЫ =====

@bp.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')


@bp.route('/card')
def lead_card_page():
    """Страница карточки сделки"""
    return render_template('lead_card.html')


# ===== СТАТУС =====

@bp.route('/api/status')
def api_status():
    """Проверка статуса подключения"""
    session_info = get_session_info()
    return jsonify({
        "connected": session_info["active"],
        "base_url": BASE_URL,
        "session_age": session_info.get("age_seconds"),
        "expires_in": session_info.get("expires_in")
    })


# ===== СОТРУДНИКИ =====

@bp.route('/api/employees', methods=['GET'])
def get_employees():
    """Получить список сотрудников"""
    employees = load_employees()
    return jsonify(employees)


@bp.route('/api/employees', methods=['POST'])
def add_employee():
    """Добавить сотрудника"""
    data = request.json
    user_id = data.get('user_id', '').strip()
    name = data.get('name', '').strip()
    
    if not user_id:
        return jsonify({"error": "ID не может быть пустым"}), 400
    
    # Загружаем внутри лока, чтобы избежать гонки
    employees = load_employees()
    
    # Проверяем дубликат
    if any(emp['user_id'] == user_id for emp in employees):
        return jsonify({"error": "Этот сотрудник уже добавлен"}), 400
    
    api = get_api()
    
    try:
        # Пробуем получить задачи для проверки существования
        result = api.get_user_tasks(user_id)
        tasks_count = result.get("count", 0)
        expired_count = result.get("expired_count", 0)
    except AmoCRMError as e:
        return jsonify({"error": f"Пользователь не найден: {e}"}), 400
    
    # Добавляем сотрудника
    new_employee = {
        "user_id": user_id,
        "name": name or f"ID: {user_id}",
        "tasks_count": tasks_count,
        "expired_count": expired_count,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    employees.append(new_employee)
    save_employees(employees)
    
    return jsonify(new_employee)


@bp.route('/api/employees/<user_id>', methods=['DELETE'])
def delete_employee(user_id):
    """Удалить сотрудника"""
    employees = load_employees()
    employees = [emp for emp in employees if emp['user_id'] != user_id]
    save_employees(employees)
    return jsonify({"success": True})


@bp.route('/api/employees/<user_id>', methods=['PATCH'])
def update_employee(user_id):
    """Обновить данные сотрудника"""
    data = request.json
    employees = load_employees()
    
    for emp in employees:
        if emp['user_id'] == user_id:
            if 'name' in data:
                emp['name'] = data['name']
            break
    
    save_employees(employees)
    return jsonify({"success": True})


# ===== ЗАДАЧИ =====

@bp.route('/api/tasks/<user_id>', methods=['GET'])
def get_tasks(user_id):
    """Получить задачи сотрудника"""
    api = get_api()
    
    try:
        result = api.get_user_tasks(user_id)
        return jsonify(result)
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/refresh_all', methods=['POST'])
def refresh_all():
    """Обновить данные для всех сотрудников"""
    employees = load_employees()
    api = get_api()
    
    for emp in employees:
        try:
            result = api.get_user_tasks(emp['user_id'])
            emp['tasks_count'] = result.get('count', 0)
            emp['expired_count'] = result.get('expired_count', 0)
            emp['last_updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except AmoCRMError:
            pass  # Пропускаем ошибки
    
    save_employees(employees)
    return jsonify(employees)


@bp.route('/api/complete_task', methods=['POST'])
def complete_task():
    """Завершить задачу"""
    data = request.json
    task_id = data.get('task_id')
    lead_id = data.get('lead_id')
    result_text = data.get('result', '')
    
    if not task_id or not lead_id:
        return jsonify({"error": "Не указан task_id или lead_id"}), 400
    
    api = get_api()
    
    try:
        success = api.complete_task(task_id, lead_id, result_text)
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось завершить задачу"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


# ===== СДЕЛКИ =====

@bp.route('/api/lead/<lead_id>')
def get_lead(lead_id):
    """Получить полные данные сделки"""
    api = get_api()
    
    try:
        data = api.get_lead_full(int(lead_id))
        return jsonify(data)
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 404


@bp.route('/api/lead/<lead_id>/update', methods=['POST'])
def update_lead(lead_id):
    """Обновить данные сделки"""
    data = request.json
    api = get_api()
    
    try:
        success = api.update_lead(int(lead_id), data)
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось обновить сделку"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


# ===== КОНТАКТЫ =====

@bp.route('/api/contact/<contact_id>/update', methods=['POST'])
def update_contact(contact_id):
    """Обновить данные контакта"""
    data = request.json
    lead_id = data.get("lead_id")
    api = get_api()
    
    try:
        success = api.update_contact(int(contact_id), data, lead_id)
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось обновить контакт"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


# ===== ПРИМЕЧАНИЯ =====

@bp.route('/api/lead/<lead_id>/note', methods=['POST'])
def add_note(lead_id):
    """Добавить примечание"""
    data = request.json
    text = data.get("text", "")
    
    if not text:
        return jsonify({"error": "Текст примечания не может быть пустым"}), 400
    
    api = get_api()
    
    try:
        result = api.add_note(int(lead_id), text)
        if result is not None:
            return jsonify({"success": True, "response": result})
        return jsonify({"error": "Не удалось добавить примечание"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/note/<note_id>/edit', methods=['POST'])
def edit_note(note_id):
    """Редактировать примечание"""
    data = request.json
    lead_id = data.get("lead_id")
    text = data.get("text", "")
    
    api = get_api()
    
    try:
        success = api.edit_note(int(note_id), text, int(lead_id))
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось отредактировать примечание"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/note/<note_id>/delete', methods=['POST'])
def delete_note(note_id):
    """Удалить примечание"""
    data = request.json
    lead_id = data.get("lead_id")
    
    api = get_api()
    
    try:
        success = api.delete_note(int(note_id), int(lead_id))
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось удалить примечание"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/note/<int:note_id>/pin', methods=['POST'])
def pin_note(note_id):
    """Закрепить/открепить примечание"""
    data = request.json
    pinned = data.get("pinned", False)
    
    api = get_api()
    
    try:
        success = api.pin_note(note_id, pinned)
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось закрепить примечание"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


# ===== ТЕГИ =====

@bp.route('/api/tags')
def get_tags():
    """Получить все теги"""
    api = get_api()
    
    try:
        tags = api.get_tags()
        return jsonify({"tags": tags})
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/lead/<int:lead_id>/tags', methods=['POST'])
def update_lead_tags(lead_id):
    """Обновить теги сделки"""
    data = request.json
    tags = data.get("tags", [])
    
    api = get_api()
    
    try:
        success = api.update_lead_tags(lead_id, tags)
        if success:
            return jsonify({"success": True})
        return jsonify({"error": "Не удалось обновить теги"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


# ===== СПРАВОЧНИКИ =====

@bp.route('/api/pipelines')
def get_pipelines():
    """Получить воронки и стадии"""
    api = get_api()
    
    try:
        pipelines = api.get_pipelines()
        return jsonify(pipelines)
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/managers')
def get_managers():
    """Получить список менеджеров"""
    api = get_api()
    
    try:
        users = api.get_users()
        return jsonify(users)
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/custom_field/<int:field_id>')
def get_custom_field(field_id):
    """Получить enum-значения кастомного поля"""
    api = get_api()
    
    try:
        field = api.get_custom_field(field_id)
        return jsonify(field)
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/current_user')
def get_current_user():
    """Получить текущего авторизованного пользователя"""
    api = get_api()
    
    try:
        account = api.get_current_user()
        return jsonify({
            "account": account,
            "current_user_id": account.get("current_user_id")
        })
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/tasks/reassign', methods=['POST'])
def reassign_tasks():
    """Массовая смена ответственного у задач"""
    data = request.json
    task_ids = data.get('task_ids', [])
    responsible_user_id = data.get('responsible_user_id')
    
    if not task_ids:
        return jsonify({"error": "Не указаны задачи"}), 400
    
    if not responsible_user_id:
        return jsonify({"error": "Не указан ответственный"}), 400
    
    api = get_api()
    
    try:
        success = api.reassign_tasks(task_ids, int(responsible_user_id))
        if success:
            return jsonify({"success": True, "count": len(task_ids)})
        return jsonify({"error": "Не удалось сменить ответственного"}), 500
    except AmoCRMError as e:
        return jsonify({"error": str(e)}), 500