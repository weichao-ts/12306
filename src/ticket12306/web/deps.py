"""FastAPI 依赖注入"""

from ticket12306.core.auth import auth_service
from ticket12306.core.query import ticket_query
from ticket12306.core.session_mgr import session_manager


def get_session_manager():
    return session_manager


def get_auth_service():
    return auth_service


def get_ticket_query():
    return ticket_query
