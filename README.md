Static Code Analysis – Secure Self-Auditing Inventory System

## Lab Objective

This laboratory exercise demonstrates the practical application of static code analysis tools alongside runtime validation techniques to eliminate software defects, safety risks, and style deviations. 

In this exercise, we take an initial poorly formatted and buggy Python script (`inventory_system.py`) and systematically refactor it using **Pylint**, **Flake8**, and **Bandit**. We then extend it into a modular, self-auditing architecture (`clean_inventory_system.py`, `validator.py`, `logger.py`, `analyzer.py`) that incorporates active runtime type validation, structured transaction logging, and integrity monitoring. 

A simple graphical demonstration interface is provided to illustrate the real-world difference between a system operating with strict validation enabled versus a system operating in an unsafe state.

![Secure Inventory Operations Console GUI Screenshot](gui_screenshot.png)

---

## Core Software Engineering Concepts

1. **Why Unsafe Systems Fail**
   Without input validation and type boundaries, software state is vulnerable to unexpected input. String values can enter numeric columns, causing crashes (e.g. `TypeError`), negative quantities can corrupt inventories, and malformed characters can pollute logs or inject code.
   
2. **How Validation Prevents State Corruption**
   Active validation acts as a gatekeeper at the system boundary. It verifies that inputs conform to constraints (such as type, range, and naming conventions) *before* data modifies in-memory state or disk databases.

3. **Why Runtime Auditing Matters**
   Auditing maintains an immutable, chronologically ordered log of system actions. This lets developers track actions, trace operational faults back to their source, verify integrity checks, and generate reliable health reports.

---

## Safe Mode Demonstration Settings

The console implements a configurable global switch (`SAFE_MODE`) to demonstrate safety differences:

- **SAFE_MODE: ON** (Strict Protections Active)
  - Inputs are strictly verified. All invalid additions or removals (e.g., negative quantities, illegal characters in name, string types) are immediately blocked.
  - An educational alert window is shown explaining why the operation was rejected.
  - The blocked attempt is recorded in the activity log under a `VALIDATION_WARNING` tag.
  
- **SAFE_MODE: OFF** (Protections Suspended)
  - Validation checks are bypassed for demonstration purposes.
  - Invalid records (e.g., negative stocks, bad naming characters, incorrect types) are allowed to enter memory and disk database files.
  - The validation engine isolates these corrupted records under a dedicated "Invalid Entries / Warnings" list so that they do not pollute clean inventory records or cause application crashes.
  - The system status indicator changes to "Unsafe Data Detected".

---

## Project Features

- **Inventory Operations Panel**: Add and remove items with real-time feedback.
- **Clean Inventory Display**: A tabular treeview that lists healthy, validated entries.
- **Dynamic Indicators**: Small colored status tags displaying SAFE_MODE state and active database validation health.
- **Validation Warnings List**: A separate display highlighting isolated corrupted data entries, their values, and the specific validation constraint violated.
- **Structured Activity Log**: A scrolling audit trail showing concise action outcomes:
  `[21:09:39] ADD_SUCCESS → apple (+4)`
  `[21:09:42] VALIDATION_WARNING → Invalid quantity detected`
- **Quality Analysis Integration**: Pre-configured terminal targets for testing Pylint, Flake8, and Bandit results.

---

## Project Structure

- `inventory_system.py` - The original buggy implementation showing defects and security risks (retained for comparison).
- `clean_inventory_system.py` - The refactored entry point containing the Tkinter GUI console and CLI runner.
- `validator.py` - The validation module providing checking functions for names, types, and schema boundaries.
- `logger.py` - The logging module that writes structured audit trail records to `audit_log.json`.
- `analyzer.py` - The analytical module that checks database files and aggregates health metrics.

---

## How to Run the Tool

### Running the Graphical Interface
Execute the main script without any arguments:
```bash
python clean_inventory_system.py
```

### Running the Failure Simulations (CLI Mode)
To run a command-line simulation showing how validation checks prevent errors:
```bash
python clean_inventory_system.py --simulate
```

### Headless CLI Actions (Grading & Testing)
```bash
# Print formatted audit history in terminal
python clean_inventory_system.py --audit

# Print clean inventory report
python clean_inventory_system.py --report

# Run validation on a specific database file
python clean_inventory_system.py --validate --file inventory.json
```

---

## Static Code Analysis Quality Scores

By applying standard refactoring and static analysis rules, the project files achieve full compliance:

- **Pylint Score**: 10.00/10 (style compliance, docstrings, variable naming, and standard structures).
- **Flake8 Compliance**: 0 style violations (strict spacing, layout rules, and import hygiene).
- **Bandit Security Scan**: 0 vulnerabilities (removal of unsafe evaluations like `eval()`).

Verify the quality metrics manually using:
```bash
pylint clean_inventory_system.py validator.py logger.py analyzer.py
flake8 clean_inventory_system.py validator.py logger.py analyzer.py
bandit -r clean_inventory_system.py validator.py logger.py analyzer.py
```

---