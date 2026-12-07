import json
import os

DB_FILE = "accounts.json"

def load_accounts() -> dict:
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_accounts(data: dict):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)

def add_account(phone: str, session: str):
    data = load_accounts()
    data[phone] = {"session": session}
    save_accounts(data)

def remove_account(phone: str):
    data = load_accounts()
    data.pop(phone, None)
    save_accounts(data)

def list_accounts() -> list:
    return list(load_accounts().keys())