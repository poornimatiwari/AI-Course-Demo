"""Write a fictional ServiceNow incident export. Run: uv run sample_data.py"""
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

OUTPUT = Path(__file__).with_name("sample_incidents.xlsx")
END = datetime(2026, 12, 31, 18, 0)
DAYS = 180

# (weight, category, item, group, typical hours, short descriptions, fix)
ISSUES = [
    (18, "Network", "VPN Gateway", "Network Support", 9,
     ["VPN disconnects frequently", "VPN connection drops when working remotely", "Unable to connect to VPN"],
     "Updated the VPN client to the latest version and switched the profile to the secondary gateway."),
    (16, "Access", "Active Directory", "Service Desk", 3,
     ["Account locked out", "User account locked after password change", "Password reset required, account locked"],
     "Unlocked the account and cleared cached credentials on the laptop and mobile mail app."),
    (12, "Software", "Outlook", "End User Computing", 7,
     ["Outlook not syncing emails", "Outlook stuck on updating inbox", "Outlook emails not syncing"],
     "Rebuilt the Outlook profile and reduced the offline cache to 3 months."),
    (10, "Software", "SAP", "Application Support", 20,
     ["SAP login fails with timeout", "SAP session timeout error on login"],
     "Restarted the stuck application server work process and cleared the user's SAP sessions."),
    (8, "Hardware", "Office Printer", "End User Computing", 14,
     ["Printer not printing", "Print jobs stuck in printer queue"],
     "Cleared the print queue and restarted the print spooler service."),
    (5, "Hardware", "Laptop", "End User Computing", 30,
     ["Laptop running very slow", "Laptop freezing and slow performance"],
     "Removed unused startup programs and freed disk space."),
    (3, "Network", "Wi-Fi", "Network Support", 11,
     ["Wi-Fi not working in meeting room"], "Restarted the access point in the meeting room."),
    (2, "Software", "Teams", "End User Computing", 6,
     ["Teams microphone not detected"], "Selected the correct audio device and updated the driver."),
]


def build(seed: int = 7, count: int = 900) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    opened_times = sorted(END - timedelta(minutes=rng.randint(0, DAYS * 24 * 60)) for _ in range(count))
    for number, opened in enumerate(opened_times, start=1):
        _, category, item, group, hours, texts, fix = rng.choices(ISSUES, weights=[i[0] for i in ISSUES])[0]
        priority = rng.choices(["1 - Critical", "2 - High", "3 - Moderate", "4 - Low"], [3, 15, 57, 25])[0]
        reassigned = rng.choices([0, 1, 2, 3], [60, 24, 11, 5])[0]
        reopened = int(rng.random() < 0.07)
        duration = hours * rng.lognormvariate(0, 0.6) * (1 + 0.6 * reassigned + 0.8 * reopened)
        resolved = opened + timedelta(hours=duration)
        done = resolved <= END
        sla_hours = {"1": 4, "2": 8, "3": 24, "4": 72}[priority[0]]
        score = 4.6 - min(duration / 24, 2) - 0.35 * reassigned - 0.8 * reopened + rng.gauss(0, 0.5)
        rows.append({
            "Number": f"INC{number:07d}",
            "Opened": opened,
            "Resolved": resolved if done else None,
            "Short description": rng.choice(texts),
            "Category": category,
            "Configuration item": item,
            "Priority": priority,
            "Assignment group": group,
            "State": "Closed" if done else "In Progress",
            "Resolution notes": fix if done else "",
            "Reassignment count": reassigned,
            "Reopen count": reopened if done else 0,
            "Made SLA": duration <= sla_hours if done else None,
            "Contact type": rng.choices(["Phone", "Email", "Self-service"], [45, 35, 20])[0],
            # About half of users answer the survey.
            "CSAT": min(5, max(1, round(score))) if done and rng.random() < 0.5 else None,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    build().to_excel(OUTPUT, index=False)
    print(f"Wrote {OUTPUT}")
