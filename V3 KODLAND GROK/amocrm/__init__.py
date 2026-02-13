"""
📦 AmoCRM Package
Модули для работы с AmoCRM API
"""

from .auth import authorize, get_session, invalidate_session, get_session_info
from .api import AmoCRMAPI, get_api, AmoCRMError

__all__ = [
    'authorize',
    'get_session',
    'invalidate_session', 
    'get_session_info',
    'AmoCRMAPI',
    'get_api',
    'AmoCRMError'
]
