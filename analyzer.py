"""
Inventory Health Analysis Module

This module processes stock data and transaction audit logs to produce
comprehensive health reports, tracking inventory metrics, low-stock alerts,
blocked operation metrics, and historical log analysis.
"""
from collections import Counter
from validator import validate_inventory_data


def generate_inventory_report(stock_data, audit_logs):
    """
    Generate a structural report analyzing inventory health and audit stats.

    Args:
        stock_data (dict): The active inventory dictionary.
        audit_logs (list): List of structured log dictionaries from audit log.

    Returns:
        dict: A dictionary containing key metrics and health parameters:
              - total_items (int): Count of unique items.
              - total_quantity (int): Cumulative sum of all quantities.
              - low_stock_items (dict): Items with quantities below threshold (5).
              - invalid_ops_blocked (int): Number of blocked operations.
              - most_modified_item (str): Item name modified most often, or 'None'.
              - audit_statistics (dict): Action/Status counts.
              - validation_status (str): Current data integrity status description.
    """
    total_items = len(stock_data)

    # Securely compute quantity and low-stock indicators without type errors
    total_quantity = 0
    low_stock_items = {}
    for item, qty in stock_data.items():
        if isinstance(qty, int) and not isinstance(qty, bool):
            total_quantity += qty
            if qty < 5:
                low_stock_items[item] = qty

    # Count how many operations were blocked
    invalid_ops_blocked = sum(
        1 for log in audit_logs if log.get("status") in ("BLOCKED", "VALIDATION_WARNING")
    )

    # Identify the most modified item
    item_mods = [
        log.get("item")
        for log in audit_logs
        if log.get("item") is not None and log.get("status") == "SUCCESS"
    ]
    if item_mods:
        most_common = Counter(item_mods).most_common(1)
        most_modified_item = f"{most_common[0][0]} ({most_common[0][1]} updates)"
    else:
        most_modified_item = "None"

    # Compile audit statistics
    audit_statistics = {}
    for log in audit_logs:
        action = log.get("action_type", "UNKNOWN")
        status = log.get("status", "UNKNOWN")
        key = f"{action}_{status}"
        audit_statistics[key] = audit_statistics.get(key, 0) + 1

    # Validate current memory state integrity
    is_valid, validation_msg = validate_inventory_data(stock_data)
    validation_status = "Validation Healthy" if is_valid else f"Unsafe Data Detected: {validation_msg}"

    return {
        "total_items": total_items,
        "total_quantity": total_quantity,
        "low_stock_items": low_stock_items,
        "invalid_ops_blocked": invalid_ops_blocked,
        "most_modified_item": most_modified_item,
        "audit_statistics": audit_statistics,
        "validation_status": validation_status,
    }
