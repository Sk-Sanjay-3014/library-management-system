-- Create notification_logs table for tracking all sent notifications
-- Run this SQL in your MySQL database after connecting to 'library_system'

CREATE TABLE IF NOT EXISTS notification_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    notification_type VARCHAR(20) NOT NULL COMMENT 'email or sms',
    recipient VARCHAR(150) NOT NULL COMMENT 'email or phone number',
    book_id INT,
    book_title VARCHAR(255),
    issue_date DATE,
    due_date DATE,
    status VARCHAR(20) NOT NULL COMMENT 'pending, sent, failed, invalid_recipient, mx_check_failed',
    error_message TEXT,
    attempts INT DEFAULT 1,
    sent_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    INDEX idx_student_date (student_id, created_at),
    INDEX idx_status (status),
    INDEX idx_notification_type (notification_type),
    INDEX idx_recipient (recipient)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Create index for finding notifications by status and type
CREATE INDEX idx_status_type ON notification_logs(status, notification_type);

-- Create index for tracking failed sends
CREATE INDEX idx_failed_sends ON notification_logs(status, attempts) WHERE status = 'failed';
