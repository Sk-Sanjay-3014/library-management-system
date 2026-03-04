# Smart Library Management System - Utility Functions
# Helper functions for email, PDF generation, and other utilities
# Author: AI System
# Version: 1.0.0

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import logging
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import mysql.connector
from mysql.connector import Error

# Configure logging
logger = logging.getLogger(__name__)

# ============================================
# EMAIL UTILITIES
# ============================================

class EmailService:
    """
    Service for sending emails
    """
    
    def __init__(self, smtp_server='smtp.gmail.com', smtp_port=587, 
                 sender_email='your_email@gmail.com', sender_password='app_password'):
        """
        Initialize email service
        
        Args:
            smtp_server: SMTP server address
            smtp_port: SMTP port
            sender_email: Sender email address
            sender_password: SMTP password/app token
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password

    def send_due_book_notification(self, recipient_email, student_name, books):
        """
        Send due book notification email
        
        Args:
            recipient_email: Student email
            student_name: Student name
            books: List of due books
        """
        try:
            subject = "Library Books - Due Date Reminder"
            
            body = f"""
            Dear {student_name},

            This is a reminder that the following books are due soon:

            """
            
            for book in books:
                days_to_due = (book['due_date'] - datetime.now().date()).days
                body += f"\n- {book['title']} by {book['author']}\n  Due: {book['due_date']} ({days_to_due} days remaining)"
            
            body += """

            Please return the books on or before the due date to avoid fine charges (₹5 per day).

            Thank you,
            Smart Library Management System
            """
            
            return self._send_email(recipient_email, subject, body)
        
        except Exception as e:
            logger.error(f"Error sending due book notification: {e}")
            return False

    def send_overdue_notification(self, recipient_email, student_name, books, fine_amount):
        """
        Send overdue book notification email
        
        Args:
            recipient_email: Student email
            student_name: Student name
            books: List of overdue books
            fine_amount: Total fine amount
        """
        try:
            subject = "Library Books - Overdue Notice"
            
            body = f"""
            Dear {student_name},

            The following books are overdue:

            """
            
            for book in books:
                days_overdue = (datetime.now().date() - book['due_date']).days
                body += f"\n- {book['title']}\n  Due: {book['due_date']} ({days_overdue} days overdue)"
            
            body += f"""

            Total Fine: ₹{fine_amount}

            Please return the books immediately to avoid further fines.

            Thank you,
            Smart Library Management System
            """
            
            return self._send_email(recipient_email, subject, body)
        
        except Exception as e:
            logger.error(f"Error sending overdue notification: {e}")
            return False

    def send_password_reset_link(self, recipient_email, reset_link):
        """
        Send password reset email (for future use)
        """
        try:
            subject = "Password Reset Request"
            body = f"""
            Dear User,

            Click the link below to reset your password:
            {reset_link}

            This link expires in 24 hours.

            If you didn't request this, please ignore this email.

            Thank you,
            Smart Library Management System
            """
            
            return self._send_email(recipient_email, subject, body)
        
        except Exception as e:
            logger.error(f"Error sending reset email: {e}")
            return False

    def _send_email(self, recipient_email, subject, body):
        """
        Internal method to send email
        """
        try:
            # Create message
            message = MIMEMultipart()
            message["From"] = self.sender_email
            message["To"] = recipient_email
            message["Subject"] = subject
            
            # Add body
            message.attach(MIMEText(body, "plain"))
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(message)
            
            logger.info(f"Email sent successfully to {recipient_email}")
            return True
        
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False

# ============================================
# PDF GENERATION UTILITIES
# ============================================

class PDFService:
    """
    Service for generating PDF reports
    """
    
    @staticmethod
    def generate_student_report(student_info, issued_books, history):
        """
        Generate student report PDF
        
        Args:
            student_info: Student details dictionary
            issued_books: List of currently issued books
            history: Book history list
        
        Returns:
            BytesIO: PDF file content
        """
        try:
            buffer = BytesIO()
            
            # Create PDF
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            elements = []
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#667eea'),
                spaceAfter=30,
                alignment=1
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#764ba2'),
                spaceAfter=12,
                spaceBefore=12
            )
            
            # Title
            elements.append(Paragraph("Smart Library Management System", title_style))
            elements.append(Paragraph("Student Report", title_style))
            elements.append(Spacer(1, 0.3*inch))
            
            # Student Information
            elements.append(Paragraph("Student Information", heading_style))
            student_data = [
                ["Field", "Value"],
                ["Name", student_info.get('student_name', 'N/A')],
                ["Register No", student_info.get('register_no', 'N/A')],
                ["Department", student_info.get('department', 'N/A')],
                ["Email", student_info.get('email', 'N/A')],
                ["Phone", student_info.get('phone', 'N/A')],
            ]
            
            student_table = Table(student_data)
            student_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            elements.append(student_table)
            elements.append(Spacer(1, 0.3*inch))
            
            # Currently Issued Books
            elements.append(Paragraph("Currently Issued Books", heading_style))
            if issued_books:
                issued_data = [["Title", "Author", "Issue Date", "Due Date", "Status"]]
                for book in issued_books:
                    issued_data.append([
                        book.get('title', 'N/A'),
                        book.get('author', 'N/A'),
                        str(book.get('issue_date', 'N/A')),
                        str(book.get('due_date', 'N/A')),
                        'Active' if book.get('is_returned') == False else 'Returned'
                    ])
                
                issued_table = Table(issued_data)
                issued_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                elements.append(issued_table)
            else:
                elements.append(Paragraph("No currently issued books", styles['Normal']))
            
            elements.append(Spacer(1, 0.3*inch))
            
            # Page Break
            elements.append(PageBreak())
            
            # Book History
            elements.append(Paragraph("Book History", heading_style))
            if history:
                history_data = [["Title", "Author", "Issued", "Returned", "Fine"]]
                for book in history:
                    history_data.append([
                        book.get('title', 'N/A'),
                        book.get('author', 'N/A'),
                        str(book.get('issue_date', 'N/A')),
                        str(book.get('return_date', 'Not returned')),
                        f"₹{book.get('fine_amount', 0)}"
                    ])
                
                history_table = Table(history_data)
                history_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                elements.append(history_table)
            else:
                elements.append(Paragraph("No book history", styles['Normal']))
            
            # Footer
            elements.append(Spacer(1, 0.5*inch))
            footer_text = f"Report generated on {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
            elements.append(Paragraph(footer_text, styles['Normal']))
            
            # Build PDF
            doc.build(elements)
            buffer.seek(0)
            
            logger.info("Student report PDF generated successfully")
            return buffer
        
        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            return None

    @staticmethod
    def generate_admin_report(db_config, date_from, date_to):
        """
        Generate admin analytics report PDF
        """
        # This would generate comprehensive admin reports
        # Implementation details similar to student report
        pass

# ============================================
# DATA EXPORT UTILITIES
# ============================================

class ExportService:
    """
    Service for exporting data in various formats
    """
    
    @staticmethod
    def export_to_csv(data, filename):
        """
        Export data to CSV format
        
        Args:
            data: List of dictionaries
            filename: Output filename
        """
        try:
            import csv
            
            if not data:
                return False
            
            keys = data[0].keys()
            
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(data)
            
            logger.info(f"Data exported to CSV: {filename}")
            return True
        
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return False

    @staticmethod
    def export_to_json(data, filename):
        """
        Export data to JSON format
        """
        try:
            import json
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, default=str)
            
            logger.info(f"Data exported to JSON: {filename}")
            return True
        
        except Exception as e:
            logger.error(f"Error exporting to JSON: {e}")
            return False

# ============================================
# VALIDATION UTILITIES
# ============================================

class ValidationService:
    """
    Service for data validation
    """
    
    @staticmethod
    def validate_email(email):
        """Validate email format"""
        import re
        pattern = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
        return re.match(pattern, email) is not None

    @staticmethod
    def validate_phone(phone):
        """Validate phone number format"""
        import re
        pattern = r'^[0-9\-\+]{10,13}$'
        return re.match(pattern, phone) is not None

    @staticmethod
    def validate_register_no(register_no):
        """Validate register number format"""
        return len(register_no) >= 3 and len(register_no) <= 20

    @staticmethod
    def validate_book_title(title):
        """Validate book title"""
        return len(title) >= 3 and len(title) <= 255

# ============================================
# DATE & TIME UTILITIES
# ============================================

class DateService:
    """
    Service for date and time operations
    """
    
    @staticmethod
    def get_issue_due_date(days=14):
        """Get due date based on issue date"""
        return datetime.now().date() + timedelta(days=days)

    @staticmethod
    def calculate_fine(due_date, fine_per_day=5):
        """Calculate fine for overdue books"""
        today = datetime.now().date()
        if today > due_date:
            days_overdue = (today - due_date).days
            return days_overdue * fine_per_day
        return 0

    @staticmethod
    def is_overdue(due_date):
        """Check if date is overdue"""
        return datetime.now().date() > due_date

    @staticmethod
    def days_until_due(due_date):
        """Calculate days remaining until due"""
        today = datetime.now().date()
        return (due_date - today).days

    @staticmethod
    def format_date(date_obj, format_str='%d-%m-%Y'):
        """Format date to string"""
        if isinstance(date_obj, str):
            return date_obj
        return date_obj.strftime(format_str) if date_obj else 'N/A'

# ============================================
# STATISTICS & ANALYTICS
# ============================================

class AnalyticsService:
    """
    Service for generating analytics and statistics
    """
    
    def __init__(self, db_connection):
        """Initialize with database connection"""
        self.db = db_connection

    def get_most_borrowed_books(self, limit=10):
        """Get most borrowed books"""
        try:
            cursor = self.db.cursor(dictionary=True)
            cursor.execute("""
                SELECT b.title, b.author, COUNT(ib.issue_id) as borrow_count
                FROM books b
                LEFT JOIN issued_books ib ON b.book_id = ib.book_id
                GROUP BY b.book_id
                ORDER BY borrow_count DESC
                LIMIT %s
            """, (limit,))
            return cursor.fetchall()
        except Exception as e:
            logger.error(f"Error getting most borrowed books: {e}")
            return []

    def get_overdue_statistics(self):
        """Get overdue books statistics"""
        try:
            cursor = self.db.cursor(dictionary=True)
            cursor.execute("""
                SELECT COUNT(*) as overdue_count, SUM(DATEDIFF(CURDATE(), due_date) * 5) as total_fine
                FROM issued_books
                WHERE is_returned = FALSE AND due_date < CURDATE()
            """)
            return cursor.fetchone()
        except Exception as e:
            logger.error(f"Error getting overdue statistics: {e}")
            return None

    def get_student_statistics(self):
        """Get student registration statistics"""
        try:
            cursor = self.db.cursor(dictionary=True)
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_students,
                    SUM(CASE WHEN is_active = TRUE THEN 1 ELSE 0 END) as active_students
                FROM students
            """)
            return cursor.fetchone()
        except Exception as e:
            logger.error(f"Error getting student statistics: {e}")
            return None

# ============================================
# HELPER FUNCTIONS
# ============================================

def log_activity(activity_type, user_id, description, status='success'):
    """
    Log system activity (for audit trail in future)
    """
    timestamp = datetime.now()
    logger.info(f"[{timestamp}] {activity_type} | User: {user_id} | Status: {status} | {description}")

def cleanup_old_sessions(db_connection, days=7):
    """
    Clean up old session data (for optimization)
    """
    try:
        cursor = db_connection.cursor()
        cutoff_date = datetime.now() - timedelta(days=days)
        cursor.execute("""
            DELETE FROM attendance
            WHERE login_date < %s
        """, (cutoff_date.date(),))
        db_connection.commit()
        logger.info("Old session data cleaned up")
        return True
    except Exception as e:
        logger.error(f"Error cleaning up sessions: {e}")
        return False

def generate_unique_id(prefix=''):
    """
    Generate unique ID for books, issues, etc.
    """
    import uuid
    return f"{prefix}{uuid.uuid4().hex[:12].upper()}"
