import sys
import os
import datetime
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from mcp_server import server

def check_availability(doctor_id):
    """
    Simulates checking a doctor's calendar using the MCP server.
    Returns (hospital, available_slots, appointment_date, appointment_time, booking_status)
    """
    info = server.get_hospital_info(doctor_id)
    hospital = info['hospital'] if info else "Unknown Hospital"
    available_slots = info['availability'] if info else "Unknown"
    
    # Generate mock dates
    appointment_date = (datetime.date.today() + datetime.timedelta(days=1)).strftime('%Y-%m-%d')
    appointment_time = "10:30 AM"
    booking_status = "Scheduled"
    
    return hospital, available_slots, appointment_date, appointment_time, booking_status

def book(patient_name, doctor_id, date, time):
    """
    Books the appointment using the MCP server.
    """
    return server.book_appointment(patient_name, doctor_id, date, time)

def get_my_appointments(patient_name):
    """
    Fetches the patient's upcoming appointments.
    """
    return server.get_appointments(patient_name)
