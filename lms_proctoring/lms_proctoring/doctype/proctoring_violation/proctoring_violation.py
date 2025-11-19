import frappe
from frappe.model.document import Document

class ProctoringViolation(Document):
    def after_insert(self):
        # Update session violation count
        session = frappe.get_doc("Proctoring Session", self.session)
        session.total_violations += 1
        
        if self.violation_type == "No Face Detected":
            session.face_not_detected += 1
        elif self.violation_type == "Multiple Faces":
            session.multiple_faces += 1
        elif self.violation_type == "Tab Switch":
            session.tab_switches += 1
        
        session.save()
        
        # Check if max violations exceeded
        exam = frappe.get_doc("Proctored Exam", session.exam)
        if session.total_violations >= exam.max_violations and exam.auto_submit_on_violation:
            self.terminate_session(session)
    
    def terminate_session(self, session):
        session.status = "Terminated"
        session.end_time = frappe.utils.now()
        session.save()
        
        # Send notification to student
        frappe.sendmail(
            recipients=[session.student],
            subject=f"Exam Terminated - {session.exam}",
            message=f"Your exam session has been terminated due to exceeding maximum violations allowed."
        )
