"""
Inventory Validation Layer

This module provides validation utilities to verify item names,
quantities, data types, and overall inventory integrity.
"""
import re


def validate_item_name(item):
    """
    Validate that the item name is a valid string.

    Rules:
    - Must be a string.
    - Must not be empty.
    - Must be at most 50 characters long.
    - Must contain only alphanumeric characters, spaces, hyphens, or underscores.

    Args:
        item (any): The item identifier to validate.

    Returns:
        bool: True if the item name is valid, False otherwise.
    """
    if not isinstance(item, str):
        return False
    if not item or len(item) > 50:
        return False
    # Only allow alphanumeric, spaces, hyphens, and underscores
    return bool(re.match(r"^[a-zA-Z0-9 _-]+$", item))


def validate_quantity(qty, allow_zero=False):
    """
    Validate that the quantity is a valid integer.

    Rules:
    - Must be an integer (and not a boolean, since bool inherits from int).
    - If allow_zero is True, must be >= 0.
    - If allow_zero is False, must be > 0.

    Args:
        qty (any): The quantity to validate.
        allow_zero (bool): Whether zero is a valid quantity.

    Returns:
        bool: True if the quantity is valid, False otherwise.
    """
    if not isinstance(qty, int) or isinstance(qty, bool):
        return False
    if allow_zero:
        return qty >= 0
    return qty > 0


def validate_inventory_data(data):
    """
    Validate the structure and contents of a loaded inventory.

    Args:
        data (any): The raw data parsed from the inventory file.

    Returns:
        tuple[bool, str]: A tuple containing a boolean status (True if valid)
                          and a description message of the result or issue.
    """
    if not isinstance(data, dict):
        return False, "Inventory data must be a JSON object (dictionary)."

    for item, qty in data.items():
        if not validate_item_name(item):
            return False, f"Invalid item name: {repr(item)}"
        if not validate_quantity(qty, allow_zero=True):
            return False, f"Invalid quantity for item '{item}': {repr(qty)}"

    return True, "Inventory validation successful."
