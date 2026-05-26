"""
Audit Logging Module

This module provides structured logging functionality to capture inventory
actions, validation reports, and operational events, saving them as JSON
records in 'audit_log.json'.
"""
import json
import os
from datetime import datetime

AUDIT_LOG_FILE = "audit_log.json"


def log_action(action_type, item, quantity, status, message, severity="INFO"):
    """
    Append a structured audit log entry to the audit log file.

    Args:
        action_type (str): The operational action (e.g., 'ADD', 'REMOVE').
        item (str or None): The item identifier.
        quantity (int or None): The quantity involved.
        status (str): The execution outcome ('SUCCESS', 'BLOCKED', 'FAILED').
        message (str): Detail message regarding the event.
        severity (str): Event level ('INFO', 'WARNING', 'ERROR').

    Returns:
        bool: True if writing succeeded, False otherwise.
    """
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "action_type": action_type,
        "item": item,
        "quantity": quantity,
        "status": status,
        "message": message,
        "severity": severity,
    }

    logs = []
    if os.path.exists(AUDIT_LOG_FILE):
        try:
            with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    logs = json.loads(content)
                if not isinstance(logs, list):
                    logs = []
        except (json.JSONDecodeError, IOError) as e:
            # If the log is malformed, initialize a new list
            # and print a warning (or log it as a corrupted log restart)
            print(f"Warning: Audit log file was corrupted or unreadable ({e}). Re-initializing.")
            logs = []

    logs.append(log_entry)

    try:
        with open(AUDIT_LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2)
        return True
    except IOError as e:
        print(f"Error writing to audit log file: {e}")
        return False


def get_audit_logs():
    """
    Retrieve the complete list of structured audit log entries.

    Returns:
        list: A list of dictionary log records.
    """
    if not os.path.exists(AUDIT_LOG_FILE):
        return []
    try:
        with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            logs = json.loads(content)
            return logs if isinstance(logs, list) else []
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error reading audit log file: {e}")
        return []
