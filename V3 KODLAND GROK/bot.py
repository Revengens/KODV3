"""
AmoCRM Tasks Bot - Telegram bot for viewing tasks
Uses shared authorization system with app.py
"""

import json
import os
from datetime import datetime

import telebot
from telebot import types

from config import (
    BOT_TOKEN, 
    BOT_AUTHORIZED_USERS_FILE,
    CURRENT_USER_ID,
    CURRENT_USER_NAME,
    BASE_URL
)
from amocrm.auth import check_credentials, get_session
from amocrm.api import get_api, AmoCRMError


# ===== TELEGRAM USER AUTHORIZATION =====

def load_authorized_users():
    """Load list of authorized Telegram users"""
    if os.path.exists(BOT_AUTHORIZED_USERS_FILE):
        with open(BOT_AUTHORIZED_USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_authorized_users(users):
    """Save list of authorized users"""
    with open(BOT_AUTHORIZED_USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def is_authorized(chat_id):
    """Check if user is authorized"""
    users = load_authorized_users()
    return chat_id in users


def authorize_user(chat_id):
    """Add user to authorized list"""
    users = load_authorized_users()
    if chat_id not in users:
        users.append(chat_id)
        save_authorized_users(users)


# ===== BOT INITIALIZATION =====

bot = telebot.TeleBot(BOT_TOKEN)
user_states = {}  # States for multi-step authorization


# ===== KEYBOARDS =====

def get_main_keyboard():
    """Main keyboard for authorized users"""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(types.KeyboardButton("My Tasks"))
    keyboard.add(types.KeyboardButton("Refresh"), types.KeyboardButton("Stats"))
    return keyboard


def get_auth_keyboard():
    """Keyboard for unauthorized users"""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(types.KeyboardButton("Login"))
    return keyboard


# ===== GET TASKS =====

def get_tasks_data():
    """Get tasks via shared API module"""
    try:
        session = get_session()
        if not session:
            return {"error": "Failed to authorize in AmoCRM"}
        
        api = get_api()
        return api.get_user_tasks(CURRENT_USER_ID)
        
    except AmoCRMError as e:
        return {"error": f"API Error: {e}"}
    except Exception as e:
        return {"error": f"Error: {str(e)}"}


def format_tasks_message(data):
    """Format tasks into a nice message"""
    
    if "error" in data:
        return f"Error: {data['error']}"
    
    tasks = data.get("tasks", [])
    
    if not tasks:
        return "*No tasks!*\n\nYou have no active tasks."
    
    expired = [t for t in tasks if t.get("expired")]
    active = [t for t in tasks if not t.get("expired")]
    
    lines = []
    lines.append("*YOUR TASKS*")
    lines.append(f"_{datetime.now().strftime('%d.%m.%Y %H:%M')}_")
    lines.append("")
    lines.append(f"Total: *{len(tasks)}* | Expired: *{len(expired)}* | Active: *{len(active)}*")
    lines.append("-" * 25)
    
    if expired:
        lines.append("\n*EXPIRED:*\n")
        for i, task in enumerate(expired[:10], 1):
            lead_name = task.get("lead_name", "-")[:25]
            task_text = task.get("task_text", "-")[:30]
            date = task.get("date", "-")
            lines.append(f"*{i}.* {task_text}")
            lines.append(f"    {lead_name}")
            lines.append(f"    {date}\n")
    
    if active:
        lines.append("\n*ACTIVE:*\n")
        for i, task in enumerate(active[:10], 1):
            lead_name = task.get("lead_name", "-")[:25]
            task_text = task.get("task_text", "-")[:30]
            date = task.get("date", "-")
            lines.append(f"*{i}.* {task_text}")
            lines.append(f"    {lead_name}")
            lines.append(f"    {date}\n")
    
    return "\n".join(lines)


def format_stats_message(data):
    """Format statistics"""
    
    if "error" in data:
        return f"Error: {data['error']}"
    
    tasks = data.get("tasks", [])
    expired = len([t for t in tasks if t.get("expired")])
    active = len(tasks) - expired
    
    return f"""
*STATISTICS*
_{datetime.now().strftime('%d.%m.%Y %H:%M')}_

Total tasks: *{len(tasks)}*
Expired: *{expired}*
Active: *{active}*
"""


# ===== HANDLERS =====

@bot.message_handler(commands=['start'])
def cmd_start(message):
    """Command /start"""
    chat_id = message.chat.id
    
    if is_authorized(chat_id):
        bot.send_message(
            chat_id,
            f"*Welcome back, {CURRENT_USER_NAME}!*\n\nUse buttons below.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )
    else:
        bot.send_message(
            chat_id,
            "*AmoCRM Tasks Bot*\n\nAuthorization required. Press *Login*.",
            parse_mode="Markdown",
            reply_markup=get_auth_keyboard()
        )


@bot.message_handler(func=lambda m: m.text == "Login")
def start_auth(message):
    """Start authorization"""
    chat_id = message.chat.id
    
    if is_authorized(chat_id):
        bot.send_message(chat_id, "Already authorized!", reply_markup=get_main_keyboard())
        return
    
    user_states[chat_id] = "waiting_login"
    hide_keyboard = types.ReplyKeyboardRemove()
    
    bot.send_message(
        chat_id,
        "*Authorization*\n\nEnter your *login* (email):",
        parse_mode="Markdown",
        reply_markup=hide_keyboard
    )


@bot.message_handler(func=lambda m: user_states.get(m.chat.id) == "waiting_login")
def process_login(message):
    """Process login input"""
    chat_id = message.chat.id
    login = message.text.strip()
    
    user_states[chat_id] = {"state": "waiting_password", "login": login}
    
    bot.send_message(chat_id, "Now enter *password*:", parse_mode="Markdown")


@bot.message_handler(func=lambda m: isinstance(user_states.get(m.chat.id), dict) and user_states.get(m.chat.id, {}).get("state") == "waiting_password")
def process_password(message):
    """Process password input"""
    chat_id = message.chat.id
    password = message.text.strip()
    login = user_states[chat_id]["login"]
    
    try:
        bot.delete_message(chat_id, message.message_id)
    except:
        pass
    
    if check_credentials(login, password):
        authorize_user(chat_id)
        user_states.pop(chat_id, None)
        
        bot.send_message(
            chat_id,
            "*Authorization successful!*\n\nWelcome to AmoCRM Tasks Bot!",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )
    else:
        user_states.pop(chat_id, None)
        
        bot.send_message(
            chat_id,
            "*Invalid login or password!*\n\nTry again.",
            parse_mode="Markdown",
            reply_markup=get_auth_keyboard()
        )


@bot.message_handler(func=lambda m: m.text == "My Tasks")
def show_tasks(message):
    """Show tasks"""
    chat_id = message.chat.id
    
    if not is_authorized(chat_id):
        bot.send_message(chat_id, "Please authorize first!", reply_markup=get_auth_keyboard())
        return
    
    bot.send_chat_action(chat_id, 'typing')
    
    data = get_tasks_data()
    text = format_tasks_message(data)
    
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda m: m.text == "Refresh")
def refresh_tasks(message):
    """Refresh tasks"""
    show_tasks(message)


@bot.message_handler(func=lambda m: m.text == "Stats")
def show_stats(message):
    """Show statistics"""
    chat_id = message.chat.id
    
    if not is_authorized(chat_id):
        bot.send_message(chat_id, "Please authorize first!", reply_markup=get_auth_keyboard())
        return
    
    bot.send_chat_action(chat_id, 'typing')
    
    data = get_tasks_data()
    text = format_stats_message(data)
    
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=get_main_keyboard())


@bot.message_handler(commands=['tasks'])
def cmd_tasks(message):
    """Command /tasks"""
    show_tasks(message)


@bot.message_handler(commands=['stats'])
def cmd_stats(message):
    """Command /stats"""
    show_stats(message)


@bot.message_handler(commands=['logout'])
def cmd_logout(message):
    """Logout from account"""
    chat_id = message.chat.id
    
    users = load_authorized_users()
    if chat_id in users:
        users.remove(chat_id)
        save_authorized_users(users)
        
        bot.send_message(
            chat_id,
            "Logged out. Goodbye!",
            reply_markup=get_auth_keyboard()
        )
    else:
        bot.send_message(chat_id, "You are not authorized")


@bot.message_handler(func=lambda m: True)
def handle_unknown(message):
    """Handle unknown messages"""
    chat_id = message.chat.id
    
    if is_authorized(chat_id):
        bot.send_message(
            chat_id,
            "Unknown command. Use buttons below!",
            reply_markup=get_main_keyboard()
        )
    else:
        bot.send_message(
            chat_id,
            "Please authorize first. Press Login",
            reply_markup=get_auth_keyboard()
        )


# ===== MAIN =====

if __name__ == "__main__":
    print()
    print("=" * 50)
    print("  AmoCRM Tasks Bot")
    print("=" * 50)
    print("  Bot is running and waiting for messages!")
    print("  Open Telegram and message the bot")
    print("  Note: app.py should be running separately!")
    print("=" * 50)
    print()
    
    try:
        bot.polling(none_stop=True)
    except KeyboardInterrupt:
        print("\nBot stopped")
    except Exception as e:
        print(f"\nError: {e}")
