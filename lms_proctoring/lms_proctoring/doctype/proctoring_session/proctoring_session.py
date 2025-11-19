import frappe
from frappe.model.document import Document
from datetime import datetime

class ProctoringSession(Document):
    def before_save(self):
        if self.status == "Terminated" and not self.end_time:
            self.end_time = datetime.now()
    
    def on_update(self):
        # Update parent exam counts
        if self.exam:
            exam = frappe.get_doc("Proctored Exam", self.exam)
            exam.update_session_counts()
            exam.save()
