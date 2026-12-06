"""Replace the old ball-pen sample data in cmms.db with robotic arm line equipment.
Run from the folder that contains cmms_app.py:  python seed_arm_equipment.py
"""
import shutil
from datetime import date, timedelta

from cmms_database import CMmsDatabase

# name, description, location, part_number, interval (days), days since last maintenance
EQUIPMENT = [
    ("Servo test rig", "Tests servo range of motion and jitter", "Component QC", "EQ-001", 90, 40),
    ("Calibration fixture", "Measures arm position error at final QC", "Final QC", "EQ-002", 60, 75),
    ("Firmware flashing station", "Flashes and self-tests controller boards", "Sub-assembly", "EQ-003", 180, 100),
    ("Assembly gripper", "Picks parts for final assembly", "Final assembly", "EQ-004", 90, 70),
    ("Screwdriving unit", "Fastens M3 screws on joints and links", "Final assembly", "EQ-005", 120, 20),
    ("Conveyor belt", "Moves parts between stations", "Line", "EQ-006", 30, 25),
    ("Measuring station", "Checks link length and straightness", "Component QC", "EQ-007", 60, 10),
    ("Packaging unit", "Boxes and labels finished arms", "Packaging", "EQ-008", 90, 15),
    ("Servo cooling fan", "Cools servos, prevents overheat faults", "Final assembly", "EQ-009", 14, 12),
    ("Wire crimping tool", "Crimps connectors on the wiring harness", "Sub-assembly", "EQ-010", 45, 60),
]
TABLES = ["change_history", "maintenance_instructions", "maintenance_records", "parts"]

shutil.copyfile("cmms.db", "cmms_backup.db")
print("Backup saved as cmms_backup.db")

db = CMmsDatabase()
for table in TABLES:
    try:
        db.cursor.execute("DELETE FROM " + table)
    except Exception as exc:  # noqa: BLE001
        print("Skipped", table, "-", exc)
db.conn.commit()

for name, desc, loc, number, interval, days_ago in EQUIPMENT:
    part_id = db.add_part(name, desc, loc, number)
    if not part_id:
        print("Could not add", name)
        continue
    last = (date.today() - timedelta(days=days_ago)).isoformat()
    db.update_maintenance_record(part_id, last, interval, "Maintenance team", "Initial record")
    print("Added", name)
db.close()
print("Done. Restart cmms_app.py and open the Alerts page.")
