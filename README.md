# Hospital Appointment and Triage Management System

A Python + CustomTkinter desktop application. It manages hospital patient and doctor records in CSV files, scores patient urgency using rule-based triage, 
prevents scheduling clashes, and generates reports and bills.

## Key Features
- **Patient & Doctor Records:** Add, search, update, and delete records (with auto-generated IDs, input validation, and confirmation prompts).
- **Rule-Based Triage:** Computes a priority score from severity, symptoms, medical condition, and age risk (<5 or 60+), assigning **Critical** (>80), **High** (≥50), **Medium** (≥20), or **Low** levels.
- **Smart Scheduling & Clash Detection:** Checks doctor and patient slot clashes, recommends the next available slot (up to 30 days), and allocates Critical cases to the earliest free slot in the department.
- **Appointment Management:** View all appointments, view the priority queue, check patient history, reschedule, update status, and cancel appointments.
- **Reports & Billing:** View doctor workload summaries, hospital statistics, and itemized patient bills (including emergency charges and discounts where applicable).

## Data Storage & Project Files
Records are stored locally in CSV files:
- `patients.csv`
- `doctors.csv`
- `appointments.csv`

*(Make sure the main Python script and these CSV files are in the same project folder.)*

## Requirement
Install Python 3 and `customtkinter`:
   ```bash
   pip install customtkinter
