import customtkinter as ctk
import csv
import os
from datetime import datetime, date, timedelta
from tkinter import messagebox

# 1. DATA STORAGE (CSV handling) (Shreya)

# CSV files are kept in the same folder as this program, wherever it is run from
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
PATIENT_FILE = os.path.join(BASE_FOLDER, "patients.csv")
DOCTOR_FILE = os.path.join(BASE_FOLDER, "doctors.csv")
APPOINTMENT_FILE = os.path.join(BASE_FOLDER, "appointments.csv")

# Column names (header row) of each CSV file
PATIENT_FIELDS = ["patient_id", "name", "age", "gender", "phone", "address"]
DOCTOR_FIELDS = ["doctor_id", "doctor_name", "department", "specialization", "working_hours"]
APPOINTMENT_FIELDS = ["appointment_id", "patient_id", "doctor_id", "date", "slot","priority_score", "priority_level", "status"]

# The hospital's fixed appointment slots (start time of each one-hour slot).
ALLOWED_SLOTS = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00"]

# Doctors already in the file
SAMPLE_DOCTORS = [
    ["D0001", "Dr. Anil Sharma", "Cardiology", "Heart Specialist", "09:00-17:00"],
    ["D0002", "Dr. Meera Iyer", "Cardiology", "Cardiac Surgeon", "09:00-17:00"],
    ["D0003", "Dr. Rohan Verma", "General Medicine", "Physician", "09:00-17:00"],
    ["D0004", "Dr. Kavita Singh", "Orthopedics", "Bone and Joint Specialist", "09:00-17:00"],
    ["D0005", "Dr. Sanjay Gupta", "Pediatrics", "Child Specialist", "09:00-17:00"],
]

#Create any missing CSV file with its header row (runs at startup).
def initialize_files():
    files = [(PATIENT_FILE, PATIENT_FIELDS),
             (DOCTOR_FILE, DOCTOR_FIELDS),
             (APPOINTMENT_FILE, APPOINTMENT_FIELDS)]
    for filename, fieldnames in files:
        if not os.path.exists(filename):
            with open(filename, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(fieldnames)
                if filename == DOCTOR_FILE:
                    writer.writerows(SAMPLE_DOCTORS)

#Return every row of a CSV file as a list of dictionaries.
def load_data(filename):
    if not os.path.exists(filename):
        initialize_files()
    with open(filename, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))      # DictReader turns each row into {column: value}

#Rewrite a whole CSV file from a list of dictionaries (used after edits and deletions).
def save_data(filename, rows, fieldnames):
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

#Add one new row at the end of a CSV file without touching the other rows.
def append_record(filename, record, fieldnames):
    with open(filename, "a", newline="", encoding="utf-8") as file:
        csv.DictWriter(file, fieldnames=fieldnames).writerow(record)

#Return the next unused ID such as P0001 or D0003 by finding the highest number in the file.
def generate_id(prefix, filename, column, digits=4):
    highest_number = 0
    for row in load_data(filename):
        row_id = row.get(column, "").strip().upper()
        number_part = row_id[len(prefix):]        # cut off the prefix: "P0007" -> "0007"
        if row_id.startswith(prefix) and number_part.isdigit():
            highest_number = max(highest_number, int(number_part))
    return prefix + str(highest_number + 1).zfill(digits)     # zfill(4): 7 -> "0007"

def _read_patients():
    return load_data(PATIENT_FILE)

def _write_patients(patients):
    save_data(PATIENT_FILE, patients, PATIENT_FIELDS)

#Letters, spaces and dots only (dots allow names like 'Dr. Mehta').
def _valid_name(name):
    return len(name) >= 2 and name.replace(" ", "").replace(".", "").isalpha()

#10-digit Indian mobile number: starts with 6, 7, 8 or 9.
def _valid_phone(phone):
    return len(phone) == 10 and phone.isdigit() and phone[0] in "6789"

# Turns a list of rows into a neat text table (used by every "view" window) 
def make_table(headers, rows):
    widths = []
    for header in headers:
        widths.append(len(header))
    for row in rows:
        for i in range(len(row)):
            if len(str(row[i])) > widths[i]:
                widths[i] = len(str(row[i]))          # every column is as wide as its longest value

    line = "-" * (sum(widths) + 3 * len(widths))
    table = line + "\n"
    for i in range(len(headers)):
        table += headers[i].ljust(widths[i] + 3)      # ljust pads with spaces on the right
    table += "\n" + line + "\n"
    for row in rows:
        for i in range(len(row)):
            table += str(row[i]).ljust(widths[i] + 3)
        table += "\n"
    return table + line


# ====================================================================
# 2. PATIENT MANAGEMENT  (Sonal)
# ====================================================================
#Return True if patient_id exists in patients.csv; otherwise False.
def patient_exists(patient_id):
    patient_id = patient_id.strip().upper()
    return any(patient["patient_id"].strip().upper() == patient_id for patient in _read_patients())

#Generate the next ID in the format P0001, P0002, etc.
def generate_patient_id():
    return generate_id("P", PATIENT_FILE, "patient_id")

#Validate and save a new patient. Return (True, new_patient_id) or (False, error_message).
def add_patient(name, age_text, gender, phone, address):
    name = name.strip()
    age_text = age_text.strip()
    phone = phone.strip()
    address = address.strip()

    if not _valid_name(name):
        return False, "Please enter a valid name using letters."
    if not (age_text.isdigit() and 0 <= int(age_text) <= 120):
        return False, "Age must be a whole number between 0 and 120."
    if gender.lower() not in ("male", "female", "other"):
        return False, "Select Male, Female or Other."
    if not _valid_phone(phone):
        return False, "Enter a valid 10-digit Indian mobile number."
    if not address:
        return False, "Address cannot be empty."

    patient_id = generate_patient_id()
    patients = _read_patients()
    patients.append({"patient_id": patient_id,"name": name,"age": str(int(age_text)),"gender": gender.capitalize(),"phone": phone,"address": address,})
    _write_patients(patients)
    return True, patient_id

#Return one patient's complete record as a dictionary, or None.
def get_patient(patient_id):
    patient_id = patient_id.strip().upper()
    for patient in _read_patients():
        if patient["patient_id"].strip().upper() == patient_id:
            return patient
    return None

#Edit one stored field of a patient. Return (True/False, message).
def update_patient(patient_id, field, value):
    patient_id = patient_id.strip().upper()
    value = value.strip()
    patients = _read_patients()

    for patient in patients:
        if patient["patient_id"].strip().upper() == patient_id:
            if field == "Name":
                if not _valid_name(value):
                    return False, "Invalid name. No changes were saved."
                patient["name"] = value
            elif field == "Age":
                if not value.isdigit() or not 0 <= int(value) <= 120:
                    return False, "Invalid age. No changes were saved."
                patient["age"] = value
            elif field == "Gender":
                if value.lower() not in ("male", "female", "other"):
                    return False, "Invalid gender. No changes were saved."
                patient["gender"] = value.title()
            elif field == "Phone":
                if not _valid_phone(value):
                    return False, "Invalid phone number. No changes were saved."
                patient["phone"] = value
            elif field == "Address":
                if not value:
                    return False, "Address cannot be empty. No changes were saved."
                patient["address"] = value
            else:
                return False, "Please choose the detail to update."

            _write_patients(patients)
            return True, "Patient details updated successfully."

    return False, "Patient ID not found."

#Format a list of patient dictionaries as a text table.
def patients_table(patients):
    rows = []
    for patient in patients:
        rows.append([patient["patient_id"], patient["name"], patient["age"],
                     patient["gender"], patient["phone"], patient["address"]])
    return make_table(["Patient ID", "Name", "Age", "Gender", "Phone", "Address"], rows)

#Return all registered patients as a formatted table (text).
def view_all_patients():
    patients = _read_patients()
    if not patients:
        return "No patient records found."
    return patients_table(patients)

#Find patients whose name or phone number contains the keyword. Returns a list.
def search_patient(keyword):
    keyword = keyword.strip().lower()
    if not keyword:
        return []
    return [patient for patient in _read_patients() if keyword in patient["name"].lower() or keyword in patient["phone"].lower()]

#(report: 'delete patients'): remove a patient who has no booked appointment.
def delete_patient(patient_id):
    patient_id = patient_id.strip().upper()
    for appointment in load_data(APPOINTMENT_FILE):
        if appointment["patient_id"] == patient_id and appointment["status"] == "booked":
            return False, "This patient still has booked appointments. Cancel them first."

    patients = _read_patients()
    remaining = []
    for patient in patients:
        if patient["patient_id"].strip().upper() != patient_id:
            remaining.append(patient)
    if len(remaining) == len(patients):
        return False, "Patient ID not found."
    _write_patients(remaining)
    return True, "Patient deleted successfully."

# ====================================================================
# 3. INPUT READING AND VALIDATION  (Sonal)
# ====================================================================
#Remove surrounding spaces from a Patient ID and make it upper case.
def read_patient_id(text):
    return text.strip().upper()

#Read department names from doctors.csv.
def _get_departments():
    if not os.path.exists(DOCTOR_FILE):
        initialize_files()
    with open(DOCTOR_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or "department" not in reader.fieldnames:
            return []
        return sorted({row["department"].strip() for row in reader if row.get("department", "").strip()})

#Check department, symptoms, severity and condition.
#Return (details_dictionary, "") or (None, error_message).
def read_medical_details(department, symptoms, severity, condition):
    departments = _get_departments()
    if not departments:
        return None, "No departments found. Add doctor records first."

    department_lookup = {item.lower(): item for item in departments}
    department = department.strip()
    if department.lower() not in department_lookup:
        return None, "Please select a department from the list."
    department = department_lookup[department.lower()]    # use the spelling stored in doctors.csv

    symptoms = symptoms.strip()
    if not symptoms:
        return None, "Symptoms cannot be empty."

    severity = severity.strip().title()
    if severity not in ("Mild", "Moderate", "Severe", "Critical"):
        return None, "Choose Mild, Moderate, Severe or Critical."

    condition = condition.strip()
    if not condition:
        return None, "Condition cannot be empty (choose 'None' if there is no condition)."

    return {"department": department,"symptoms": symptoms,"severity": severity,"condition": condition,}, ""

#Collect doctor, appointment date and time slot (extra spaces removed).
def read_appointment_details(doctor, appointment_date, slot):
    return doctor.strip(), appointment_date.strip(), slot.strip()

#Return True only for a real DD-MM-YYYY date that is not in the past.
def validate_date(date_string):
    try:
        parsed_date = datetime.strptime(date_string, "%d-%m-%Y").date()
        # Enforce the exact requested format, including leading zeroes.
        if parsed_date.strftime("%d-%m-%Y") != date_string:
            return False
        return parsed_date >= date.today()
    except ValueError:
        return False

#Return True if slot exactly matches one of the allowed time slots.
def validate_slot(slot):
    return slot.strip() in ALLOWED_SLOTS

#Validate doctor, date and slot.
def validate_input(doctor, appointment_date, slot):
    if not os.path.exists(DOCTOR_FILE):
        return False, "doctors.csv was not found."

    doctor_found = False
    with open(DOCTOR_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        required_columns = {"doctor_id", "doctor_name"}
        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            return False, "doctors.csv must contain doctor_id and doctor_name columns."

        for row in reader:
            doctor_id = row.get("doctor_id", "").strip()
            doctor_name = row.get("doctor_name", "").strip()
            if (doctor.strip().lower() == doctor_id.lower() or doctor.strip().lower() == doctor_name.lower()):
                doctor_found = True
                break

    if not doctor_found:
        return False, "Doctor does not exist in doctors.csv."
    if not validate_date(appointment_date.strip()):
        return False, "Date is invalid, not DD-MM-YYYY, or is in the past."
    if not validate_slot(slot):
        return False, "Time slot is not one of the hospital's allowed slots."
    return True, "All inputs are valid."

#Display a clear error message.
def show_error(message):
    messagebox.showerror("Error", message)

# ====================================================================
# 4. PRIORITY CALCULATION  (Ashi)
# ====================================================================
SEVERITY_SCORES = {"mild": 10, "moderate": 30, "severe": 50,"critical": 90}    
SYMPTOM_SCORES = {"chest pain": 30, "breathlessness": 25, "bleeding": 20}
CONDITION_SCORES = {"diabetes": 15, "heart disease": 25, "pregnancy": 20}

#Convert the severity (mild/moderate/severe/critical) into points.
def get_severity_score(severity):
    return SEVERITY_SCORES.get(severity.strip().lower(), 0)     # .get(..., 0) gives 0 for unknown words

#Add points for every high-risk keyword found in the symptoms text.
def get_symptom_score(symptoms):
    score = 0
    text = symptoms.lower()
    for keyword in SYMPTOM_SCORES:
        if keyword in text:        # 'in' finds the keyword anywhere inside the typed sentence
            score += SYMPTOM_SCORES[keyword]
    return score

#Add points for existing conditions and for age risk (child under 5 or senior 60+).
def get_condition_score(condition, age=None):
    score = 0
    text = condition.lower()
    for keyword in CONDITION_SCORES:
        if keyword in text:
            score += CONDITION_SCORES[keyword]
    if age is not None and (age < 5 or age >= 60):
        score += 10
    return score

#Convert the total score into a priority level.
def assign_priority_level(score):
    if score > 80:
        return "Critical"
    elif score >= 50:
        return "High"
    elif score >= 20:
        return "Medium"
    else:
        return "Low"

#Return (total_score, priority_level).
def calculate_priority(symptoms, severity, condition, age=None):
    severity_score = get_severity_score(severity)
    symptom_score = get_symptom_score(symptoms)
    condition_score = get_condition_score(condition, age)

    total_score = (severity_score +symptom_score +condition_score)

    priority_level = assign_priority_level(total_score)
    return total_score, priority_level

# ====================================================================
# 5. DOCTOR MANAGEMENT  (Ashi)
# ====================================================================
#Save a new doctor in doctors.csv. Return (True/False, message).
def add_doctor(doctor_id, name, department, specialization, working_hours):
    name = name.strip()
    department = department.strip()
    specialization = specialization.strip()
    working_hours = working_hours.strip()

    if not _valid_name(name):
        return False, "Please enter a valid doctor name."
    if not department or not specialization or not working_hours:
        return False, "All fields are required."
    if doctor_exists(doctor_id):
        return False, "This Doctor ID already exists."

    # If the department already exists (ignoring capital letters), reuse its stored spelling
    for existing in _get_departments():
        if existing.lower() == department.lower():
            department = existing

    doctor = {"doctor_id": doctor_id,"doctor_name": name,"department": department,"specialization": specialization,"working_hours": working_hours}
    append_record(DOCTOR_FILE, doctor, DOCTOR_FIELDS)
    return True, "Doctor added successfully."

#Return all doctors of one department.
def get_doctors_by_department(department):
    result = []
    for doctor in load_data(DOCTOR_FILE):
        if doctor["department"].lower() == department.lower():
            result.append(doctor)
    return result

#Return True if the Doctor ID is present in doctors.csv.
def doctor_exists(doctor_id):
    for doctor in load_data(DOCTOR_FILE):
        if doctor["doctor_id"].upper() == doctor_id.strip().upper():
            return True
    return False

#Return all doctors as a formatted table (text).
def view_all_doctors():
    doctors = load_data(DOCTOR_FILE)
    if not doctors:
        return "No doctor records found."
    rows = []
    for doctor in doctors:
        rows.append([doctor["doctor_id"], doctor["doctor_name"], doctor["department"],
                     doctor["specialization"], doctor["working_hours"]])
    return make_table(["Doctor ID", "Name", "Department", "Specialization", "Working Hours"], rows)

#NEW (report: 'delete doctors'): remove a doctor who has no booked appointments.
def delete_doctor(doctor_id):
    doctor_id = doctor_id.strip().upper()
    for appointment in load_data(APPOINTMENT_FILE):
        if appointment["doctor_id"] == doctor_id and appointment["status"] == "booked":
            return False, "This doctor still has booked appointments. Cancel or reschedule them first."

    doctors = load_data(DOCTOR_FILE)
    remaining = []
    for doctor in doctors:
        if doctor["doctor_id"].upper() != doctor_id:
            remaining.append(doctor)
    if len(remaining) == len(doctors):
        return False, "Doctor ID not found."
    save_data(DOCTOR_FILE, remaining, DOCTOR_FIELDS)
    return True, "Doctor deleted successfully."

#Return every appointment of a doctor on a given date.
def get_doctor_schedule(doctor_id, date, appointments):
    schedule = []
    for appointment in appointments:
        if (appointment["doctor_id"]== doctor_id and appointment["date"]== date):
            schedule.append(appointment)
    return schedule

#Return the slots of the day on which the doctor has no appointment.
def get_available_slots(doctor_id, date, appointments):
    booked_slots = []
    for appointment in appointments:
        if (appointment["doctor_id"]== doctor_id and appointment["date"]== date and appointment["status"] != "cancelled"):
            booked_slots.append(appointment["slot"])

    available_slots = []
    for slot in ALLOWED_SLOTS:
        if slot not in booked_slots:
            available_slots.append(slot)
    return available_slots

# ====================================================================
# 6. SCHEDULING AND SLOT ALLOCATION  (Sukruti)
# ====================================================================
#Clash detection: the slot is not free if the doctor OR the patient already has it.
def is_slot_free(doctor_id, patient_id, date, slot, appointments):
    for appointment in appointments:
        if appointment["status"] != "cancelled":
            if (appointment["date"] == date and appointment["slot"] == slot):
                if (appointment["doctor_id"] == doctor_id or appointment["patient_id"] == patient_id):
                    return False
    return True

#Return (date, slot) of the next free slot of this doctor, or (None, None).
def find_next_slot(doctor_id, date, slot, appointments, patient_id=""):
    for day_number in range(30):
        for current_slot in ALLOWED_SLOTS:
            if current_slot >= slot:     # on the first day only slots from the requested one onwards
                if is_slot_free(doctor_id, patient_id, date,current_slot, appointments):
                    return date, current_slot
        # nothing free today: go to the next day and start again from the first slot
        next_day = datetime.strptime(date, "%d-%m-%Y") + timedelta(days=1)
        date = next_day.strftime("%d-%m-%Y")
        slot = "00:00"
    return None, None

#Earliest free slot among ALL doctors of the department. Returns (doctor_id, date, slot).
def emergency_allocation(department, doctors, appointments, patient_id=""):
    today = date.today()
    now_time = datetime.now().strftime("%H:%M")

    for day_number in range(30):
        current_date = (today + timedelta(days=day_number)).strftime("%d-%m-%Y")
        for slot in ALLOWED_SLOTS:
            if day_number == 0 and slot <= now_time:
                continue                  # this slot has already started today
            for doctor in doctors:
                if doctor["department"].lower() == department.lower():
                    if is_slot_free(doctor["doctor_id"], patient_id, current_date,slot, appointments):
                        return doctor["doctor_id"], current_date, slot
    return None, None, None

#Add the booking to the list and to appointments.csv. Returns the new appointment ID or None.
def save_appointment(patient_id, doctor_id, date, slot,priority_score, priority_level, appointments):
    if not is_slot_free(doctor_id, patient_id, date,slot, appointments):
        return None

    appointment_id = "A" + str(len(appointments) + 1)

    new_appointment = {
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "date": date,
        "slot": slot,
        "priority_score": priority_score,
        "priority_level": priority_level,
        "status": "booked"
    }
    appointments.append(new_appointment)
    save_data(APPOINTMENT_FILE, appointments, APPOINTMENT_FIELDS)
    return appointment_id


# ====================================================================
# 7. APPOINTMENT MANAGEMENT  (Sukruti)
# ====================================================================
#Return the booking summary of one appointment as text.
def display_confirmation(appointment_id, appointments, patients, doctors):
    for appointment in appointments:
        if appointment["appointment_id"] == appointment_id:
            patient_name = "Unknown"
            for patient in patients:
                if patient["patient_id"] == appointment["patient_id"]:
                    patient_name = patient["name"]
            doctor_name = "Unknown"
            for doctor in doctors:
                if doctor["doctor_id"] == appointment["doctor_id"]:
                    doctor_name = doctor["doctor_name"] + " (" + doctor["department"] + ")"

            return ("Appointment ID: " + appointment_id + "\n" +
                    "Patient: " + appointment["patient_id"] + " - " + patient_name + "\n" +
                    "Doctor: " + appointment["doctor_id"] + " - " + doctor_name + "\n" +
                    "Date: " + appointment["date"] + "\n" +
                    "Slot: " + appointment["slot"] + "\n" +
                    "Priority: " + appointment["priority_level"] +
                    " (score " + str(appointment["priority_score"]) + ")\n" +
                    "Status: " + appointment["status"])
    return "Appointment not found."

#Format a list of appointment dictionaries as a text table.
def appointments_table(appointments):
    rows = []
    for appointment in appointments:
        rows.append([appointment["appointment_id"], appointment["patient_id"],appointment["doctor_id"], appointment["date"], appointment["slot"],
                     appointment["priority_score"], appointment["priority_level"],appointment["status"]])
    return make_table(["Appt ID", "Patient", "Doctor", "Date", "Slot","Score", "Priority", "Status"], rows)

def view_all_appointments(appointments):
    if not appointments:
        return "No appointments found."
    return appointments_table(appointments)

def view_patient_appointments(patient_id, appointments):
    history = []
    for appointment in appointments:
        if appointment["patient_id"] == patient_id:
            history.append(appointment)
    if not history:
        return "No appointments found for this patient."
    return appointments_table(history)

def view_doctor_appointments(doctor_id, date, appointments):
    booked = []
    for appointment in get_doctor_schedule(doctor_id, date, appointments):
        if appointment["status"] == "booked":
            booked.append(appointment)
    if not booked:
        return "No booked appointments for this doctor on " + date + "."
    return appointments_table(booked)

#Booked appointments sorted by priority score, highest first.
def view_priority_queue(appointments):
    queue = []
    for appointment in appointments:
        if appointment["status"] == "booked":
            queue.append(appointment)

    queue.sort(key=lambda x: int(x["priority_score"]), reverse=True)
    if not queue:
        return "No booked appointments in the queue."
    return appointments_table(queue)

def cancel_appointment(appointment_id, appointments):
    for appointment in appointments:
        if appointment["appointment_id"] == appointment_id:
            if appointment["status"] == "booked":
                appointment["status"] = "cancelled"
                save_data(APPOINTMENT_FILE, appointments, APPOINTMENT_FIELDS)
                return True, "Appointment cancelled."
            return False, "Appointment cannot be cancelled."
    return False, "Appointment not found."

def reschedule_appointment(appointment_id, new_date,new_slot, appointments):
    for appointment in appointments:
        if appointment["appointment_id"] == appointment_id:
            if appointment["status"] != "booked":
                return False, "Appointment cannot be rescheduled."

            old_date = appointment["date"]
            old_slot = appointment["slot"]

            # Temporarily cancel it so the appointment does not clash with itself
            appointment["status"] = "cancelled"

            if is_slot_free(appointment["doctor_id"],appointment["patient_id"],new_date,new_slot,appointments):
                appointment["date"] = new_date
                appointment["slot"] = new_slot
                appointment["status"] = "booked"
                save_data(APPOINTMENT_FILE, appointments, APPOINTMENT_FIELDS)
                return True, "Appointment rescheduled successfully."
            else:
                appointment["date"] = old_date
                appointment["slot"] = old_slot
                appointment["status"] = "booked"
                return False, "New slot is not available."
    return False, "Appointment not found."


def update_appointment_status(appointment_id, new_status,appointments):
    valid_statuses = ["booked", "completed", "cancelled"]
    if new_status not in valid_statuses:
        return False, "Invalid status."

    for appointment in appointments:
        if appointment["appointment_id"] == appointment_id:
            appointment["status"] = new_status
            save_data(APPOINTMENT_FILE, appointments, APPOINTMENT_FIELDS)
            return True, "Appointment status updated."
    return False, "Appointment not found."

# ====================================================================
# 8. MAIN WORKFLOW, REPORTS AND GUI (Shreya)
# ====================================================================
#Return the appointment dictionary with this ID, or None.
def find_appointment(appointment_id, appointments):
    for appointment in appointments:
        if appointment["appointment_id"] == appointment_id:
            return appointment
    return None

#Slot free? -> (No: find next slot) -> Save to appointment.Returns (appointment_id, note). appointment_id is None if the booking failed.
def book_appointment(patient_id, doctor_id, appointment_date, slot, score, level):
    appointments = load_data(APPOINTMENT_FILE)
    note = ""

    if not is_slot_free(doctor_id, patient_id, appointment_date, slot, appointments):
        new_date, new_slot = find_next_slot(doctor_id, appointment_date, slot, appointments, patient_id)
        if new_date is None:
            return None, "No free slot was found for this doctor in the next 30 days."
        note = ("The requested slot was not free.\nNext free slot assigned: "+ new_date + " at " + new_slot)
        appointment_date, slot = new_date, new_slot

    appointment_id = save_appointment(patient_id, doctor_id, appointment_date, slot,score, level, appointments)
    if appointment_id is None:
        return None, "Slot is not available."
    return appointment_id, note


# -------------------- Reports (statistics, workload, bill) --------------------

# Consultation fee for each department (any other department uses DEFAULT_FEE)
DEPARTMENT_FEES = {"Cardiology": 800, "General Medicine": 400, "Orthopedics": 600, "Pediatrics": 500}
DEFAULT_FEE = 500
EMERGENCY_CHARGE = 1000       # extra charge for Critical (emergency) cases
SENIOR_DISCOUNT = 0.10        # 10% discount for patients aged 60 or more

#Number of appointments handled by each doctor, marked Busy / Average / Less busy.
def doctor_workload_report():
    doctors = load_data(DOCTOR_FILE)
    appointments = load_data(APPOINTMENT_FILE)
    if not doctors:
        return "No doctor records found."

    workload = []          # one entry per doctor: [doctor, booked, completed, cancelled]
    total_active = 0       # booked + completed appointments of all doctors together
    for doctor in doctors:
        booked = 0
        completed = 0
        cancelled = 0
        for appointment in appointments:
            if appointment["doctor_id"] == doctor["doctor_id"]:
                if appointment["status"] == "booked":
                    booked += 1
                elif appointment["status"] == "completed":
                    completed += 1
                else:
                    cancelled += 1
        workload.append([doctor, booked, completed, cancelled])
        total_active += booked + completed

    average = total_active / len(doctors)
    rows = []
    for doctor, booked, completed, cancelled in workload:
        active = booked + completed
        if active > average:
            load = "Busy"
        elif active < average:
            load = "Less busy"
        else:
            load = "Average"
        rows.append([doctor["doctor_id"], doctor["doctor_name"], doctor["department"],
                     booked, completed, cancelled, load])

    table = make_table(["Doctor ID", "Name", "Department", "Booked", "Completed",
                        "Cancelled", "Workload"], rows)
    return table + "\n\nAverage appointments per doctor: " + str(round(average, 1))

#NEW: summary statistics of patients, doctors and appointments.
def hospital_statistics_report():
    patients = load_data(PATIENT_FILE)
    doctors = load_data(DOCTOR_FILE)
    appointments = load_data(APPOINTMENT_FILE)

    status_count = {"booked": 0, "completed": 0, "cancelled": 0}
    level_count = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    department_count = {}

    doctor_department = {}               # doctor_id -> department, to find each appointment's department
    for doctor in doctors:
        doctor_department[doctor["doctor_id"]] = doctor["department"]

    for appointment in appointments:
        status = appointment["status"]
        if status in status_count:
            status_count[status] += 1
        if status != "cancelled":        # cancelled appointments are not counted as patient visits
            if appointment["priority_level"] in level_count:
                level_count[appointment["priority_level"]] += 1
            department = doctor_department.get(appointment["doctor_id"], "Unknown")
            department_count[department] = department_count.get(department, 0) + 1

    text = "HOSPITAL STATISTICS\n" + "=" * 40 + "\n"
    text += "Total patients: " + str(len(patients)) + "\n"
    text += "Total doctors: " + str(len(doctors)) + "\n"
    text += "Total appointments: " + str(len(appointments)) + "\n\n"
    text += "By status\n"
    for status in status_count:
        text += "   " + status.title() + ": " + str(status_count[status]) + "\n"
    text += "\nBy priority level (cancelled excluded)\n"
    for level in level_count:
        text += "   " + level + ": " + str(level_count[level]) + "\n"
    text += "\nEmergency (Critical) cases: " + str(level_count["Critical"]) + "\n"
    text += "\nDepartment-wise appointments (cancelled excluded)\n"
    if not department_count:
        text += "   No appointments yet\n"
    for department in sorted(department_count):
        text += "   " + department + ": " + str(department_count[department]) + "\n"
    return text

#Convert a typed charge to a number. Empty means 0; anything invalid gives None.
def _to_amount(text):
    text = text.strip()
    if text == "":
        return 0.0
    parts = text.split(".")          # "150.50" -> ["150", "50"]
    if len(parts) > 2:               # more than one dot, e.g. "1.2.3"
        return None
    for part in parts:
        if not part.isdigit():       # rejects letters, minus signs, empty parts like ".5"
            return None
    return float(text)

#Calculate the patient's bill. Returns (True, bill_text) or (False, error_message).
def calculate_bill(appointment_id, tests_text, medicines_text, other_text):
    appointment = find_appointment(appointment_id, load_data(APPOINTMENT_FILE))
    if appointment is None:
        return False, "Appointment not found."

    tests = _to_amount(tests_text)
    medicines = _to_amount(medicines_text)
    other = _to_amount(other_text)
    if tests is None or medicines is None or other is None:
        return False, "Charges must be positive numbers (leave a box empty for 0)."

    patient = get_patient(appointment["patient_id"])
    patient_name = "Unknown"
    age = 0
    if patient is not None:
        patient_name = patient["name"]
        age = int(patient["age"])

    department = "Unknown"
    doctor_name = "Unknown"
    for doctor in load_data(DOCTOR_FILE):
        if doctor["doctor_id"] == appointment["doctor_id"]:
            department = doctor["department"]
            doctor_name = doctor["doctor_name"]

    consultation = DEPARTMENT_FEES.get(department, DEFAULT_FEE)
    emergency = 0
    if appointment["priority_level"] == "Critical":
        emergency = EMERGENCY_CHARGE

    subtotal = consultation + tests + medicines + other + emergency
    discount = 0
    if age >= 60:
        discount = subtotal * SENIOR_DISCOUNT
    total = subtotal - discount

    bill = "PATIENT BILL\n" + "=" * 36 + "\n"
    bill += "Appointment: " + appointment_id + "\n"
    bill += "Patient: " + appointment["patient_id"] + " - " + patient_name + "\n"
    bill += "Doctor: " + doctor_name + " (" + department + ")\n"
    bill += "-" * 36 + "\n"
    bill += f"Consultation fee: Rs. {consultation:.2f}\n"      # :.2f shows two decimal places
    bill += f"Tests: Rs. {tests:.2f}\n"
    bill += f"Medicines: Rs. {medicines:.2f}\n"
    bill += f"Other charges: Rs. {other:.2f}\n"
    if emergency > 0:
        bill += f"Emergency charge: Rs. {emergency:.2f}\n"
    if discount > 0:
        bill += f"Senior citizen discount (10%): - Rs. {discount:.2f}\n"
    bill += "-" * 36 + "\n"
    bill += f"TOTAL: Rs. {total:.2f}"
    return True, bill


# -------------------- Small GUI helper functions --------------------
#Remove everything inside main_frame before a new page is drawn.
def clear_page():
    for widget in main_frame.winfo_children():
        widget.destroy()

#Show text in a read-only result box.
def show_result(box, text):
    box.configure(state="normal")
    box.delete("0.0", "end")
    box.insert("0.0", text)
    box.configure(state="disabled")

#Rounded button.
def styled_button(parent, text, color, hover, command, width=200):
    return ctk.CTkButton(parent, text=text, width=width, height=50, corner_radius=25,
                         font=("Arial", 16, "bold"), fg_color=color, hover_color=hover,
                         command=command)


def field_label(parent, text):
    label = ctk.CTkLabel(parent, text=text, font=("Arial", 16))
    label.pack(pady=(10, 4))

#Create a pop-up window with a heading.
def make_window(title, size, heading, heading_color):
    window = ctk.CTkToplevel()
    window.title(title)
    window.geometry(size)
    heading_lb = ctk.CTkLabel(window, text=heading, font=('Comic Sans MS', 25, 'bold'),
                              fg_color='transparent', text_color=heading_color)
    heading_lb.pack(pady=(10, 15))
    window.lift()          # bring the new window in front of the main window
    return window

#Pop-up window with read-only text (tables and reports).
def show_text_window(title, text, size="1000x500"):
    window = ctk.CTkToplevel()
    window.title(title)
    window.geometry(size)
    textbox = ctk.CTkTextbox(window, font=("Courier New", 12), wrap="none")
    textbox.pack(fill="both", expand=True, padx=10, pady=20)
    textbox.insert("0.0", text)
    textbox.configure(state="disabled")
    window.lift()

#The next few dates (starting today) in DD-MM-YYYY form for the date drop-downs.
def upcoming_dates(days=14):
    dates = []
    for i in range(days):
        dates.append((date.today() + timedelta(days=i)).strftime("%d-%m-%Y"))
    return dates

# Drop-down entries look like "P0001 - Name"; get_choice_id() cuts the ID back out of the text
def get_choice_id(choice):
    return choice.split(" - ")[0].strip()

def patient_choices():
    choices = []
    for patient in load_data(PATIENT_FILE):
        choices.append(patient["patient_id"] + " - " + patient["name"])
    return choices

def doctor_choices(department=None):
    if department is None:
        doctors = load_data(DOCTOR_FILE)
    else:
        doctors = get_doctors_by_department(department)
    choices = []
    for doctor in doctors:
        choices.append(doctor["doctor_id"] + " - " + doctor["doctor_name"] + " (" + doctor["department"] + ")")
    return choices

#Drop-down entries for appointments whose status is in the given list.
def appointment_choices(statuses):
    choices = []
    for appointment in load_data(APPOINTMENT_FILE):
        if appointment["status"] in statuses:
            choices.append(appointment["appointment_id"] + " - " + appointment["patient_id"]
                           + " - " + appointment["doctor_id"] + " - " + appointment["date"] + " " + appointment["slot"])
    return choices


# -------------------- Book Appointment (flowchart) --------------------
#Flowchart: Read doctor, date, slot -> Input valid? -> Slot free? -> Save -> Confirmation.
def slot_window(patient_id, department, score, level, summary, result_box):
    slot_win = make_window("Choose Doctor, Date and Slot", "450x520", "SELECT SLOT", "#126180")

    def confirm():
        if doctor_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select a doctor.")
            return

        doctor_id = get_choice_id(doctor_dropdown.get())
        doctor, appointment_date, slot = read_appointment_details(doctor_id, date_dropdown.get(), slot_dropdown.get())

        valid, reason = validate_input(doctor, appointment_date, slot)
        if not valid:
            show_error(reason)        # flowchart: Show error -> read again (this window stays open)
            return

        if show_booking(patient_id, doctor, appointment_date, slot, score, level, result_box, summary):
            slot_win.destroy()

    priority_lb = ctk.CTkLabel(slot_win, text="Priority: " + level + " (score " + str(score) + ")",
                               font=("Arial", 18, "bold"), text_color="#E49B0F")
    priority_lb.pack(pady=(0, 10))

    field_label(slot_win, "Doctor (" + department + "):")
    doctor_dropdown = ctk.CTkComboBox(slot_win, values=doctor_choices(department), width=280)
    doctor_dropdown.set("")
    doctor_dropdown.pack()

    field_label(slot_win, "Date (DD-MM-YYYY):")
    date_dropdown = ctk.CTkComboBox(slot_win, values=upcoming_dates())
    date_dropdown.set("")
    date_dropdown.pack()

    field_label(slot_win, "Time Slot:")
    slot_dropdown = ctk.CTkComboBox(slot_win, values=ALLOWED_SLOTS)
    slot_dropdown.set("")
    slot_dropdown.pack()

    styled_button(slot_win, "Confirm Booking", "green", "#1bb21b", confirm).pack(pady=40)

#Book the appointment and show the confirmation (below the heading text) in the result box.Returns True on success.
def show_booking(patient_id, doctor_id, appointment_date, slot, score, level, result_box, heading=""):
    appointment_id, note = book_appointment(patient_id, doctor_id, appointment_date, slot, score, level)
    if appointment_id is None:
        show_error(note)
        return False

    text = heading + display_confirmation(appointment_id, load_data(APPOINTMENT_FILE),
                                          load_data(PATIENT_FILE), load_data(DOCTOR_FILE))
    if note != "":
        text += "\n\n" + note
    show_result(result_box, text)
    messagebox.showinfo("Booked", "Appointment " + appointment_id + " booked successfully.")
    return True

def book_page():
    clear_page()

    def start_booking():
        patient_id = read_patient_id(patient_entry.get())
        if patient_id == "":
            messagebox.showwarning("Input Missing", "Please enter a Patient ID.")
            return

        # Flowchart: Patient record exists? -> No -> Add patient
        if not patient_exists(patient_id):
            if messagebox.askyesno("Patient Not Found","No record found for " + patient_id + ".\nAdd a new patient now?"):
                add_patient_window(patient_entry)
            return

        # Flowchart: Read department, symptoms, severity, condition
        details, error = read_medical_details(dept_dropdown.get(), symptoms_entry.get(),
                                              severity_dropdown.get(), condition_dropdown.get())
        if details is None:
            show_error(error)
            return

        # Flowchart: Calculate_priority() -> score + level
        patient = get_patient(patient_id)
        score, level = calculate_priority(details["symptoms"], details["severity"],details["condition"], int(patient["age"]))
        summary = ("Priority Score: " + str(score) + "   |   Priority Level: " + level + "\n"
                   + "(Severity " + str(get_severity_score(details["severity"]))
                   + " + Symptoms " + str(get_symptom_score(details["symptoms"]))
                   + " + Condition/Age "
                   + str(get_condition_score(details["condition"], int(patient["age"]))) + ")\n\n")

        # Flowchart: Level = Critical? -> Yes -> Emergency allocation
        if level == "Critical":
            doctors = load_data(DOCTOR_FILE)
            appointments = load_data(APPOINTMENT_FILE)
            doctor_id, appointment_date, slot = emergency_allocation(details["department"], doctors, appointments, patient_id)
            if doctor_id is None:
                show_error("No free emergency slot was found in the next 30 days.")
                return
            show_booking(patient_id, doctor_id, appointment_date, slot, score, level,result_box, summary + "EMERGENCY ALLOCATION\n\n")
        else:
            # Flowchart: No -> Read doctor, date, slot (second window)
            show_result(result_box, summary + "Select the doctor, date and slot in the new window.")
            slot_window(patient_id, details["department"], score, level, summary, result_box)

    # Book appointment page appearance
    book_frame = ctk.CTkFrame(main_frame, fg_color="#2e2e2e")
    book_frame.pack(pady=20)
    book_lb = ctk.CTkLabel(book_frame, text="📅  BOOK APPOINTMENT",
                           font=("Century Gothic", 35, "bold"),
                           fg_color="transparent", text_color="#80d8ff")
    book_lb.pack(pady=(10, 15))

    form = ctk.CTkFrame(book_frame, fg_color="#2e2e2e")      # the labels and boxes sit in a grid
    form.pack()

    ctk.CTkLabel(form, text="Patient ID:", font=("Arial", 16)).grid(row=0, column=0, padx=15, pady=7, sticky="e")
    patient_entry = ctk.CTkEntry(form, width=250, placeholder_text="e.g. P0001")
    patient_entry.grid(row=0, column=1, padx=15, pady=7)

    ctk.CTkLabel(form, text="Department:", font=("Arial", 16)).grid(row=1, column=0, padx=15, pady=7, sticky="e")
    dept_dropdown = ctk.CTkComboBox(form, values=_get_departments(), width=250)
    dept_dropdown.set("")
    dept_dropdown.grid(row=1, column=1, padx=15, pady=7)

    ctk.CTkLabel(form, text="Symptoms:", font=("Arial", 16)).grid(row=2, column=0, padx=15, pady=7, sticky="e")
    symptoms_entry = ctk.CTkEntry(form, width=250, placeholder_text="e.g. chest pain, bleeding")
    symptoms_entry.grid(row=2, column=1, padx=15, pady=7)

    ctk.CTkLabel(form, text="Severity:", font=("Arial", 16)).grid(row=3, column=0, padx=15, pady=7, sticky="e")
    severity_dropdown = ctk.CTkComboBox(form, values=["Mild", "Moderate", "Severe", "Critical"], width=250)
    severity_dropdown.set("")
    severity_dropdown.grid(row=3, column=1, padx=15, pady=7)

    ctk.CTkLabel(form, text="Condition:", font=("Arial", 16)).grid(row=4, column=0, padx=15, pady=7, sticky="e")
    condition_dropdown = ctk.CTkComboBox(form, values=["None", "Diabetes", "Heart disease", "Pregnancy"], width=250)
    condition_dropdown.set("")
    condition_dropdown.grid(row=4, column=1, padx=15, pady=7)

    styled_button(book_frame, "🩺 Calculate Priority & Book", "#126180", "#0093af",
                  start_booking, width=280).pack(pady=(15, 10))

    result_box = ctk.CTkTextbox(book_frame, width=560, height=210, fg_color="#D3D3D3", border_width=2,
                                border_color="black", font=("Comic Sans MS", 13, "bold"), text_color="black")
    result_box.pack(pady=(10, 10))
    result_box.insert("0.0", "Booking details will appear here...")
    result_box.configure(state="disabled")


# -------------------- Manage Appointments --------------------

def show_all_appointments():
    show_text_window("All Appointments", view_all_appointments(load_data(APPOINTMENT_FILE)), "900x450")

def show_priority_queue():
    show_text_window("Priority Queue", view_priority_queue(load_data(APPOINTMENT_FILE)), "900x450")

def patient_appointments_window():
    win = make_window("Patient Appointments", "420x300", "PATIENT HISTORY", "green")

    def show():
        if patient_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select a patient.")
            return
        patient_id = get_choice_id(patient_dropdown.get())
        show_text_window("Appointments of " + patient_id,
                         view_patient_appointments(patient_id, load_data(APPOINTMENT_FILE)), "900x400")

    field_label(win, "Select Patient:")
    patient_dropdown = ctk.CTkComboBox(win, values=patient_choices(), width=260)
    patient_dropdown.set("")
    patient_dropdown.pack()
    styled_button(win, "View", "green", "#1bb21b", show).pack(pady=40)

def cancel_window():
    win = make_window("Cancel Appointment", "480x300", "CANCEL APPOINTMENT", "#CC0000")

    def cancel():
        if appointment_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select an appointment.")
            return
        appointment_id = get_choice_id(appointment_dropdown.get())
        if not messagebox.askyesno("Confirm", "Cancel appointment " + appointment_id + "?"):
            return
        done, message = cancel_appointment(appointment_id, load_data(APPOINTMENT_FILE))
        if done:
            messagebox.showinfo("Success", message)
            win.destroy()
        else:
            messagebox.showwarning("Not Cancelled", message)

    field_label(win, "Select Booked Appointment:")
    appointment_dropdown = ctk.CTkComboBox(win, values=appointment_choices(["booked"]), width=380)
    appointment_dropdown.set("")
    appointment_dropdown.pack()
    styled_button(win, "Cancel Appointment", "#CC0000", "#FF3333", cancel).pack(pady=40)

def reschedule_window():
    win = make_window("Reschedule Appointment", "480x450", "RESCHEDULE", "#126180")

    def reschedule():
        if appointment_dropdown.get() == "" or date_dropdown.get() == "" or slot_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please fill all fields.")
            return
        appointment_id = get_choice_id(appointment_dropdown.get())
        appointments = load_data(APPOINTMENT_FILE)
        appointment = find_appointment(appointment_id, appointments)

        new_date = date_dropdown.get().strip()
        new_slot = slot_dropdown.get().strip()
        valid, reason = validate_input(appointment["doctor_id"], new_date, new_slot)
        if not valid:
            show_error(reason)
            return

        done, message = reschedule_appointment(appointment_id, new_date, new_slot, appointments)
        if done:
            messagebox.showinfo("Success", message)
            win.destroy()
        else:
            messagebox.showwarning("Not Rescheduled", message)

    field_label(win, "Select Booked Appointment:")
    appointment_dropdown = ctk.CTkComboBox(win, values=appointment_choices(["booked"]), width=380)
    appointment_dropdown.set("")
    appointment_dropdown.pack()

    field_label(win, "New Date (DD-MM-YYYY):")
    date_dropdown = ctk.CTkComboBox(win, values=upcoming_dates())
    date_dropdown.set("")
    date_dropdown.pack()

    field_label(win, "New Time Slot:")
    slot_dropdown = ctk.CTkComboBox(win, values=ALLOWED_SLOTS)
    slot_dropdown.set("")
    slot_dropdown.pack()

    styled_button(win, "Reschedule", "#126180", "#0093af", reschedule).pack(pady=30)

def status_window():
    win = make_window("Update Status", "480x350", "UPDATE STATUS", "#E49B0F")

    def update():
        if appointment_dropdown.get() == "" or status_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please fill all fields.")
            return
        appointment_id = get_choice_id(appointment_dropdown.get())
        done, message = update_appointment_status(appointment_id, status_dropdown.get(),
                                                  load_data(APPOINTMENT_FILE))
        if done:
            messagebox.showinfo("Success", message)
            win.destroy()
        else:
            messagebox.showwarning("Not Updated", message)

    field_label(win, "Select Booked Appointment:")
    appointment_dropdown = ctk.CTkComboBox(win, values=appointment_choices(["booked"]), width=380)
    appointment_dropdown.set("")
    appointment_dropdown.pack()

    field_label(win, "New Status:")
    status_dropdown = ctk.CTkComboBox(win, values=["completed", "cancelled"])
    status_dropdown.set("")
    status_dropdown.pack()

    styled_button(win, "Update", "#E49B0F", "#FFBF00", update).pack(pady=30)


# -------------------- Patient Records --------------------
def show_all_patients():
    show_text_window("All Patients", view_all_patients(), "1000x450")

def search_window():
    win = make_window("Search Patient", "600x450", "SEARCH PATIENT", "#940094")

    def search():
        keyword = keyword_entry.get()
        if keyword.strip() == "":
            messagebox.showwarning("Input Missing", "Please enter a name or phone number.")
            return
        results = search_patient(keyword)
        if not results:
            show_result(result_box, "No matching patient found.")
        else:
            show_result(result_box, patients_table(results))

    field_label(win, "Enter name or phone number:")
    keyword_entry = ctk.CTkEntry(win, width=250)
    keyword_entry.pack()
    styled_button(win, "Search", "#940094", "#ce00ce", search).pack(pady=20)

    result_box = ctk.CTkTextbox(win, width=560, height=200, font=("Courier New", 12), wrap="none")
    result_box.pack(pady=10)
    result_box.insert("0.0", "Results will appear here...")
    result_box.configure(state="disabled")

#Register a new patient. If patient_entry is given (from the booking page), the new ID is typed into it.
def add_patient_window(patient_entry=None):
    win = make_window("Add Patient", "420x620", "NEW PATIENT", "#E49B0F")

    def register():
        done, result = add_patient(name_entry.get(), age_entry.get(), gender_dropdown.get(),
                                   phone_entry.get(), address_entry.get())
        if not done:
            show_error(result)             # result holds the error message here
            return
        messagebox.showinfo("Success", "Patient registered successfully.\nPatient ID: " + result)
        if patient_entry is not None:
            patient_entry.delete(0, "end")
            patient_entry.insert(0, result)    # result holds the new patient ID here
        win.destroy()

    field_label(win, "Name:")
    name_entry = ctk.CTkEntry(win, width=250)
    name_entry.pack()
    field_label(win, "Age (0-120):")
    age_entry = ctk.CTkEntry(win, width=250)
    age_entry.pack()
    field_label(win, "Gender:")
    gender_dropdown = ctk.CTkComboBox(win, values=["Male", "Female", "Other"], width=250)
    gender_dropdown.set("")
    gender_dropdown.pack()
    field_label(win, "Phone (10 digits):")
    phone_entry = ctk.CTkEntry(win, width=250)
    phone_entry.pack()
    field_label(win, "Address:")
    address_entry = ctk.CTkEntry(win, width=250)
    address_entry.pack()
    styled_button(win, "Register", "#E49B0F", "#FFBF00", register).pack(pady=30)

def update_patient_window():
    win = make_window("Update Patient", "420x470", "UPDATE PATIENT", "#126180")

    def update():
        if patient_dropdown.get() == "" or field_dropdown.get() == "" or value_entry.get().strip() == "":
            messagebox.showwarning("Incomplete Details", "Please fill all fields.")
            return
        done, message = update_patient(get_choice_id(patient_dropdown.get()),
                                       field_dropdown.get(), value_entry.get())
        if done:
            messagebox.showinfo("Success", message)
            win.destroy()
        else:
            show_error(message)

    field_label(win, "Select Patient:")
    patient_dropdown = ctk.CTkComboBox(win, values=patient_choices(), width=260)
    patient_dropdown.set("")
    patient_dropdown.pack()
    field_label(win, "Select Detail:")
    field_dropdown = ctk.CTkComboBox(win, values=["Name", "Age", "Gender", "Phone", "Address"])
    field_dropdown.set("")
    field_dropdown.pack()
    field_label(win, "New Value:")
    value_entry = ctk.CTkEntry(win, width=250)
    value_entry.pack()
    styled_button(win, "Update", "#126180", "#0093af", update).pack(pady=30)


def delete_patient_window():
    win = make_window("Delete Patient", "420x300", "DELETE PATIENT", "#CC0000")

    def delete():
        if patient_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select a patient.")
            return
        patient_id = get_choice_id(patient_dropdown.get())
        if not messagebox.askyesno("Confirm", "Delete patient " + patient_id + " permanently?"):
            return
        done, message = delete_patient(patient_id)
        if done:
            messagebox.showinfo("Success", message)
            win.destroy()
        else:
            messagebox.showwarning("Not Deleted", message)

    field_label(win, "Select Patient:")
    patient_dropdown = ctk.CTkComboBox(win, values=patient_choices(), width=260)
    patient_dropdown.set("")
    patient_dropdown.pack()
    styled_button(win, "Delete Patient", "#CC0000", "#FF3333", delete).pack(pady=40)


# -------------------- Doctor Records --------------------

def show_all_doctors():
    show_text_window("All Doctors", view_all_doctors(), "900x350")

def add_doctor_window():
    win = make_window("Add Doctor", "420x600", "NEW DOCTOR", "#E49B0F")

    def add():
        doctor_id = generate_id("D", DOCTOR_FILE, "doctor_id")
        done, message = add_doctor(doctor_id, name_entry.get(), dept_dropdown.get(),
                                   special_entry.get(), hours_entry.get())
        if done:
            messagebox.showinfo("Success", message + "\nDoctor ID: " + doctor_id)
            win.destroy()
        else:
            show_error(message)

    field_label(win, "Doctor Name:")
    name_entry = ctk.CTkEntry(win, width=250, placeholder_text="e.g. Dr. Neha Rao")
    name_entry.pack()
    field_label(win, "Department (select or type a new one):")
    dept_dropdown = ctk.CTkComboBox(win, values=_get_departments(), width=250)
    dept_dropdown.set("")
    dept_dropdown.pack()
    field_label(win, "Specialization:")
    special_entry = ctk.CTkEntry(win, width=250)
    special_entry.pack()
    field_label(win, "Working Hours:")
    hours_entry = ctk.CTkEntry(win, width=250, placeholder_text="e.g. 09:00-17:00")
    hours_entry.pack()
    styled_button(win, "Add Doctor", "#E49B0F", "#FFBF00", add).pack(pady=30)

#Doctor schedule: booked appointments and free slots of one doctor on one day.
def schedule_window():
    win = make_window("Doctor Schedule", "620x620", "DOCTOR SCHEDULE", "#940094")

    def show():
        if doctor_dropdown.get() == "" or date_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select a doctor and a date.")
            return
        doctor_id = get_choice_id(doctor_dropdown.get())
        schedule_date = date_dropdown.get().strip()
        if not validate_date(schedule_date):
            show_error("Date is invalid, not DD-MM-YYYY, or is in the past.")
            return

        appointments = load_data(APPOINTMENT_FILE)
        free_slots = get_available_slots(doctor_id, schedule_date, appointments)
        text = "Booked appointments on " + schedule_date + ":\n"
        text += view_doctor_appointments(doctor_id, schedule_date, appointments)
        text += "\n\nFree slots: "
        if free_slots:
            text += ", ".join(free_slots)       # join() attaches the list items together with ", "
        else:
            text += "None (fully booked)"
        show_result(result_box, text)

    field_label(win, "Select Doctor:")
    doctor_dropdown = ctk.CTkComboBox(win, values=doctor_choices(), width=300)
    doctor_dropdown.set("")
    doctor_dropdown.pack()
    field_label(win, "Select Date:")
    date_dropdown = ctk.CTkComboBox(win, values=upcoming_dates())
    date_dropdown.set("")
    date_dropdown.pack()
    styled_button(win, "Show Schedule", "#940094", "#ce00ce", show).pack(pady=20)

    result_box = ctk.CTkTextbox(win, width=580, height=280, font=("Courier New", 12), wrap="none")
    result_box.pack(pady=10)
    result_box.insert("0.0", "Schedule will appear here...")
    result_box.configure(state="disabled")

def delete_doctor_window():
    win = make_window("Delete Doctor", "420x300", "DELETE DOCTOR", "#CC0000")

    def delete():
        if doctor_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select a doctor.")
            return
        doctor_id = get_choice_id(doctor_dropdown.get())
        if not messagebox.askyesno("Confirm", "Delete doctor " + doctor_id + " permanently?"):
            return
        done, message = delete_doctor(doctor_id)
        if done:
            messagebox.showinfo("Success", message)
            win.destroy()
        else:
            messagebox.showwarning("Not Deleted", message)

    field_label(win, "Select Doctor:")
    doctor_dropdown = ctk.CTkComboBox(win, values=doctor_choices(), width=300)
    doctor_dropdown.set("")
    doctor_dropdown.pack()
    styled_button(win, "Delete Doctor", "#CC0000", "#FF3333", delete).pack(pady=40)

# -------------------- Reports --------------------

def show_workload():
    show_text_window("Doctor Workload", doctor_workload_report(), "850x350")

def show_statistics():
    show_text_window("Hospital Statistics", hospital_statistics_report(), "500x600")

def bill_window():
    win = make_window("Patient Bill", "480x720", "PATIENT BILL", "#E49B0F")

    def generate():
        if appointment_dropdown.get() == "":
            messagebox.showwarning("Input Missing", "Please select an appointment.")
            return
        done, result = calculate_bill(get_choice_id(appointment_dropdown.get()),
                                      tests_entry.get(), medicines_entry.get(), other_entry.get())
        if done:
            show_result(result_box, result)
        else:
            show_error(result)

    field_label(win, "Select Appointment:")
    appointment_dropdown = ctk.CTkComboBox(win, values=appointment_choices(["booked", "completed"]), width=380)
    appointment_dropdown.set("")
    appointment_dropdown.pack()
    field_label(win, "Test Charges (Rs.):")
    tests_entry = ctk.CTkEntry(win, width=200)
    tests_entry.pack()
    field_label(win, "Medicine Charges (Rs.):")
    medicines_entry = ctk.CTkEntry(win, width=200)
    medicines_entry.pack()
    field_label(win, "Other Charges (Rs.):")
    other_entry = ctk.CTkEntry(win, width=200)
    other_entry.pack()
    styled_button(win, "Generate Bill", "#E49B0F", "#FFBF00", generate).pack(pady=20)

    result_box = ctk.CTkTextbox(win, width=400, height=240, fg_color="#D3D3D3", border_width=2,
                                border_color="black", font=("Comic Sans MS", 13, "bold"), text_color="black")
    result_box.pack(pady=10)
    result_box.insert("0.0", "Bill will appear here...")
    result_box.configure(state="disabled")

# -------------------- Menu pages--------------------
def menu_page(title, buttons):
    clear_page()
    menu_frame = ctk.CTkFrame(main_frame, fg_color="#2e2e2e")
    menu_frame.pack(pady=20)
    menu_lb = ctk.CTkLabel(menu_frame, text=title, font=("Century Gothic", 35, "bold"),
                           fg_color="transparent", text_color="#80d8ff")
    menu_lb.pack(pady=(10, 40))
    for text, color, hover, command in buttons:
        styled_button(menu_frame, text, color, hover, command).pack(pady=12)

def appointments_page():
    menu_page("📋  APPOINTMENTS", [
        ("View All", "green", "#1bb21b", show_all_appointments),
        ("Priority Queue", "#940094", "#ce00ce", show_priority_queue),
        ("Patient History", "#126180", "#0093af", patient_appointments_window),
        ("Reschedule", "#E49B0F", "#FFBF00", reschedule_window),
        ("Update Status", "#126180", "#0093af", status_window),
        ("Cancel", "#CC0000", "#FF3333", cancel_window)])

def patients_page():
    menu_page("👤  PATIENT RECORDS", [
        ("View All", "green", "#1bb21b", show_all_patients),
        ("Search", "#940094", "#ce00ce", search_window),
        ("Add", "#E49B0F", "#FFBF00", add_patient_window),
        ("Update", "#126180", "#0093af", update_patient_window),
        ("Delete", "#CC0000", "#FF3333", delete_patient_window)])

def doctors_page():
    menu_page("🩺  DOCTOR RECORDS", [
        ("View All", "green", "#1bb21b", show_all_doctors),
        ("Schedule", "#940094", "#ce00ce", schedule_window),
        ("Add", "#E49B0F", "#FFBF00", add_doctor_window),
        ("Delete", "#CC0000", "#FF3333", delete_doctor_window)])

def reports_page():
    menu_page("📊  REPORTS", [
        ("Doctor Workload", "green", "#1bb21b", show_workload),
        ("Hospital Statistics", "#126180", "#0093af", show_statistics),
        ("Patient Bill", "#E49B0F", "#FFBF00", bill_window)])

# -------------------- App setup and appearance --------------------

initialize_files()      # create the CSV files if they do not exist yet

root = ctk.CTk()
root.title("Hospital Appointment and Triage Management System")
root.geometry("900x700")
root.resizable(False, False)     # user will be able to change neither width nor height of app
ctk.set_default_color_theme("dark-blue")
ctk.set_appearance_mode("dark")

# Function to highlight the currently selected button and ensure only one page is active at a time.
selected_btn = None
def btn_select(bt, page):
    global selected_btn
    if selected_btn is not None:
        selected_btn.configure(fg_color='#c3c3c3')      # Reset the previous button
    bt.configure(fg_color='white')                      # Highlight the clicked button
    page()                                              # Calls the page fn for each button
    selected_btn = bt                                   # Update the reference

# Frame that holds the main options for the user to choose from
opt_frame = ctk.CTkFrame(root, fg_color='#c3c3c3', width=130, height=700)
opt_frame.pack(side=ctk.LEFT)
opt_frame.pack_propagate(False)

# Frame that holds all the working
main_frame = ctk.CTkFrame(root, height=700, width=790, fg_color='#2e2e2e', border_width=3, border_color='grey')
main_frame.pack(side=ctk.LEFT)
main_frame.pack_propagate(False)

# Home screen
emojis = ctk.CTkLabel(main_frame, text='🏥🩺💊🚑', font=('Century Gothic', 25, 'bold'), fg_color="transparent")
emojis.pack(pady=(30, 0))
hospital_lb = ctk.CTkLabel(main_frame, text=' HOSPITAL APPOINTMENT', font=('Century Gothic', 50, 'bold'),
                           fg_color="transparent", text_color="white")
hospital_lb.pack(pady=(100, 0))
triage_lb = ctk.CTkLabel(main_frame, text='& TRIAGE MANAGEMENT', font=('Century Gothic', 50, 'bold'),
                       fg_color="transparent", text_color="white")
triage_lb.pack(pady=(30, 0))
system_lb = ctk.CTkLabel(main_frame, text='SYSTEM', font=('Century Gothic', 50, 'bold'),
                         fg_color="transparent", text_color="white")
system_lb.pack(pady=(30, 0))
emojis = ctk.CTkLabel(main_frame, text='🏥🩺💊🚑', font=('Century Gothic', 25, 'bold'), fg_color="transparent")
emojis.pack(pady=(100, 10))

# Sidebar buttons (lambda delays the call until the button is actually clicked)
book_btn = ctk.CTkButton(opt_frame, text='Book\nAppointment',
                         font=("Segoe UI", 15, "bold"), text_color='black', width=120, height=70,
                         border_width=0, fg_color='#c3c3c3', hover_color='white',
                         command=lambda: btn_select(book_btn, book_page))
book_btn.place(x=5, y=50)

appts_btn = ctk.CTkButton(opt_frame, text='Manage\nAppointments',
                          font=("Segoe UI", 15, "bold"), text_color='black', width=120, height=70,
                          border_width=0, fg_color='#c3c3c3', hover_color='white',
                          command=lambda: btn_select(appts_btn, appointments_page))
appts_btn.place(x=5, y=185)

patients_btn = ctk.CTkButton(opt_frame, text='Patient\nRecords',
                             font=("Segoe UI", 15, "bold"), text_color='black', width=120, height=70,
                             border_width=0, fg_color='#c3c3c3', hover_color='white',
                             command=lambda: btn_select(patients_btn, patients_page))
patients_btn.place(x=5, y=320)

doctors_btn = ctk.CTkButton(opt_frame, text='Doctor\nRecords',
                            font=("Segoe UI", 15, "bold"), text_color='black', width=120, height=70,
                            border_width=0, fg_color='#c3c3c3', hover_color='white',
                            command=lambda: btn_select(doctors_btn, doctors_page))
doctors_btn.place(x=5, y=455)

reports_btn = ctk.CTkButton(opt_frame, text='Reports',
                            font=("Segoe UI", 15, "bold"), text_color='black', width=120, height=70,
                            border_width=0, fg_color='#c3c3c3', hover_color='white',
                            command=lambda: btn_select(reports_btn, reports_page))
reports_btn.place(x=5, y=590)

root.mainloop()   # Keeps the window open and waits for clicks, key presses etc.
