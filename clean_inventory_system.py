"""
Secure Inventory Operations Console - Academic Lab Edition

This module provides the main application logic and graphical user interface (GUI)
for Lab 5. It demonstrates how validation, runtime auditing, and safe operational
design prevent malformed or corrupted data from affecting software state.
"""
import argparse
import json
import os
import sys
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
from datetime import datetime

from validator import (
    validate_item_name,
    validate_quantity,
    validate_inventory_data,
)
from logger import log_action, get_audit_logs, AUDIT_LOG_FILE
from analyzer import generate_inventory_report

# Safety toggle
SAFE_MODE = True

# Data file path
INVENTORY_FILE = "inventory.json"

# In-memory inventory state
stock_data = {}       # 100% clean/validated data
invalid_data = {}     # Temporary repository for invalid entries (when SAFE_MODE is False)


def add_item(item, qty):
    """
    Safely or unsafely add quantity of an item.

    If SAFE_MODE is True: Validates and blocks invalid entries.
    If SAFE_MODE is False: Allows invalid entries, but stores them in invalid_data
                           to keep the active stock data clean.
    """
    global stock_data, invalid_data

    # 1. Validation in SAFE_MODE
    if SAFE_MODE:
        if not validate_item_name(item):
            msg = f"Blocked invalid item name format: '{item}'"
            log_action("ADD", item, qty, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False, "Invalid item name structure."
        if not validate_quantity(qty):
            msg = f"Blocked invalid quantity type/range: '{qty}' for item '{item}'"
            log_action("ADD", item, qty, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False, "Quantity must be a positive integer."

    # 2. Execution
    try:
        # Determine if input is valid
        is_name_ok = validate_item_name(item)
        is_qty_ok = validate_quantity(qty)

        if is_name_ok and is_qty_ok:
            # Healthy addition
            current_qty = stock_data.get(item, 0)
            # In case the current quantity in stock is somehow not an int
            if not isinstance(current_qty, int) or isinstance(current_qty, bool):
                current_qty = 0
            stock_data[item] = current_qty + qty
            
            # If it was in invalid_data (corrected now), clean it up
            if item in invalid_data:
                del invalid_data[item]
                
            log_action("ADD", item, qty, "SUCCESS", f"Added {qty} of '{item}'", "INFO")
            return True, "Item added successfully."
        else:
            # Unsafe execution path (SAFE_MODE is OFF)
            invalid_data[item] = qty
            msg = f"Unsafe data allowed into memory: '{item}' = {qty}"
            log_action("ADD", item, qty, "UNSAFE_DATA_DETECTED", msg, "WARNING")
            print(f"[Unsafe Data Detected] {msg}")
            return True, "Unsafe operation permitted."
    except Exception as e:
        msg = f"Application failure: {e}"
        log_action("ADD", item, qty, "APPLICATION_FAILURE", msg, "ERROR")
        print(f"[Application Failure] {msg}")
        return False, f"System error: {e}"


def remove_item(item, qty):
    """
    Deduct quantity of an item.

    If SAFE_MODE is True: Blocks invalid parameters, non-existent entries, and over-removal.
    If SAFE_MODE is False: Permits negative stocks, placing them under invalid_data.
    """
    global stock_data, invalid_data

    # 1. Validation in SAFE_MODE
    if SAFE_MODE:
        if not validate_item_name(item):
            msg = f"Blocked invalid item name format: '{item}'"
            log_action("REMOVE", item, qty, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False, "Invalid item name structure."
        if not validate_quantity(qty):
            msg = f"Blocked invalid quantity: '{qty}' for item '{item}'"
            log_action("REMOVE", item, qty, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False, "Quantity must be a positive integer."
        if item not in stock_data:
            msg = f"Blocked removing '{item}': Item does not exist."
            log_action("REMOVE", item, qty, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False, "Item does not exist in inventory."
        if stock_data[item] < qty:
            msg = f"Blocked removing '{item}': Insufficient stock."
            log_action("REMOVE", item, qty, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False, f"Insufficient stock (available: {stock_data[item]})."

    # 2. Execution
    try:
        is_name_ok = validate_item_name(item)
        is_qty_ok = validate_quantity(qty)

        # Check if we are removing from a healthy item safely
        if is_name_ok and is_qty_ok and item in stock_data:
            current_qty = stock_data[item]
            new_qty = current_qty - qty
            
            if new_qty > 0:
                stock_data[item] = new_qty
            elif new_qty == 0:
                del stock_data[item]
            else:
                # Resulting state is negative (allowed only when SAFE_MODE is OFF)
                if not SAFE_MODE:
                    del stock_data[item]
                    invalid_data[item] = new_qty
                    msg = f"Unsafe negative stock allowed: '{item}' = {new_qty}"
                    log_action("REMOVE", item, qty, "UNSAFE_DATA_DETECTED", msg, "WARNING")
                    return True, "Unsafe operation permitted."
                else:
                    return False, "Insufficient stock."
                    
            log_action("REMOVE", item, qty, "SUCCESS", f"Removed {qty} of '{item}'", "INFO")
            return True, "Item removed successfully."
        else:
            # Unsafe operational path (item doesn't exist or parameter error)
            # Create corrupted entry in invalid_data
            current_qty = invalid_data.get(item, 0)
            try:
                new_qty = current_qty - qty
            except TypeError:
                new_qty = "Type Error Result"
            invalid_data[item] = new_qty
            msg = f"Unsafe removal allowed on '{item}' (result: {new_qty})"
            log_action("REMOVE", item, qty, "UNSAFE_DATA_DETECTED", msg, "WARNING")
            print(f"[Unsafe Data Detected] {msg}")
            return True, "Unsafe operation permitted."
    except Exception as e:
        msg = f"Application failure: {e}"
        log_action("REMOVE", item, qty, "APPLICATION_FAILURE", msg, "ERROR")
        print(f"[Application Failure] {msg}")
        return False, f"System error: {e}"


def get_qty(item):
    """
    Get the quantity of an item (checks both clean and invalid logs).
    """
    if item in stock_data:
        return stock_data[item]
    return invalid_data.get(item, 0)


def load_data(file_path=INVENTORY_FILE):
    """
    Load inventory from file. Separates clean and corrupted items at runtime.
    """
    global stock_data, invalid_data
    if not os.path.exists(file_path):
        log_action(
            "LOAD",
            None,
            None,
            "SUCCESS",
            f"File '{file_path}' not found. Starting clean.",
            "INFO",
        )
        stock_data = {}
        invalid_data = {}
        return True

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if SAFE_MODE:
            is_valid, err_msg = validate_inventory_data(data)
            if not is_valid:
                msg = f"Blocked loading corrupted file: {err_msg}"
                log_action("LOAD", None, None, "BLOCKED", msg, "WARNING")
                print(f"[Validation Warning] {msg}")
                return False

        # Load and separate
        temp_stock = {}
        temp_invalid = {}
        for key, value in data.items():
            if validate_item_name(key) and validate_quantity(value, allow_zero=True):
                temp_stock[key] = value
            else:
                temp_invalid[key] = value

        stock_data = temp_stock
        invalid_data = temp_invalid
        log_action(
            "LOAD",
            None,
            None,
            "SUCCESS",
            f"Loaded inventory from '{file_path}'.",
            "INFO",
        )
        return True
    except Exception as e:
        msg = f"Application failure during load: {e}"
        log_action("LOAD", None, None, "APPLICATION_FAILURE", msg, "ERROR")
        print(f"[Application Failure] {msg}")
        return False


def save_data(file_path=INVENTORY_FILE):
    """
    Save the inventory. Blocks saves if memory contains unvalidated entries in SAFE_MODE.
    """
    if SAFE_MODE:
        if invalid_data:
            msg = "Blocked save operation: Memory contains invalid entries."
            log_action("SAVE", None, None, "BLOCKED", msg, "WARNING")
            print(f"[Validation Warning] {msg}")
            return False

    try:
        # Merge valid and invalid states together to simulate disk pollution under Unsafe Mode
        combined = {**stock_data, **invalid_data}
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(combined, f, indent=2)
        log_action(
            "SAVE",
            None,
            None,
            "SUCCESS",
            f"Saved inventory state to '{file_path}'.",
            "INFO",
        )
        return True
    except Exception as e:
        msg = f"Application failure during save: {e}"
        log_action("SAVE", None, None, "APPLICATION_FAILURE", msg, "ERROR")
        print(f"[Application Failure] {msg}")
        return False


def print_formatted_report():
    """
    Print formatted terminal report.
    """
    logs = get_audit_logs()
    report = generate_inventory_report(stock_data, logs)

    print("=" * 50)
    print("           INVENTORY INTEGRITY & HEALTH REPORT")
    print("=" * 50)
    print(f"Validation Status:  {report['validation_status']}")
    print(f"Total Unique Items: {report['total_items']}")
    print(f"Total Stock Volume: {report['total_quantity']}")
    print(f"Most Modified Item: {report['most_modified_item']}")
    print(f"Invalid Ops Blocked: {report['invalid_ops_blocked']}")
    print("-" * 50)
    print("Low Stock Alert (Threshold < 5):")
    if report["low_stock_items"]:
        for item, qty in report["low_stock_items"].items():
            print(f"  - {item}: {qty} units")
    else:
        print("  (None)")
    print("-" * 50)
    print("Audit Log Operation Statistics:")
    for op, count in sorted(report["audit_statistics"].items()):
        print(f"  - {op}: {count} occurrences")
    print("=" * 50)


def run_failure_simulation():
    """
    Execute failure simulations showing how SAFE_MODE blocks errors, and Unsafe Mode separates them.
    """
    global SAFE_MODE, stock_data, invalid_data
    sim_file = "sim_inventory.json"
    print("\n--- STARTING FAILURE SIMULATION ---")

    # Backup
    original_stock = stock_data.copy()
    original_invalid = invalid_data.copy()
    original_safe = SAFE_MODE

    stock_data = {}
    invalid_data = {}
    SAFE_MODE = True
    print("\n[Simulation: SAFE_MODE = True]")
    res1, _ = add_item("apple#pie", 10)
    print(f"Add invalid name 'apple#pie': {'Allowed' if res1 else 'Blocked'}")
    res2, _ = add_item("banana", -5)
    print(f"Add negative qty 'banana' -5: {'Allowed' if res2 else 'Blocked'}")
    res3, _ = add_item("orange", "ten")
    print(f"Add wrong type 'orange' 'ten': {'Allowed' if res3 else 'Blocked'}")

    corrupt_data = {"pear": -10, "valid_item": 50}
    with open(sim_file, "w", encoding="utf-8") as f:
        json.dump(corrupt_data, f)
    print(f"Load corrupted JSON file:     {'Blocked' if not load_data(sim_file) else 'Allowed'}")

    SAFE_MODE = False
    print("\n[Simulation: SAFE_MODE = False]")
    res4, _ = add_item("banana", -5)
    print(f"Add negative qty 'banana' -5: {'Allowed' if res4 else 'Blocked'}")
    print(f"Load corrupted JSON file:     {'Allowed' if load_data(sim_file) else 'Blocked'}")
    print(f"Active Clean Stock:           {stock_data}")
    print(f"Isolated Invalid Entries:     {invalid_data}")

    # Clean up
    if os.path.exists(sim_file):
        try:
            os.remove(sim_file)
        except OSError:
            pass

    stock_data = original_stock
    invalid_data = original_invalid
    SAFE_MODE = original_safe
    print("\n--- FAILURE SIMULATION COMPLETED ---\n")


def run_default_demo():
    """
    Run a standard secure demonstration workflow.
    """
    print("\nRunning console-based secure demonstration...")
    load_data()
    add_item("apple", 10)
    add_item("banana", 20)
    remove_item("apple", 3)
    add_item("orange", 2)
    remove_item("banana", 25)  # Expected to block
    save_data()
    print_formatted_report()


class SecureInventoryConsole:
    """
    Modern, flat dark-themed Tkinter GUI. Inspired by VS Code panels.
    Designed for university software quality demonstrations.
    """
    def __init__(self, root):
        self.root = root
        self.root.title("Secure Inventory Operations Console")
        self.root.geometry("900x650")
        self.root.configure(bg="#1e1e1e")
        self.root.minsize(800, 550)

        # Style standard ttk aspects
        self._setup_styles()

        # Grid weights
        self.root.grid_rowconfigure(0, weight=0)  # Header
        self.root.grid_rowconfigure(1, weight=3)  # Main Content Panels
        self.root.grid_rowconfigure(2, weight=2)  # Log Panel
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        self._build_header()
        self._build_left_panel()
        self._build_right_panel()
        self._build_bottom_panel()

        # Load inventory database and update UI
        load_data()
        self.update_ui()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Global backgrounds
        style.configure(".", background="#1e1e1e", foreground="#d4d4d4", font=("Segoe UI", 10))
        style.configure("TFrame", background="#1e1e1e")
        style.configure("TLabelframe", background="#252526", bordercolor="#3e3e42")
        style.configure("TLabelframe.Label", background="#252526", foreground="#ffffff", font=("Segoe UI", 10, "bold"))

        # Treeview styling (VS Code dark theme style)
        style.configure(
            "Treeview",
            background="#2d2d30",
            foreground="#d4d4d4",
            fieldbackground="#2d2d30",
            rowheight=24,
            gridcolor="#3e3e42",
        )
        style.configure(
            "Treeview.Heading",
            background="#252526",
            foreground="#ffffff",
            bordercolor="#3e3e42",
            font=("Segoe UI", 9, "bold"),
        )
        style.map("Treeview", background=[("selected", "#094771")], foreground=[("selected", "#ffffff")])

    def _build_header(self):
        header_frame = tk.Frame(self.root, bg="#1e1e1e", pady=10)
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=15)

        title_lbl = tk.Label(
            header_frame,
            text="Lab 5 – Secure Self-Auditing Inventory System",
            bg="#1e1e1e",
            fg="#ffffff",
            font=("Segoe UI", 15, "bold"),
        )
        title_lbl.pack(anchor="w")

        subtitle_lbl = tk.Label(
            header_frame,
            text="Static Analysis & Runtime Validation Demonstration Tool",
            bg="#1e1e1e",
            fg="#888888",
            font=("Segoe UI", 9, "italic"),
        )
        subtitle_lbl.pack(anchor="w")

    def _build_left_panel(self):
        # Parent border frame
        border_frame = tk.Frame(self.root, bg="#3e3e42", bd=1)
        border_frame.grid(row=1, column=0, sticky="nsew", padx=15, pady=10)

        # Panel frame (parent is border_frame)
        self.left_panel = tk.LabelFrame(
            border_frame,
            text=" Operations Console ",
            bg="#252526",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            bd=0,
            padx=15,
            pady=15,
        )
        self.left_panel.pack(fill="both", expand=True)

        # Item input
        tk.Label(self.left_panel, text="Item Name:", bg="#252526", fg="#d4d4d4", font=("Segoe UI", 10)).grid(
            row=0, column=0, sticky="w", pady=10
        )
        self.item_entry = tk.Entry(
            self.left_panel,
            bg="#2d2d30",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#3e3e42",
            highlightcolor="#0e639c",
            font=("Segoe UI", 10),
            width=25,
        )
        self.item_entry.grid(row=0, column=1, sticky="w", pady=10, padx=5)

        # Quantity input
        tk.Label(self.left_panel, text="Quantity:", bg="#252526", fg="#d4d4d4", font=("Segoe UI", 10)).grid(
            row=1, column=0, sticky="w", pady=10
        )
        self.qty_entry = tk.Entry(
            self.left_panel,
            bg="#2d2d30",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#3e3e42",
            highlightcolor="#0e639c",
            font=("Segoe UI", 10),
            width=25,
        )
        self.qty_entry.grid(row=1, column=1, sticky="w", pady=10, padx=5)

        # Spacer
        tk.Frame(self.left_panel, bg="#252526", height=15).grid(row=2, column=0, columnspan=2)

        # Operation Buttons (Flat Style)
        self.add_btn = tk.Button(
            self.left_panel,
            text="Add Item",
            bg="#0e639c",
            fg="#ffffff",
            activebackground="#1177bb",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            width=18,
            cursor="hand2",
            command=self.on_add,
        )
        self.add_btn.grid(row=3, column=0, columnspan=2, pady=10)

        self.remove_btn = tk.Button(
            self.left_panel,
            text="Remove Item",
            bg="#3c3c3c",
            fg="#ffffff",
            activebackground="#505050",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10),
            width=18,
            cursor="hand2",
            command=self.on_remove,
        )
        self.remove_btn.grid(row=4, column=0, columnspan=2, pady=5)

    def _build_right_panel(self):
        # Panel container
        border_frame = tk.Frame(self.root, bg="#3e3e42", bd=1)
        border_frame.grid(row=1, column=1, sticky="nsew", padx=15, pady=10)

        # Panel frame (parent is border_frame)
        self.right_panel = tk.LabelFrame(
            border_frame,
            text=" Inventory Status & Warnings ",
            bg="#252526",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            bd=0,
            padx=15,
            pady=15,
        )
        self.right_panel.pack(fill="both", expand=True)

        # Active healthy table
        tk.Label(
            self.right_panel,
            text="Active Inventory (Validated):",
            bg="#252526",
            fg="#ffffff",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 5))

        self.tree = ttk.Treeview(self.right_panel, columns=("Item", "Quantity"), show="headings", height=6)
        self.tree.heading("Item", text="Item Name")
        self.tree.heading("Quantity", text="Quantity")
        self.tree.column("Item", width=180, anchor="w")
        self.tree.column("Quantity", width=80, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=5)

        # Validation status box
        status_box = tk.Frame(self.right_panel, bg="#252526")
        status_box.pack(fill="x", pady=5)

        self.safemode_indicator = tk.Label(
            status_box,
            text="SAFE_MODE: ON",
            bg="#252526",
            fg="#89d4a3",
            font=("Segoe UI", 9, "bold"),
        )
        self.safemode_indicator.pack(side="left", padx=(0, 15))

        self.integrity_indicator = tk.Label(
            status_box,
            text="Validation Healthy",
            bg="#252526",
            fg="#89d4a3",
            font=("Segoe UI", 9, "bold"),
        )
        self.integrity_indicator.pack(side="left")

        # Invalid Entries/Validation warnings sub-panel
        tk.Label(
            self.right_panel,
            text="Invalid Entries / Validation Warnings:",
            bg="#252526",
            fg="#ffffff",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(10, 2))

        # Listbox for corrupted data (parent is right_panel)
        self.warning_box = tk.Listbox(
            self.right_panel,
            bg="#2d2d30",
            fg="#ce9178",
            selectbackground="#094771",
            selectforeground="#ffffff",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#3e3e42",
            font=("Consolas", 9),
            height=3,
        )
        self.warning_box.pack(fill="x", pady=2)

    def _build_bottom_panel(self):
        # Panel container
        border_frame = tk.Frame(self.root, bg="#3e3e42", bd=1)
        border_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=15, pady=10)

        # Panel frame (parent is border_frame)
        self.bottom_panel = tk.LabelFrame(
            border_frame,
            text=" Audit Activity Log ",
            bg="#252526",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            bd=0,
            padx=15,
            pady=10,
        )
        self.bottom_panel.pack(fill="both", expand=True)

        # Scrolled Text log preview
        self.log_view = scrolledtext.ScrolledText(
            self.bottom_panel,
            bg="#2d2d30",
            fg="#d4d4d4",
            insertbackground="#ffffff",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#3e3e42",
            font=("Consolas", 9),
            height=6,
        )
        self.log_view.pack(fill="both", expand=True, pady=5)

        # Text Tags for colored logs
        self.log_view.tag_configure("success", foreground="#89d4a3")
        self.log_view.tag_configure("warning", foreground="#ce9178")
        self.log_view.tag_configure("info", foreground="#9cdcfe")
        self.log_view.tag_configure("error", foreground="#f44747")

        # Action Buttons frame
        act_frame = tk.Frame(self.bottom_panel, bg="#252526")
        act_frame.pack(fill="x", pady=5)

        self.validate_btn = tk.Button(
            act_frame,
            text="Validate Inventory",
            bg="#3c3c3c",
            fg="#ffffff",
            activebackground="#505050",
            relief="flat",
            bd=0,
            font=("Segoe UI", 9),
            width=16,
            command=self.on_validate,
        )
        self.validate_btn.pack(side="left", padx=5)

        self.report_btn = tk.Button(
            act_frame,
            text="Generate Report",
            bg="#3c3c3c",
            fg="#ffffff",
            activebackground="#505050",
            relief="flat",
            bd=0,
            font=("Segoe UI", 9),
            width=16,
            command=self.on_report,
        )
        self.report_btn.pack(side="left", padx=5)

        self.inject_btn = tk.Button(
            act_frame,
            text="Inject Invalid Test Data",
            bg="#3c3c3c",
            fg="#ffffff",
            activebackground="#505050",
            relief="flat",
            bd=0,
            font=("Segoe UI", 9),
            width=22,
            command=self.on_inject,
        )
        self.inject_btn.pack(side="left", padx=5)

        self.toggle_btn = tk.Button(
            act_frame,
            text="Toggle SAFE_MODE",
            bg="#3c3c3c",
            fg="#ffffff",
            activebackground="#505050",
            relief="flat",
            bd=0,
            font=("Segoe UI", 9),
            width=18,
            command=self.on_toggle_safe,
        )
        self.toggle_btn.pack(side="left", padx=5)

        self.clear_btn = tk.Button(
            act_frame,
            text="Clear Invalid Data",
            bg="#3c3c3c",
            fg="#ffffff",
            activebackground="#505050",
            relief="flat",
            bd=0,
            font=("Segoe UI", 9),
            width=16,
            command=self.on_clear_invalid,
        )
        self.clear_btn.pack(side="left", padx=5)

    def update_ui(self):
        """
        Refresh active lists and status headers in GUI.
        """
        global SAFE_MODE, stock_data, invalid_data

        # 1. Update treeview list with valid data only
        for item in self.tree.get_children():
            self.tree.delete(item)
        for item, qty in sorted(stock_data.items()):
            self.tree.insert("", "end", values=(item, qty))

        # 2. Update Safe Mode indicator
        if SAFE_MODE:
            self.safemode_indicator.config(text="SAFE_MODE: ON", fg="#89d4a3")
        else:
            self.safemode_indicator.config(text="SAFE_MODE: OFF", fg="#ce9178")

        # 3. Update Validation warnings box & Integrity status
        self.warning_box.delete(0, tk.END)

        if not invalid_data:
            self.integrity_indicator.config(text="Validation Healthy", fg="#89d4a3")
            self.warning_box.insert(tk.END, "(No validation warnings or invalid entries found)")
            self.warning_box.config(fg="#888888")
        else:
            self.integrity_indicator.config(text="Invalid Entries Found", fg="#ce9178")
            self.warning_box.config(fg="#ce9178")
            for item, qty in sorted(invalid_data.items()):
                # Detect the specific error constraint violated
                violations = []
                if not validate_item_name(item):
                    violations.append("Invalid Name format")
                if not validate_quantity(qty, allow_zero=True):
                    if not isinstance(qty, int) or isinstance(qty, bool):
                        violations.append("Incorrect Type")
                    elif qty < 0:
                        violations.append("Negative Quantity boundary")
                violations_str = ", ".join(violations) if violations else "Unsafe entry"
                self.warning_box.insert(tk.END, f"{item} ({qty}) → {violations_str}")

        # 4. Parse structured audit logs and display cleanly
        self.log_view.config(state="normal")
        self.log_view.delete("1.0", tk.END)
        logs = get_audit_logs()
        if not logs:
            self.log_view.insert(tk.END, "[System Log] No log entries loaded.\n", "info")
        else:
            # Display last 20 logs formatted cleanly
            recent_logs = logs[-20:]
            for log in recent_logs:
                # Format timestamp as HH:MM:SS
                ts = log.get("timestamp", "")
                time_str = "00:00:00"
                if ts:
                    try:
                        time_str = ts.split("T")[1].split(".")[0]
                    except Exception:
                        pass
                
                action = log.get("action_type", "")
                status = log.get("status", "")
                item = log.get("item", "")
                qty = log.get("quantity", "")
                msg = log.get("message", "")

                # Map categories to outcome codes
                if status == "SUCCESS":
                    outcome = f"{action}_SUCCESS"
                    tag = "success"
                    detail = f"{item} ({'+' if action == 'ADD' else '-'}{qty})" if item else msg
                elif status == "BLOCKED":
                    outcome = "VALIDATION_WARNING"
                    tag = "warning"
                    detail = msg
                elif status == "UNSAFE_DATA_DETECTED":
                    outcome = "UNSAFE_DATA_DETECTED"
                    tag = "warning"
                    detail = msg
                elif status == "APPLICATION_FAILURE":
                    outcome = "APPLICATION_FAILURE"
                    tag = "error"
                    detail = msg
                else:
                    outcome = f"{action}_{status}"
                    tag = "info"
                    detail = msg

                self.log_view.insert(tk.END, f"[{time_str}] {outcome:<22} → {detail}\n", tag)

        self.log_view.see(tk.END)
        self.log_view.config(state="disabled")

    def on_add(self):
        item = self.item_entry.get().strip()
        qty_str = self.qty_entry.get().strip()

        if not item:
            messagebox.showwarning("Input Warning", "Item name field cannot be empty.")
            return

        # Attempt to parse quantity
        if SAFE_MODE:
            try:
                qty = int(qty_str)
            except ValueError:
                msg = f"Quantity '{qty_str}' must be a positive integer."
                log_action("ADD", item, qty_str, "BLOCKED", f"Rejected: {msg}", "WARNING")
                messagebox.showwarning("Validation Warning", msg)
                self.update_ui()
                return
        else:
            # In unsafe mode, let it pass as string if it is not numeric
            try:
                qty = int(qty_str)
            except ValueError:
                qty = qty_str  # Bypasses normal int cast

        success, note = add_item(item, qty)
        if success:
            save_data()
            self.item_entry.delete(0, tk.END)
            self.qty_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Validation Warning", note)

        self.update_ui()

    def on_remove(self):
        item = self.item_entry.get().strip()
        qty_str = self.qty_entry.get().strip()

        if not item:
            messagebox.showwarning("Input Warning", "Item name field cannot be empty.")
            return

        if SAFE_MODE:
            try:
                qty = int(qty_str)
            except ValueError:
                msg = f"Quantity '{qty_str}' must be a positive integer."
                log_action("REMOVE", item, qty_str, "BLOCKED", f"Rejected: {msg}", "WARNING")
                messagebox.showwarning("Validation Warning", msg)
                self.update_ui()
                return
        else:
            try:
                qty = int(qty_str)
            except ValueError:
                qty = qty_str

        success, note = remove_item(item, qty)
        if success:
            save_data()
            self.item_entry.delete(0, tk.END)
            self.qty_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Validation Warning", note)

        self.update_ui()

    def on_validate(self):
        is_valid, msg = validate_inventory_data(stock_data)
        log_action("VALIDATE", None, None, "SUCCESS", f"Integrity check: {msg}", "INFO")
        
        if is_valid and not invalid_data:
            messagebox.showinfo("Validation Healthy", "Validation successful: All active data checks passed.")
        else:
            errs = []
            if not is_valid:
                errs.append(f"Clean state issues: {msg}")
            if invalid_data:
                errs.append(f"{len(invalid_data)} isolated unsafe entries in memory.")
            err_msg = "\n".join(errs)
            messagebox.showwarning("Validation Warning", f"Unsafe entries or schema violations found:\n\n{err_msg}")
        self.update_ui()

    def on_report(self):
        logs = get_audit_logs()
        report = generate_inventory_report(stock_data, logs)

        report_str = (
            f"Validation Status:  {report['validation_status']}\n"
            f"Active Clean Items: {report['total_items']}\n"
            f"Total Stock Volume: {report['total_quantity']}\n"
            f"Most Modified Item: {report['most_modified_item']}\n"
            f"Validation Errors Blocked: {report['invalid_ops_blocked']}\n\n"
            "Low Stock Alerts (< 5):\n"
        )

        if report["low_stock_items"]:
            for it, q in report["low_stock_items"].items():
                report_str += f"  - {it}: {q} units\n"
        else:
            report_str += "  (None)\n"

        report_str += "\nAudit Log Summary Statistics:\n"
        for op, count in sorted(report["audit_statistics"].items()):
            report_str += f"  - {op}: {count} occurrences\n"

        messagebox.showinfo("Inventory Quality & Health Report", report_str)
        log_action("REPORT", None, None, "SUCCESS", "Generated health and validation report.", "INFO")
        self.update_ui()

    def on_inject(self):
        if SAFE_MODE:
            msg = "Injection Blocked: SAFE_MODE is active. To demonstrate validation failures, disable SAFE_MODE first."
            log_action("INJECT", None, None, "BLOCKED", msg, "WARNING")
            messagebox.showwarning("Validation Warning", msg)
            self.update_ui()
            return

        global invalid_data
        invalid_data["corrupted_item#%"] = 15  # Name validation failure
        invalid_data["negative_stock"] = -25  # Quantity bounds failure
        invalid_data["bad_type_item"] = "fifty"  # Type validation failure

        msg = "Injected invalid test data into memory."
        log_action("INJECT", None, None, "SUCCESS", msg, "WARNING")
        
        # Save to file immediately in unsafe mode to simulate disk pollution
        save_data()
        
        messagebox.showinfo("Test Data Injected", "Malformed test data injected successfully in memory and saved to disk.")
        self.update_ui()

    def on_toggle_safe(self):
        global SAFE_MODE
        
        # Warn if toggling to ON while invalid data exists
        if not SAFE_MODE and invalid_data:
            messagebox.showwarning(
                "Validation Warning", 
                "Warnings: Memory currently contains isolated invalid entries. "
                "Enabling SAFE_MODE will enforce strict runtime protections for future operations."
            )
            
        SAFE_MODE = not SAFE_MODE
        log_action(
            "TOGGLE_SAFE",
            None,
            None,
            "SUCCESS",
            f"SAFE_MODE toggled to {'ON' if SAFE_MODE else 'OFF'}",
            "INFO",
        )
        self.update_ui()

    def on_clear_invalid(self):
        global invalid_data
        if not invalid_data:
            messagebox.showinfo("Validation Healthy", "No invalid entries exist to clear.")
            return

        invalid_data = {}
        log_action("CLEAR_INVALID", None, None, "SUCCESS", "Purged isolated invalid entries from memory.", "INFO")
        save_data()
        messagebox.showinfo("Clean Complete", "All isolated validation errors have been purged from memory and disk.")
        self.update_ui()


def main():
    """
    Main execution entry point. Launches GUI by default, or processes CLI tasks.
    """
    parser = argparse.ArgumentParser(
        description="Secure Inventory Operations Console CLI"
    )
    parser.add_argument(
        "--report", action="store_true", help="Generate and view health report"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate the integrity of the inventory file",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Display formatted action log records",
    )
    parser.add_argument(
        "--simulate", action="store_true", help="Run safety failure simulations"
    )
    parser.add_argument(
        "--file",
        type=str,
        default=INVENTORY_FILE,
        help="Target inventory JSON file (default: inventory.json)",
    )

    args, unknown = parser.parse_known_args()

    # Determine if CLI execution is requested
    has_cli_action = (
        args.report or args.validate or args.audit or args.simulate
    )

    if has_cli_action:
        # CLI execution path
        if args.validate:
            print(f"Validating file: {args.file}...")
            if not os.path.exists(args.file):
                print(f"File '{args.file}' does not exist.")
            else:
                try:
                    with open(args.file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    is_valid, msg = validate_inventory_data(data)
                    print(f"Validation Result: {is_valid}")
                    print(f"Details: {msg}")
                except Exception as e:
                    print(f"Failed to read/parse inventory file: {e}")

        if args.report:
            load_data(args.file)
            print_formatted_report()

        if args.audit:
            logs = get_audit_logs()
            print("=" * 80)
            print(f"                AUDIT LOG HISTORY ({AUDIT_LOG_FILE})")
            print("=" * 80)
            if not logs:
                print("No audit log records found.")
            else:
                for log in logs:
                    ts = log.get("timestamp", "")
                    time_str = ts.split("T")[1].split(".")[0] if ts else "00:00:00"
                    action = log.get("action_type", "")
                    status = log.get("status", "")
                    msg = log.get("message", "")
                    print(f"[{time_str}] {action}_{status} -> {msg}")
            print("=" * 80)

        if args.simulate:
            run_failure_simulation()
    else:
        # Run GUI by default
        root = tk.Tk()
        app = SecureInventoryConsole(root)
        root.mainloop()


if __name__ == "__main__":
    main()
