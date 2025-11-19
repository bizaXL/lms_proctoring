import frappe
from frappe.model.document import Document
from datetime import datetime

class ProctoredExam(Document):
    def validate(self):
        if self.start_time >= self.end_time:
            frappe.throw("End time must be after start time")
        
        # Calculate duration
        start = datetime.strptime(str(self.start_time), '%Y-%m-%d %H:%M:%S')
        end = datetime.strptime(str(self.end_time), '%Y-%m-%d %H:%M:%S')
        self.duration = int((end - start).total_seconds() / 60)
    
    def on_update(self):
        self.update_session_counts()
    
    def update_session_counts(self):
        sessions = frappe.get_all("Proctoring Session",
            filters={"exam": self.name},
            fields=["status"]
        )
        
        self.total_students = len(sessions)
        self.active_sessions = len([s for s in sessions if s.status == "Active"])
        self.completed_sessions = len([s for s in sessions if s.status == "Completed"])

