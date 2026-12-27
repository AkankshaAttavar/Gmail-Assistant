import json
import csv
import os
from datetime import datetime

INVENTORY_FILE = "inventory.json"
LEDGER_FILE = "ledger.csv"


def load_inventory():
    with open(INVENTORY_FILE) as f:
        return json.load(f)


def save_inventory(inventory):
    with open(INVENTORY_FILE, "w") as f:
        json.dump(inventory, f, indent=2)


def check_movements(inventory, movements):
    problems = []
    for m in movements:
        if m.item_name not in inventory:
            problems.append(f"Unknown item: {m.item_name}")
        elif m.quantity <= 0:
            problems.append(f"Invalid quantity for {m.item_name}: {m.quantity}")
        elif m.movement_type == "taken" and m.quantity > inventory[m.item_name]["stock"]:
            stock = inventory[m.item_name]["stock"]
            problems.append(f"Not enough {m.item_name}: asked for {m.quantity}, only {stock} left")
    return problems


def log_to_ledger(rows):
    
    file_exists = os.path.exists(LEDGER_FILE)
    with open(LEDGER_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["date", "sender", "item", "type", "quantity", "stock_after", "email_id"])
        writer.writerows(rows)


def process_report(report, sender, email_id):
    if report.needs_clarification:
        return False, ["Needs clarification from sender"]

    inventory = load_inventory()
    problems = check_movements(inventory, report.movements)
    if problems:
        return False, problems

    rows = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    for m in report.movements:
        if m.movement_type == "taken":
            inventory[m.item_name]["stock"] -= m.quantity
        else:
            inventory[m.item_name]["stock"] += m.quantity
        rows.append([now, sender, m.item_name, m.movement_type, m.quantity, inventory[m.item_name]["stock"], email_id])

    save_inventory(inventory)
    log_to_ledger(rows)
    return True, []


def get_low_stock(inventory):
    return [
        f"{name}: {info['stock']} left (minimum {info['min_stock']})"
        for name, info in inventory.items()
        if info["stock"] < info["min_stock"]
    ]