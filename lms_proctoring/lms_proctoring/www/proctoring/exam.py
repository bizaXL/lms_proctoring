import frappe
from frappe import _

def get_context(context):
    exam_id = frappe.form_dict.get('exam')
    
    if not exam_id:
        frappe.throw(_("Exam ID is required"))
    
    # Verify user has access
    user = frappe.session.user
    exam = frappe.get_doc("Proctored Exam", exam_id)
    
    # Check if exam is active
    if exam.status != "Active":
        frappe.throw(_("This exam is not currently active"))
    
    # Start or get existing session
    session = frappe.call(
        'lms_proctoring.lms_proctoring.api.proctoring.start_session',
        exam=exam_id,
        system_info={
            'user_agent': frappe.request.headers.get('User-Agent'),
            'ip_address': frappe.local.request_ip
        }
    )
    
    context.exam = exam
    context.session_id = session.get('session')
    context.exam_id = exam_id
    context.settings = session.get('settings')
    
    return context
