import frappe
import json
import base64
from datetime import datetime
import io
from PIL import Image

@frappe.whitelist()
def start_session(exam, system_info=None):
    """Start a new proctoring session"""
    user = frappe.session.user
    
    # Check if exam exists and is active
    exam_doc = frappe.get_doc("Proctored Exam", exam)
    if exam_doc.status != "Active":
        frappe.throw("Exam is not currently active")
    
    # Check if student already has an active session
    existing = frappe.db.exists("Proctoring Session", {
        "exam": exam,
        "student": user,
        "status": "Active"
    })
    
    if existing:
        return {"session": existing}
    
    # Create new session
    session = frappe.get_doc({
        "doctype": "Proctoring Session",
        "exam": exam,
        "student": user,
        "start_time": datetime.now(),
        "status": "Active",
        "system_info": system_info or {}
    })
    session.insert(ignore_permissions=True)
    
    return {"session": session.name, "settings": get_exam_settings(exam)}

@frappe.whitelist()
def get_exam_settings(exam):
    """Get proctoring settings for an exam"""
    exam_doc = frappe.get_doc("Proctored Exam", exam)
    return {
        "enable_camera": exam_doc.enable_camera,
        "enable_screen_recording": exam_doc.enable_screen_recording,
        "face_detection": exam_doc.face_detection,
        "multiple_face_detection": exam_doc.multiple_face_detection,
        "tab_switch_detection": exam_doc.tab_switch_detection,
        "max_violations": exam_doc.max_violations,
        "auto_submit_on_violation": exam_doc.auto_submit_on_violation
    }

@frappe.whitelist()
def capture_frame(session, image_data, metadata=None):
    """Capture and process a webcam frame"""
    try:
        # Decode base64 image
        image_bytes = base64.b64decode(image_data.split(',')[1])
        image = Image.open(io.BytesIO(image_bytes))
        
        # Save image
        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": f"snapshot_{session}_{datetime.now().timestamp()}.jpg",
            "content": image_bytes,
            "is_private": 1,
            "folder": "Home/Proctoring"
        })
        file_doc.insert(ignore_permissions=True)
        
        # Update session
        session_doc = frappe.get_doc("Proctoring Session", session)
        session_doc.snapshots_captured += 1
        session_doc.last_snapshot_time = datetime.now()
        session_doc.save(ignore_permissions=True)
        
        return {
            "success": True,
            "snapshot": file_doc.file_url
        }
    except Exception as e:
        frappe.log_error(f"Frame capture error: {str(e)}")
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def log_violation(session, violation_type, description=None, snapshot=None, metadata=None):
    """Log a proctoring violation"""
    violation = frappe.get_doc({
        "doctype": "Proctoring Violation",
        "session": session,
        "violation_type": violation_type,
        "description": description,
        "timestamp": datetime.now(),
        "snapshot": snapshot,
        "metadata": metadata or {}
    })
    violation.insert(ignore_permissions=True)
    
    # Get updated violation count
    session_doc = frappe.get_doc("Proctoring Session", session)
    
    return {
        "success": True,
        "total_violations": session_doc.total_violations,
        "violation_id": violation.name
    }

@frappe.whitelist()
def end_session(session):
    """End a proctoring session"""
    session_doc = frappe.get_doc("Proctoring Session", session)
    session_doc.status = "Completed"
    session_doc.end_time = datetime.now()
    session_doc.save(ignore_permissions=True)
    
    return {"success": True}

@frappe.whitelist()
def get_session_status(session):
    """Get current session status"""
    session_doc = frappe.get_doc("Proctoring Session", session)
    return {
        "status": session_doc.status,
        "total_violations": session_doc.total_violations,
        "max_violations": frappe.db.get_value("Proctored Exam", session_doc.exam, "max_violations")
    }

def cleanup_old_sessions():
    """Scheduled task to cleanup old sessions"""
    from frappe.utils import add_days, now_datetime
    
    old_date = add_days(now_datetime(), -30)
    sessions = frappe.get_all("Proctoring Session",
        filters={
            "creation": ["<", old_date],
            "status": "Completed"
        }
    )
    
    for session in sessions:
        frappe.delete_doc("Proctoring Session", session.name)

def process_pending_violations():
    """Process violations that need review"""
    violations = frappe.get_all("Proctoring Violation",
        filters={"reviewed": 0},
        limit=100
    )
    
    # Add your violation processing logic here
    pass

def finalize_proctoring_session(doc, method):
    """Called when quiz is submitted"""
    session = frappe.db.get_value("Proctoring Session", {
        "student": frappe.session.user,
        "exam": doc.name,
        "status": "Active"
    })
    
    if session:
        end_session(session)
