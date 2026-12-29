import csv
import hashlib
import json
import secrets
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / "certificates.json"
LOG = HERE / "issued.csv"
SITE = json.loads((HERE / "site.json").read_text(encoding="utf-8"))["address"] + "/check"
ROUNDS = 300000
LETTERS = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
COURSES = [
    ("CS", "Communication Skills"),
    ("TNA", "Training Needs Analysis"),
    ("LA", "Learning Associate Level"),
    ("LS1", "Learning Specialist 1"),
    ("LS2", "Learning Specialist 2"),
    ("LS3", "Learning Specialist 3"),
    ("TTT", "Train the Trainer (TTT)"),
    ("TOT", "Training of Trainers (TOT)"),
    ("PM", "Performance Management"),
    ("ID", "Instructional Design"),
]
KINDS = [("achievement", "Achievement (passed the assessment)"), ("attendance", "Attendance only")]
FORMATS = [("online", "Online"), ("person", "In person"), ("both", "Online and in person")]


def derive(code, purpose):
    return hashlib.pbkdf2_hmac("sha256", code.encode(), f"mm-{purpose}".encode(), ROUNDS)


def scramble(data, key):
    stream = b""
    block = 0
    while len(stream) < len(data):
        stream += hashlib.sha256(key + block.to_bytes(4, "big")).digest()
        block += 1
    return bytes(a ^ b for a, b in zip(data, stream))


def load():
    return json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else {}


def save(registry):
    REGISTRY.write_text(json.dumps(registry, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def choose(title, options):
    print(f"\n{title}")
    for number, option in enumerate(options, 1):
        print(f"  {number}. {option[1]}")
    while True:
        answer = input("Number: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]


def ask_date():
    while True:
        answer = input(f"\nCompletion date, YYYY-MM-DD (Enter for {date.today()}): ").strip()
        try:
            return date.fromisoformat(answer) if answer else date.today()
        except ValueError:
            print("Write it like 2027-01-31.")


def ask_hours():
    while True:
        answer = input("\nTraining hours: ").strip()
        try:
            hours = float(answer)
        except ValueError:
            continue
        if 0 < hours < 1000:
            return int(hours) if hours.is_integer() else hours


def ask_name():
    while True:
        answer = " ".join(input("\nParticipant name, as printed: ").split())
        if answer:
            return answer


def issue():
    course = choose("Course", COURSES)
    kind = choose("Certificate", KINDS)
    name = ask_name()
    day = ask_date()
    hours = ask_hours()
    style = choose("Format", FORMATS)
    prefix = "AT" if kind[0] == "attendance" else course[0]
    tail = "".join(secrets.choice(LETTERS) for _ in range(8))
    code = f"MM-{prefix}-{tail[:4]}-{tail[4:]}"
    record = {"n": name, "c": course[0], "k": kind[0], "d": day.isoformat(), "h": hours, "f": style[0]}
    data = json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode()
    registry = load()
    registry[derive(code, "find").hex()] = scramble(data, derive(code, "read")).hex()
    save(registry)
    new = not LOG.exists()
    with LOG.open("a", newline="", encoding="utf-8-sig" if new else "utf-8") as file:
        writer = csv.writer(file)
        if new:
            writer.writerow(["Certificate ID", "Name", "Course", "Type", "Date", "Hours", "Format"])
        writer.writerow([code, name, course[1], kind[0], day, hours, style[1]])
    link = f"{SITE}?id={code}"
    linkedin = "https://www.linkedin.com/profile/add?" + urlencode({
        "startTask": "CERTIFICATION_NAME", "name": course[1], "organizationName": "Mostafa Mahmoud",
        "issueYear": day.year, "issueMonth": day.month, "certId": code, "certUrl": link})
    print(f"\nCertificate ID:  {code}\nCheck link:      {link}\nAdd to LinkedIn: {linkedin}")
    print("\nCommit and push certificates.json. The link works after the site updates.")


def remove(code):
    registry = load()
    if registry.pop(derive(code.strip().upper(), "find").hex(), None) is None:
        print("No certificate has that ID.")
        return
    save(registry)
    print("Removed. Commit and push certificates.json.")


if len(sys.argv) == 3 and sys.argv[1] == "remove":
    remove(sys.argv[2])
elif len(sys.argv) == 1:
    issue()
else:
    print("Use:  py issue.py   or   py issue.py remove MM-CS-XXXX-XXXX")
