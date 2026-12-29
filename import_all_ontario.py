import csv, re, urllib.request
from bs4 import BeautifulSoup

# 1. Load your existing 97 rows first so your custom booking URLs & parent orgs stay 100% intact
existing = {}
with open("data.csv", "r", encoding="utf-8") as f:
    first_line = f.readline()
    delim = "\t" if "\t" in first_line else ","
    f.seek(0)
    reader = csv.DictReader(f, delimiter=delim)
    fieldnames = reader.fieldnames
    for row in reader:
        key = (row["Facility_Name"].strip().lower(), row["Postal_Code"].replace(" ", "").upper())
        existing[key] = row

# 2. Fetch the 255-location master list from Ontario Waits
url = "https://ontariowaits.ca"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
soup = BeautifulSoup(html, "html.parser")

def get_region(fsa):
    p = fsa[0].upper()
    if p == "M": return "Toronto"
    if p == "K": return "East"
    if p == "N": return "West"
    if p == "P": return "North West" if fsa[:2] in ("P7", "P8", "P9") else "North East"
    if p == "L":
        return "West" if fsa[:2] in ("L2", "L3B", "L3C", "L3M", "L7L", "L7M", "L7N", "L7P", "L7R", "L7S", "L7T", "L8", "L9A", "L9B", "L9C", "L9G", "L9H", "L9K") else "Central"
    return "Central"

added = 0
updated_waits = 0

for li in soup.find_all("li"):
    txt = " ".join(li.get_text(" ", strip=True).split())
    m = re.search(r",\s*([A-Za-z\s\.\-']+),\s*([KLMNP]\d[A-Z]\s*\d[A-Z]\d)", txt)
    if not m:
        continue
    city = m.group(1).strip()
    postal = m.group(2).upper()
    if len(postal) == 6:
        postal = postal[:3] + " " + postal[3:]

    # Extract wait time
    wm = re.search(r"(0 to 2 weeks|2 to 4 weeks|4 to 6 weeks|6 to 8 weeks|8\+ weeks|No data available)", txt)
    wait = wm.group(1) if wm else "Check Portal"

    # Extract phone
    pm = re.search(r"(\d{3}-\d{3}-\d{4}(?:\s*ext\.\s*\d+)?)", txt)
    phone = pm.group(1) if pm else "Call Clinic"

    # Extract facility name & street address before ", City, POSTAL"
    prefix = txt[:m.start()].strip()
    # Split name from street number where possible
    am = re.search(r"\s+((?:Unit\s+[A-Z0-9\-]+\s*-\s*)?(?:LL\d+\s*-\s*)?(?:B\d+\s*-\s*)?\d+[\w\-\s/\.#]+)$", prefix)
    if am:
        name = prefix[:am.start()].strip()
        street = am.group(1).strip()
    else:
        name = prefix
        street = prefix
    address = f"{street}, {city}, {postal}"

    # Notes
    notes_parts = []
    if "English and French" in txt: notes_parts.append("English & French")
    if "Wheelchair accessible" in txt: notes_parts.append("Wheelchair accessible")
    notes_parts.append("OBSP accredited site")
    notes = "; ".join(notes_parts)

    key = (name.lower(), postal.replace(" ", ""))
    # Also check by postal code + similar name so we don't duplicate existing clinics
    matched_key = key if key in existing else next((k for k in existing if k[1] == key[1] and (k[0][:14] in key[0] or key[0][:14] in k[0])), None)

    if matched_key:
        if wait != "No data available":
            existing[matched_key]["Wait_Time"] = wait
            updated_waits += 1
    else:
        ftype = "Hospital" if any(w in name for w in ["Hospital", "Health Centre", "Health Sciences", "HealthCare", "Healthcare", "Hôpital", "General"]) else "Independent Clinic"
        existing[key] = {
            "Facility_Name": name,
            "Parent_Organization": name.split(" - ")[0].strip(),
            "Facility_Type": ftype,
            "Region": get_region(postal[:3]),
            "City": city,
            "Postal_Code": postal,
            "Address": address,
            "Wait_Time": wait,
            "Booking_Method": "Phone Only",
            "Booking_URL": "https://ontariowaits.ca",
            "Phone": phone,
            "Notes": notes
        }
        added += 1

with open("data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(existing.values())

print(f"Done! Added {added} new clinics and refreshed {updated_waits} wait times. Total locations: {len(existing)}")
