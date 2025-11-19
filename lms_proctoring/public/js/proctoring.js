class ProctoringManager {
    constructor(examId, sessionId) {
        this.examId = examId;
        this.sessionId = sessionId;
        this.settings = {};
        this.videoStream = null;
        this.captureInterval = null;
        this.violationCount = 0;
        this.isActive = false;
        
        this.init();
    }
    
    async init() {
        await this.loadSettings();
        await this.setupCamera();
        this.setupEventListeners();
        this.startMonitoring();
    }
    
    async loadSettings() {
        try {
            const response = await frappe.call({
                method: 'lms_proctoring.lms_proctoring.api.proctoring.get_exam_settings',
                args: { exam: this.examId }
            });
            this.settings = response.message;
        } catch (error) {
            console.error('Failed to load settings:', error);
            frappe.msgprint('Failed to load proctoring settings');
        }
    }
    
    async setupCamera() {
        if (!this.settings.enable_camera) return;
        
        try {
            this.videoStream = await navigator.mediaDevices.getUserMedia({
                video: { width: 640, height: 480 },
                audio: false
            });
            
            const videoElement = document.getElementById('proctoring-video');
            if (videoElement) {
                videoElement.srcObject = this.videoStream;
            }
            
            frappe.show_alert({
                message: 'Camera access granted',
                indicator: 'green'
            });
        } catch (error) {
            console.error('Camera access denied:', error);
            frappe.msgprint({
                title: 'Camera Required',
                message: 'Please allow camera access to continue with the exam',
                indicator: 'red'
            });
            this.logViolation('Screen Recording Failed', 'Camera access denied');
        }
    }
    
    setupEventListeners() {
        // Tab switch detection
        if (this.settings.tab_switch_detection) {
            document.addEventListener('visibilitychange', () => {
                if (document.hidden) {
                    this.logViolation('Tab Switch', 'User switched tabs or minimized window');
                }
            });
            
            window.addEventListener('blur', () => {
                this.logViolation('Tab Switch', 'Window lost focus');
            });
        }
        
        // Prevent right-click
        document.addEventListener('contextmenu', (e) => {
            e.preventDefault();
            return false;
        });
        
        // Prevent copy-paste
        document.addEventListener('copy', (e) => {
            e.preventDefault();
            this.logViolation('Suspicious Activity', 'Copy attempt detected');
            return false;
        });
        
        document.addEventListener('paste', (e) => {
            e.preventDefault();
            this.logViolation('Suspicious Activity', 'Paste attempt detected');
            return false;
        });
        
        // Prevent keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey || e.metaKey) {
                const blockedKeys = ['c', 'v', 'x', 'a', 'p', 's'];
                if (blockedKeys.includes(e.key.toLowerCase())) {
                    e.preventDefault();
                    return false;
                }
            }
            
            // Block F12, F11 (fullscreen)
            if (e.key === 'F12' || e.key === 'F11') {
                e.preventDefault();
                return false;
            }
        });
        
        // Fullscreen detection
        document.addEventListener('fullscreenchange', () => {
            if (!document.fullscreenElement) {
                this.logViolation('Suspicious Activity', 'Exited fullscreen mode');
            }
        });
    }
    
    startMonitoring() {
        this.isActive = true;
        
        // Capture frames every 30 seconds
        if (this.settings.enable_camera) {
            this.captureInterval = setInterval(() => {
                this.captureFrame();
            }, 30000);
        }
        
        // Status check every 5 seconds
        setInterval(() => {
            this.checkSessionStatus();
        }, 5000);
    }
    
    async captureFrame() {
        if (!this.videoStream || !this.isActive) return;
        
        try {
            const canvas = document.createElement('canvas');
            const video = document.getElementById('proctoring-video');
            
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            canvas.getContext('2d').drawImage(video, 0, 0);
            
            const imageData = canvas.toDataURL('image/jpeg', 0.8);
            
            const response = await frappe.call({
                method: 'lms_proctoring.lms_proctoring.api.proctoring.capture_frame',
                args: {
                    session: this.sessionId,
                    image_data: imageData,
                    metadata: {
                        timestamp: new Date().toISOString()
                    }
                }
            });
            
            if (this.settings.face_detection) {
                // Face detection would be processed server-side
                // For now, just log the capture
                console.log('Frame captured successfully');
            }
        } catch (error) {
            console.error('Frame capture failed:', error);
        }
    }
    
    async logViolation(type, description) {
        try {
            // Capture current frame as evidence
            let snapshot = null;
            if (this.videoStream) {
                const canvas = document.createElement('canvas');
                const video = document.getElementById('proctoring-video');
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                canvas.getContext('2d').drawImage(video, 0, 0);
                snapshot = canvas.toDataURL('image/jpeg', 0.8);
            }
            
            const response = await frappe.call({
                method: 'lms_proctoring.lms_proctoring.api.proctoring.log_violation',
                args: {
                    session: this.sessionId,
                    violation_type: type,
                    description: description,
                    snapshot: snapshot,
                    metadata: {
                        timestamp: new Date().toISOString(),
                        user_agent: navigator.userAgent
                    }
                }
            });
            
            if (response.message.success) {
                this.violationCount = response.message.total_violations;
                this.showViolationWarning();
            }
        } catch (error) {
            console.error('Failed to log violation:', error);
        }
    }
    
    showViolationWarning() {
        const maxViolations = this.settings.max_violations;
        const remaining = maxViolations - this.violationCount;
        
        if (remaining <= 0) {
            frappe.msgprint({
                title: 'Exam Terminated',
                message: 'Your exam has been terminated due to excessive violations.',
                indicator: 'red'
            });
            this.terminateExam();
        } else if (remaining <= 2) {
            frappe.show_alert({
                message: `Warning: ${remaining} violation(s) remaining before exam termination`,
                indicator: 'red'
            }, 10);
        } else {
            frappe.show_alert({
                message: `Violation logged. ${remaining} violation(s) remaining`,
                indicator: 'orange'
            }, 5);
        }
    }
    
    async checkSessionStatus() {
        try {
            const response = await frappe.call({
                method: 'lms_proctoring.lms_proctoring.api.proctoring.get_session_status',
                args: { session: this.sessionId }
            });
            
            if (response.message.status === 'Terminated') {
                this.terminateExam();
            }
        } catch (error) {
            console.error('Status check failed:', error);
        }
    }
    
    terminateExam() {
        this.isActive = false;
        if (this.captureInterval) {
            clearInterval(this.captureInterval);
        }
        
        if (this.videoStream) {
            this.videoStream.getTracks().forEach(track => track.stop());
        }
        
        // Redirect to exam results or home page
        setTimeout(() => {
            window.location.href = '/lms';
        }, 3000);
    }
    
    async endSession() {
        this.isActive = false;
        
        if (this.captureInterval) {
            clearInterval(this.captureInterval);
        }
        
        if (this.videoStream) {
            this.videoStream.getTracks().forEach(track => track.stop());
        }
        
        try {
            await frappe.call({
                method: 'lms_proctoring.lms_proctoring.api.proctoring.end_session',
                args: { session: this.sessionId }
            });
            
            frappe.show_alert({
                message: 'Proctoring session ended successfully',
                indicator: 'green'
            });
        } catch (error) {
            console.error('Failed to end session:', error);
        }
    }
}

// Initialize proctoring when exam starts
frappe.ready(() => {
    if (window.proctoringConfig && window.proctoringConfig.enabled) {
        window.proctoringManager = new ProctoringManager(
            window.proctoringConfig.examId,
            window.proctoringConfig.sessionId
        );
    }
});
