from . import __version__ as app_version

app_name = "lms_proctoring"
app_title = "LMS Proctoring"
app_publisher = "Your Company"
app_description = "Proctoring System for Frappe LMS"
app_icon = "octicon octicon-eye"
app_color = "blue"
app_email = "balaji.k@seria.in"
app_license = "MIT"

# Document Events
doc_events = {
    "LMS Quiz": {
        "on_submit": "lms_proctoring.lms_proctoring.api.proctoring.finalize_proctoring_session"
    }
}

# Web Routes
web_include_js = [
    "proctoring.bundle.js"
]

web_include_css = [
    "proctoring.bundle.css"
]

# API Routes
api_routes = [
    {
        "path": "api/method/lms_proctoring.api.proctoring.start_session",
        "method": "POST"
    },
    {
        "path": "api/method/lms_proctoring.api.proctoring.capture_frame",
        "method": "POST"
    },
    {
        "path": "api/method/lms_proctoring.api.proctoring.log_violation",
        "method": "POST"
    }
]

# Scheduled Tasks
scheduler_events = {
    "all": [
        "lms_proctoring.lms_proctoring.api.proctoring.cleanup_old_sessions"
    ],
    "hourly": [
        "lms_proctoring.lms_proctoring.api.proctoring.process_pending_violations"
    ]
}
