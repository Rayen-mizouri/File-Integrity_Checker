import os
import hashlib
import json
import time
from datetime import datetime

# --- CONFIGURATION ---
DIRECTORY_TO_MONITOR = "."        
BASELINE_FILE = "baseline.json"   
LOG_FILE = "integrity_alerts.log" 
SCAN_INTERVAL = 60                

IGNORE_FILES = ["*.tmp", "*.swp"]
IGNORE_DIRS = [".git", ".cache"]

# --- HELPER FUNCTIONS ---

def current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def should_ignore(file_path):
    for pattern in IGNORE_FILES:
        if file_path.endswith(pattern):
            return True
    for dir_name in IGNORE_DIRS:
        if f"/{dir_name}/" in file_path.replace("\\", "/"):
            return True
    return False

def hash_file(file_path):
    sha256 = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            while chunk := f.read(4096):
                sha256.update(chunk)
        return sha256.hexdigest()
    except Exception as e:
        print(f"{current_time()} - Cannot hash '{file_path}': {e}")
        return None

def scan_directory(directory):
    file_hashes = {}
    for item in os.listdir(directory):
        item_path = os.path.join(directory, item)
        if os.path.isfile(item_path) and not should_ignore(item_path):
            file_hashes[item_path] = hash_file(item_path)
        elif os.path.isdir(item_path) and not should_ignore(item_path):
            file_hashes.update(scan_directory(item_path))
    return file_hashes

def save_baseline(file_hashes, filename=BASELINE_FILE):
    with open(filename, "w") as f:
        json.dump(file_hashes, f, indent=4)

def log_alert(alert):
    with open(LOG_FILE, "a") as f:
        f.write(f"{current_time()} - {alert}\n")

def compare_baseline(baseline_file, current_hashes):
    try:
        with open(baseline_file, "r") as f:
            baseline_hashes = json.load(f)
    except FileNotFoundError:
        print(f"{current_time()} - Baseline file '{baseline_file}' not found! Creating new baseline...")
        save_baseline(current_hashes, baseline_file)
        return
    except Exception as e:
        print(f"{current_time()} - Error reading baseline: {e}")
        return

    alerts = []

    for path, old_hash in baseline_hashes.items():
        if path in current_hashes:
            if current_hashes[path] != old_hash:
                alerts.append(f"[MODIFIED] {path}")
        else:
            alerts.append(f"[DELETED] {path}")

    for path in current_hashes:
        if path not in baseline_hashes:
            alerts.append(f"[NEW] {path}")

    if alerts:
        print(f"{current_time()} - ALERTS DETECTED:")
        for alert in alerts:
            print(f"{current_time()} - {alert}")
            log_alert(alert)
    else:
        print(f"{current_time()} - [OK] No changes detected.")

# --- MAIN LOOP WITH COUNTDOWN ---

if __name__ == "__main__":
    while True:
        print(f"{current_time()} - Starting scan...")
        current_scan = scan_directory(DIRECTORY_TO_MONITOR)
        compare_baseline(BASELINE_FILE, current_scan)

        # Countdown until next scan
        for remaining in range(SCAN_INTERVAL, 0, -1):
            print(f"\rNext scan in: {remaining:2d} seconds", end="", flush=True)
            time.sleep(1)
        print("\n")  # Move to next line after countdown
                           #  By: 乇ﾚムんの丂ｲ
