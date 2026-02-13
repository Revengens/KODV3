"""
📡 AmoCRM API Client
Все методы для работы с AmoCRM (чтение и запись)
"""

import time
import random
import string
import logging
from typing import Optional, Dict, List, Any

import requests
from concurrent.futures import ThreadPoolExecutor

from config import BASE_URL, EntityType, ContactField, PhoneType, EmailType
from .auth import get_session, authorize, invalidate_session
from .decorators import safe_api_request


class AmoCRMError(Exception):
    """Базовая ошибка AmoCRM API"""
    pass


class AuthError(AmoCRMError):
    """Ошибка авторизации"""
    pass


class AmoCRMAPI:
    """
    Клиент для работы с AmoCRM API.
    """
    
    _cache = {}
    _cache_ttl = 300  # секунд
    
    def __init__(self):
        self.base_url = BASE_URL
    
    def _get_cached(self, key: str):
        if key in self._cache:
            data, timestamp = self._cache[key]
            if time.time() - timestamp < self._cache_ttl:
                return data
        return None
    
    def _set_cached(self, key: str, data):
        self._cache[key] = (data, time.time())
    
    def _get_session(self) -> requests.Session:
        session = get_session()
        if not session:
            raise AuthError("Не удалось получить сессию AmoCRM")
        return session
    
    def _request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        retry_on_401: bool = True
    ) -> requests.Response:
        """
        Выполняет HTTP запрос с обработкой ошибок и логированием.
        """
        session = self._get_session()
        url = f"{self.base_url}{endpoint}"
        
        default_headers = {"X-Requested-With": "XMLHttpRequest"}
        if headers:
            default_headers.update(headers)
        
        try:
            response = session.request(
                method=method,
                url=url,
                data=data,
                json=json_data,
                params=params,
                headers=default_headers,
                timeout=15
            )
            
            # При 401 пробуем переавторизоваться
            if response.status_code == 401 and retry_on_401:
                logging.warning(f"Got 401 on {endpoint}, refreshing session...")
                invalidate_session()
                new_session = authorize(force=True)
                if new_session:
                    return self._request(
                        method, endpoint, data, json_data, 
                        params, headers, retry_on_401=False
                    )
            
            # Логируем тело ответа при ошибках (кроме 404, это часто норма)
            if response.status_code >= 400 and response.status_code != 404:
                logging.error(f"API Error {response.status_code} on {endpoint}")
                logging.error(f"Response body: {response.text[:1000]}") 
            
            return response
            
        except requests.RequestException as e:
            logging.error(f"Network error on {endpoint}: {e}")
            raise AmoCRMError(f"Ошибка сети: {e}")
    
    # ==================== ЧТЕНИЕ (API v4) ====================
    
    @safe_api_request("Ошибка получения сделки")
    def get_lead(self, lead_id: int) -> Dict:
        r = self._request(
            "GET", 
            f"/api/v4/leads/{lead_id}",
            params={"with": "contacts,catalog_elements,loss_reason"}
        )
        
        if r.status_code == 404:
            raise AmoCRMError(f"Сделка {lead_id} не найдена")
        
        if r.status_code != 200:
            raise AmoCRMError(f"Ошибка получения сделки: {r.status_code}")
        
        return r.json()
    
    @safe_api_request("Ошибка получения полных данных сделки")
    def get_lead_full(self, lead_id: int) -> Dict:
        lead = self.get_lead(lead_id)
        
        contact_id = None
        contacts = lead.get("_embedded", {}).get("contacts", [])
        if contacts:
            contact_id = contacts[0].get("id")
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_contact = executor.submit(self.get_contact, contact_id) if contact_id else None
            future_tasks = executor.submit(self.get_lead_tasks, lead_id)
            future_notes = executor.submit(self.get_lead_notes, lead_id)
            future_pinned = executor.submit(self.get_pinned_note_ids, lead_id)
            
            contact = future_contact.result() if future_contact else None
            tasks = future_tasks.result()
            notes = future_notes.result()
            pinned_ids = future_pinned.result()
        
        for note in notes:
            note["pinned"] = note.get("id") in pinned_ids
        
        return {
            "lead": lead,
            "contact": contact,
            "tasks": tasks,
            "notes": notes
        }
    
    @safe_api_request("Ошибка получения контакта")
    def get_contact(self, contact_id: int) -> Optional[Dict]:
        r = self._request("GET", f"/api/v4/contacts/{contact_id}")
        if r.status_code == 200:
            return r.json()
        return None
    
    @safe_api_request("Ошибка получения задач сделки")
    def get_lead_tasks(self, lead_id: int) -> List[Dict]:
        r = self._request(
            "GET",
            "/api/v4/tasks",
            params={"filter[entity_id]": lead_id, "filter[entity_type]": "leads"}
        )
        if r.status_code == 200:
            return r.json().get("_embedded", {}).get("tasks", [])
        return []
    
    @safe_api_request("Ошибка получения примечаний")
    def get_lead_notes(self, lead_id: int, limit: int = 50) -> List[Dict]:
        r = self._request(
            "GET",
            f"/api/v4/leads/{lead_id}/notes",
            params={"limit": limit}
        )
        if r.status_code == 200:
            return r.json().get("_embedded", {}).get("notes", [])
        return []
    
    @safe_api_request("Ошибка получения задач пользователя")
    def get_user_tasks(self, user_id: str) -> Dict:
        r = self._request(
            "POST",
            "/ajax/todo/list/",
            data={
                "page": "1",
                "need_filter": "Y",
                "filter[main_user][]": user_id,
                "useFilter": "y"
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.base_url}/todo/list/?filter%5Bmain_user%5D%5B%5D={user_id}&useFilter=y"
            }
        )
        
        if r.status_code != 200:
            raise AmoCRMError(f"Ошибка получения задач: {r.status_code}")
        
        try:
            response_json = r.json()
        except Exception:
            logging.error(f"JSON Decode Error in get_user_tasks. Response: {r.text[:500]}")
            raise AmoCRMError("Ошибка разбора ответа от AmoCRM")

        tasks = response_json.get("response", {}).get("items", [])
        
        formatted_tasks = []
        expired_count = 0
        
        for task in tasks:
            is_expired = task.get("expired", False)
            if is_expired:
                expired_count += 1
            
            formatted_tasks.append({
                "id": task.get("id"),
                "lead_id": task.get("object", {}).get("id"),
                "lead_name": task.get("object", {}).get("name", "—"),
                "task_text": task.get("name", {}).get("text", "—"),
                "date": task.get("creator", {}).get("date", "—"),
                "responsible": task.get("responsible", "—"),
                "expired": is_expired,
                "task_type": task.get("task_type", {}).get("type_name", "—"),
                "task_type_id": task.get("task_type", {}).get("id"),
                "lead_url": f"{self.base_url}{task.get('object', {}).get('url', '')}"
            })
        
        formatted_tasks.sort(key=lambda x: (not x['expired'], x.get('date') or ''))
        
        return {
            "tasks": formatted_tasks,
            "count": len(formatted_tasks),
            "expired_count": expired_count
        }
    
    @safe_api_request("Ошибка получения воронок")
    def get_pipelines(self) -> Dict:
        cached = self._get_cached("pipelines")
        if cached: return cached
        
        r = self._request("GET", "/api/v4/leads/pipelines")
        if r.status_code != 200:
            raise AmoCRMError(f"Ошибка получения воронок: {r.status_code}")
        
        data = r.json()
        self._set_cached("pipelines", data)
        return data
    
    @safe_api_request("Ошибка получения пользователей")
    def get_users(self) -> List[Dict]:
        cached = self._get_cached("users")
        if cached: return cached
        
        r = self._request("POST", "/ajax/get_managers_with_group/")
        if r.status_code == 200:
            data = r.json()
            self._set_cached("users", data)
            return data
        
        r = self._request("GET", "/api/v4/users", params={"limit": 250})
        if r.status_code == 200:
            data = r.json()
            self._set_cached("users", data)
            return data
        return []
    
    @safe_api_request("Ошибка получения кастомного поля")
    def get_custom_field(self, field_id: int) -> Dict:
        cache_key = f"custom_field_{field_id}"
        cached = self._get_cached(cache_key)
        if cached: return cached
        
        r = self._request("GET", f"/api/v4/leads/custom_fields/{field_id}")
        if r.status_code != 200:
            raise AmoCRMError(f"Ошибка получения поля {field_id}: {r.status_code}")
        
        data = r.json()
        self._set_cached(cache_key, data)
        return data
    
    @safe_api_request("Ошибка получения тегов")
    def get_tags(self) -> List[Dict]:
        cached = self._get_cached("tags")
        if cached: return cached
        
        r = self._request("GET", "/ajax/v3/leads/tags/", params={"limit": -1})
        if r.status_code == 200:
            data = r.json().get("_embedded", {}).get("items", [])
            self._set_cached("tags", data)
            return data
        return []
    
    @safe_api_request("Ошибка получения текущего пользователя")
    def get_current_user(self) -> Dict:
        r = self._request("GET", "/api/v4/account", params={"with": "amojo_id,users_groups"})
        if r.status_code != 200:
            raise AmoCRMError(f"Ошибка получения аккаунта: {r.status_code}")
        return r.json()
    
    # ==================== ЗАПИСЬ (AJAX API) ====================
    
    @safe_api_request("Ошибка обновления сделки")
    def update_lead(self, lead_id: int, data: Dict) -> bool:
        ajax_data = {"ID": str(lead_id)}
        if "status_id" in data: ajax_data["lead[STATUS]"] = str(data["status_id"])
        if "pipeline_id" in data: ajax_data["lead[PIPELINE_ID]"] = str(data["pipeline_id"])
        if "responsible_user_id" in data: ajax_data["lead[MAIN_USER]"] = str(data["responsible_user_id"])
        if "name" in data: ajax_data["lead[NAME]"] = data["name"]
        
        if "custom_fields" in data:
            for field_id, value in data["custom_fields"].items():
                ajax_data[f"CFV[{field_id}]"] = str(value) if value else ""
        
        r = self._request(
            "POST",
            "/ajax/leads/detail/",
            data=ajax_data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.base_url}/leads/detail/{lead_id}"
            }
        )
        return r.status_code == 200
    
    @safe_api_request("Ошибка обновления тегов")
    def update_lead_tags(self, lead_id: int, tags: List[Dict]) -> bool:
        formatted_tags = []
        for t in tags:
            if isinstance(t, dict):
                formatted_tags.append({"id": t.get("id"), "name": t.get("name", ""), "deleted": False})
            else:
                formatted_tags.append({"id": t, "deleted": False})
        
        r = self._request("PATCH", "/ajax/v3/leads", json_data=[{"id": lead_id, "tags": formatted_tags}])
        return r.status_code in [200, 202]
    
    @safe_api_request("Ошибка обновления контакта")
    def update_contact(self, contact_id: int, data: Dict, lead_id: Optional[int] = None) -> bool:
        ajax_data = {
            "ID": str(contact_id),
            "ELEMENT_TYPE": "1",
            "MAIN_ID": str(lead_id) if lead_id else ""
        }
        if "first_name" in data: ajax_data["contact[FIRST_NAME]"] = data["first_name"]
        if "last_name" in data: ajax_data["contact[LAST_NAME]"] = data.get("last_name", "")
        
        if "phones" in data:
            for phone in data["phones"]:
                key = phone.get("key", self._generate_multifield_key())
                ajax_data[f"CFV[{ContactField.PHONE}][{key}][DESCRIPTION]"] = str(phone.get("enum_id", PhoneType.WORK))
                ajax_data[f"CFV[{ContactField.PHONE}][{key}][VALUE]"] = phone.get("value", "")
        
        if "emails" in data:
            for email in data["emails"]:
                key = email.get("key", self._generate_multifield_key())
                ajax_data[f"CFV[{ContactField.EMAIL}][{key}][DESCRIPTION]"] = str(email.get("enum_id", EmailType.WORK))
                ajax_data[f"CFV[{ContactField.EMAIL}][{key}][VALUE]"] = email.get("value", "")
        
        r = self._request(
            "POST",
            "/ajax/contacts/detail/",
            data=ajax_data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.base_url}/leads/detail/{lead_id}" if lead_id else ""
            }
        )
        return r.status_code == 200
    
    @staticmethod
    def _generate_multifield_key(length: int = 10) -> str:
        return ''.join(random.choices(string.ascii_letters, k=length))
    
    @safe_api_request("Ошибка добавления примечания")
    def add_note(self, lead_id: int, text: str) -> Optional[Dict]:
        if not text: raise AmoCRMError("Текст примечания не может быть пустым")
        now = int(time.time())
        r = self._request(
            "POST",
            f"/private/notes/edit2.php?parent_element_id={lead_id}&parent_element_type=2",
            data={
                "DATE_CREATE": str(now),
                "ACTION": "ADD_NOTE",
                "BODY": text,
                "ELEMENT_ID": str(lead_id),
                "ELEMENT_TYPE": str(EntityType.LEAD),
                "msec_created_at": f"{now}.0"
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.base_url}/leads/detail/{lead_id}"
            }
        )
        return r.json() if r.text and r.status_code == 200 else None
    
    @safe_api_request("Ошибка редактирования примечания")
    def edit_note(self, note_id: int, text: str, lead_id: int) -> bool:
        r = self._request(
            "POST",
            f"/private/notes/edit2.php?parent_element_id={lead_id}&parent_element_type=2",
            data={"ID": str(note_id), "ACTION": "EDIT_NOTE", "BODY": text},
            headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        )
        return r.status_code == 200
    
    @safe_api_request("Ошибка удаления примечания")
    def delete_note(self, note_id: int, lead_id: int) -> bool:
        r = self._request(
            "POST",
            f"/private/notes/edit2.php?parent_element_id={lead_id}&parent_element_type=2",
            data={"ID": str(note_id), "ACTION": "NOTE_DELETE"},
            headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        )
        return r.status_code == 200
    
    @safe_api_request("Ошибка закрепления примечания")
    def pin_note(self, note_id: int, pinned: bool = True) -> bool:
        r = self._request("PATCH", f"/ajax/v3/notes/{note_id}", json_data={"pinned": pinned})
        return r.status_code == 200
    
    @safe_api_request("Ошибка получения закрепленных примечаний")
    def get_pinned_note_ids(self, lead_id: int) -> set:
        r = self._request("GET", f"/ajax/v3/leads/{lead_id}/events_timeline", params={"limit": 100})
        pinned_ids = set()
        if r.status_code == 200:
            data = r.json()
            items = data.get("_embedded", {}).get("items", [])
            for item in items:
                if item.get("type") == 27 and item.get("pinned") is True:
                    note_id = item.get("note_id")
                    if note_id: pinned_ids.add(note_id)
        return pinned_ids
    
    @safe_api_request("Ошибка завершения задачи")
    def complete_task(self, task_id: int, lead_id: int, result_text: str = "") -> bool:
        r = self._request(
            "POST",
            f"/private/notes/edit2.php?parent_element_id={lead_id}&parent_element_type=2",
            data={
                "ID": str(task_id),
                "ACTION": "COMPLETE_TASK",
                "result": result_text,
                "ELEMENT_ID": str(lead_id),
                "ELEMENT_TYPE": str(EntityType.LEAD)
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.base_url}/leads/detail/{lead_id}"
            }
        )
        return r.status_code == 200

    @safe_api_request("Ошибка создания задачи")
    def add_task(
        self,
        lead_id: int,
        text: str,
        responsible_user_id: int,
        task_type: int = 1,  # 1=звонок
        due_timestamp: Optional[int] = None,
        duration: int = 1800
    ) -> Optional[Dict]:
        """
        Создаёт задачу для сделки.
        """
        if due_timestamp is None:
            due_timestamp = int(time.time()) + 86400  # +1 день
        
        r = self._request(
            "POST",
            f"/private/notes/edit2.php?parent_element_id={lead_id}&parent_element_type=2",
            data={
                "ACTION": "ADD_TASK",
                "BODY": text,
                "MAIN_USER": str(responsible_user_id),
                "TASK_TYPE": str(task_type),
                "END_DATE": str(due_timestamp),
                "ELEMENT_ID": str(lead_id),
                "ELEMENT_TYPE": str(EntityType.LEAD),
                "DURATION": str(duration)
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.base_url}/leads/detail/{lead_id}"
            }
        )
        
        if r.status_code == 200:
            return r.json() if r.text else {}
        return None
    
    @safe_api_request("Ошибка смены ответственного")
    def reassign_tasks(self, task_ids: List[int], responsible_user_id: int) -> bool:
        if not task_ids: return False
        data = {
            "request[multiactions][add][0][entity_type]": "4",
            "request[multiactions][add][0][multiaction_type]": "1",
            "request[multiactions][add][0][data][responsible_user_id]": str(responsible_user_id)
        }
        for i, task_id in enumerate(task_ids):
            data[f"request[multiactions][add][0][ids][{i}]"] = str(task_id)
        
        r = self._request(
            "POST",
            "/ajax/v1/multiactions/set",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        )
        return r.status_code == 200

# ===== СИНГЛТОН =====

_api_instance: Optional[AmoCRMAPI] = None

def get_api() -> AmoCRMAPI:
    global _api_instance
    if _api_instance is None:
        _api_instance = AmoCRMAPI()
    return _api_instance