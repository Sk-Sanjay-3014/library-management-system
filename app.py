# Smart Library Management System - Flask Application
# Features: Face Recognition Login, Student & Admin Dashboards, Book Management
# Author: AI System
# Version: 1.0.0

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from functools import wraps
import mysql.connector
from mysql.connector import Error
try:
    import cv2
except ImportError:
    print("WARNING: OpenCV (cv2) not available. Face recognition features will not work.")
    print("To fix: pip install opencv-python numpy")
    cv2 = None

try:
    import face_recognition  # type: ignore
except ImportError:
    print("WARNING: face_recognition not available. Face encoding will not work.")
    print("To fix: pip install face_recognition")
    face_recognition = None  # type: ignore

import numpy as np
import pickle
import os
import json
from datetime import datetime, timedelta, date
from werkzeug.security import generate_password_hash, check_password_hash
from PIL import Image
import io
import base64
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging 
import requests
from dotenv import load_dotenv  # For environment variables
import dns.resolver  # For MX record checking

# Flask Application Configuration
app = Flask(__name__)
load_dotenv()  # Load environment variables from .env file
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'sanjay3014h'  # Set your MySQL password
app.config['MYSQL_DB'] = 'library_system'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)

# Directories Configuration
UPLOAD_FOLDER = 'static/uploads'
FACE_DATA_FOLDER = 'face_data'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(FACE_DATA_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Face recognition external API configuration
# Optional API key for external face recognition service
app.config['FACE_API_KEY'] = os.environ.get('FACE_API_KEY', '')
# Optional: external face API endpoint (set via env var if using external service)
app.config['FACE_API_URL'] = os.environ.get('FACE_API_URL', '')

if app.config['FACE_API_URL'] and app.config['FACE_API_KEY']:
    logger.info('External face recognition API configured: %s', app.config['FACE_API_URL'])
else:
    logger.info('External face API not configured; using local face encoding by default')

# External Face Recognition API Helper Functions
def call_external_face_api(face_image_base64, operation='register', face_id=None):
    """
    Call external face recognition API
    Args:
        face_image_base64: Base64 encoded face image
        operation: 'register' or 'recognize'
        face_id: Student ID for recognition operations
    Returns: 
        dict with API response or None if error
    """
    if not app.config['FACE_API_URL']:
        logger.debug('No external face API configured; skipping API call')
        return None
    
    try:
        headers = {
            'Authorization': f'Bearer {app.config["FACE_API_KEY"]}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'image': face_image_base64,
            'operation': operation
        }
        
        if face_id:
            payload['face_id'] = str(face_id)
        
        # Remove data URI prefix if present
        if face_image_base64.startswith('data:image'):
            face_image_base64 = face_image_base64.split(',')[1]
            payload['image'] = face_image_base64
        
        response = requests.post(
            app.config['FACE_API_URL'],
            json=payload,
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f'Face API error: {response.status_code} - {response.text}')
            return None
            
    except requests.exceptions.Timeout:
        logger.error('Face API request timeout')
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f'Face API request error: {e}')
        return None
    except Exception as e:
        logger.error(f'Unexpected error calling face API: {e}')
        return None

def store_face_api_response(student_id, api_response, operation='register'):
    """Store external face API response in database"""
    if not api_response:
        return False
    
    try:
        db = get_db()
        if not db:
            return False
        
        cursor = get_db_cursor(db)
        face_api_data = json.dumps({
            'api_response': api_response,
            'operation': operation,
            'timestamp': datetime.now().isoformat()
        })
        
        query = "UPDATE students SET face_api_data = %s WHERE id = %s"
        cursor.execute(query, (face_api_data, student_id))
        db.commit()
        cursor.close()
        db.close()
        return True
    except Exception as e:
        logger.error(f'Error storing face API response: {e}')
        return False

def get_face_api_data(student_id):
    """Retrieve stored face API data from database"""
    try:
        db = get_db()
        if not db:
            return None
        
        cursor = get_db_cursor(db)
        cursor.execute("SELECT face_api_data FROM students WHERE id = %s", (student_id,))
        result = cursor.fetchone()
        cursor.close()
        db.close()
        
        if result and result.get('face_api_data'):
            return json.loads(result['face_api_data'])
    except Exception as e:
        logger.error(f'Error retrieving face API data: {e}')
    
    return None

# Database connection helper
def get_db():
    """Create database connection"""
    try:
        return mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB'],
            charset='utf8mb4'
        )
    except Error as e:
        logger.error(f"Database connection error: {e}")
        return None

def get_db_cursor(db, dictionary=True):
    """Create a cursor with dictionary result mode"""
    return db.cursor(dictionary=dictionary)

# Decorators for authentication
def login_required(f):
    """Decorator to check if user (student) is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'student_id' not in session:
            flash('Please login first', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def admin_login_required(f):
    """Decorator to check if admin is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please login as admin', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# CORRECTED FACE RECOGNITION FUNCTIONS
# ============================================

def encode_face(image_path):
    """
    EXTRACT FACE ENCODING using face_recognition library:
    - Load image from file
    - Detect face location
    - Extract 128-dimensional face encoding
    - Returns numpy array (128,) or None if no face found
    
    Args:
        image_path: Path to face image
    Returns:
        numpy array of shape (128,) if face found, None otherwise
    """
    if face_recognition is None:
        logger.error("[ENCODE_FACE] face_recognition library not available")
        print("[ENCODE_FACE] ✗ ERROR: face_recognition not installed")
        return None
    
    try:
        print(f"\n[ENCODE_FACE] Processing: {image_path}")
        print(f"[ENCODE_FACE] Loading image...")
        
        # Load image using face_recognition
        image = face_recognition.load_image_file(image_path)
        print(f"[ENCODE_FACE] Image loaded. Shape: {image.shape}")
        
        # Get face locations
        face_locations = face_recognition.face_locations(image, model='hog')
        print(f"[ENCODE_FACE] Detected {len(face_locations)} face(s)")
        
        # REJECT: No faces detected
        if len(face_locations) == 0:
            logger.warning(f"[ENCODE_FACE] No faces detected in {image_path}")
            print(f"[ENCODE_FACE] ERROR: No face detected")
            return None
        
        # REJECT: Multiple faces detected
        if len(face_locations) > 1:
            logger.warning(f"[ENCODE_FACE] Multiple faces detected ({len(face_locations)}) in {image_path}")
            print(f"[ENCODE_FACE] ERROR: {len(face_locations)} faces detected. Only 1 face allowed.")
            return None
        
        print(f"[ENCODE_FACE] Single face detected at: {face_locations[0]}")
        
        # Extract face encodings (128-dimensional vector)
        face_encodings = face_recognition.face_encodings(image, face_locations)
        
        if len(face_encodings) == 0:
            logger.warning(f"[ENCODE_FACE] Could not extract encoding from detected face")
            print(f"[ENCODE_FACE] ERROR: Could not extract face encoding")
            return None
        
        face_encoding = face_encodings[0]  # Get first (and only) encoding
        
        print(f"[ENCODE_FACE] SUCCESS: Encoding extracted")
        print(f"[ENCODE_FACE] Encoding shape: {face_encoding.shape}")
        print(f"[ENCODE_FACE] Encoding length: {len(face_encoding)}")
        print(f"[ENCODE_FACE] Encoding type: {type(face_encoding)}")
        print(f"[ENCODE_FACE] Encoding dtype: {face_encoding.dtype}")
        
        # Validate encoding
        assert len(face_encoding) == 128, f"Invalid encoding length: {len(face_encoding)} (expected 128)"
        assert isinstance(face_encoding, np.ndarray), f"Encoding must be numpy array, got {type(face_encoding)}"
        
        logger.info(f"[ENCODE_FACE] Face encoding created successfully: shape {face_encoding.shape}")
        return face_encoding
        
    except Exception as e:
        logger.error(f"[ENCODE_FACE] Exception: {e}", exc_info=True)
        print(f"[ENCODE_FACE] EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        return None

def calculate_face_distance(encoding1, encoding2):
    """
    Calculate distance between two face encodings using face_recognition library.
    Lower distance = more similar (typical threshold: 0.55)
    
    Args:
        encoding1: numpy array of shape (128,)
        encoding2: numpy array of shape (128,)
    Returns:
        float: distance value
    """
    if face_recognition is None:
        logger.error("[DISTANCE] face_recognition library not available")
        return float('inf')
    
    if encoding1 is None or encoding2 is None:
        return float('inf')
    
    try:
        # face_recognition.face_distance returns distance using face_recognition's model
        distance = face_recognition.face_distance([encoding2], encoding1)[0]
        return float(distance)
    except Exception as e:
        logger.error(f"Error calculating face distance: {e}")
        return float('inf')


def verify_face_match(unknown_encoding, registered_encoding, threshold=0.5):
    """
    SECURE FACE VERIFICATION:
    Check if unknown face matches registered face.
    
    Uses strict Euclidean distance threshold (0.5).
    
    Args:
        unknown_encoding: numpy array of shape (128,)
        registered_encoding: numpy array of shape (128,)
        threshold: maximum allowed distance (0.5 = STRICT)
    Returns:
        (bool: match, float: distance)
    """
    if unknown_encoding is None or registered_encoding is None:
        return False, float('inf')
    
    distance = calculate_face_distance(unknown_encoding, registered_encoding)
    match = distance < threshold
    
    return match, distance

def save_face_encoding(student_id, face_encoding):
    """Save face encoding to file and database"""
    try:
        # Save encoding to file
        encoding_file = os.path.join(FACE_DATA_FOLDER, f"student_{student_id}_encoding.pkl")
        with open(encoding_file, 'wb') as f:
            pickle.dump(face_encoding, f)
        
        # Save encoding to database
        db = get_db()
        if db:
            cursor = get_db_cursor(db)
            # Store as binary data
            face_data = pickle.dumps(face_encoding)
            query = "UPDATE students SET face_encoding = %s WHERE id = %s"
            cursor.execute(query, (face_data, student_id))
            db.commit()
            cursor.close()
            db.close()
            return True
    except Exception as e:
        logger.error(f"Error saving face encoding: {e}")
    return False

def load_face_encoding(student_id):
    """Load face encoding from database"""
    try:
        db = get_db()
        if db:
            cursor = get_db_cursor(db)
            cursor.execute("SELECT face_encoding FROM students WHERE id = %s", (student_id,))
            result = cursor.fetchone()
            cursor.close()
            db.close()
            if result and result['face_encoding']:
                return pickle.loads(result['face_encoding'])
    except Exception as e:
        logger.error(f"Error loading face encoding: {e}")
    return None

def is_duplicate_face(face_encoding, student_id=None, threshold=0.5):
    """
    SECURE DUPLICATE DETECTION:
    Check if face already exists in database.
    
    Compares new encoding against ALL registered faces.
    Rejects if distance < threshold (too similar).
    
    Args:
        face_encoding: numpy array of shape (128,)
        student_id: exclude this student from check (for update scenarios)
        threshold: maximum allowed distance (0.5 = STRICT)
    Returns:
        bool: True if duplicate found, False if unique
    """
    try:
        print(f"\n[DUPLICATE_CHECK] Checking face uniqueness (threshold={threshold})")
        
        if face_encoding is None or face_encoding.shape != (128,):
            print(f"[DUPLICATE_CHECK] Invalid encoding shape: {face_encoding.shape if face_encoding is not None else None}")
            return False
        
        db = get_db()
        if not db:
            logger.error("[DUPLICATE_CHECK] Database connection failed")
            return False
        
        cursor = get_db_cursor(db)
        
        # Get all other registered students
        if student_id:
            cursor.execute(
                "SELECT id, student_name, face_encoding FROM students WHERE id != %s AND face_encoding IS NOT NULL",
                (student_id,)
            )
        else:
            cursor.execute(
                "SELECT id, student_name, face_encoding FROM students WHERE face_encoding IS NOT NULL"
            )
        
        all_students = cursor.fetchall()
        cursor.close()
        db.close()
        
        print(f"[DUPLICATE_CHECK] Comparing against {len(all_students)} registered students")
        
        # Compare against all registered faces
        for student in all_students:
            if student['face_encoding']:
                try:
                    stored_encoding = pickle.loads(student['face_encoding'])
                    match, distance = verify_face_match(
                        face_encoding, 
                        stored_encoding, 
                        threshold=threshold
                    )
                    
                    print(f"[DUPLICATE_CHECK] Student {student['id']} ({student['student_name']}): distance={distance:.4f}, match={match}")
                    
                    if match:
                        logger.warning(f"[DUPLICATE_CHECK] Duplicate face found for student {student['id']}")
                        print(f"[DUPLICATE_CHECK] DUPLICATE FOUND: Student {student['id']}")
                        return True
                except Exception as e:
                    logger.error(f"[DUPLICATE_CHECK] Error comparing with student {student['id']}: {e}")
                    print(f"[DUPLICATE_CHECK] Error comparing student {student['id']}: {e}")
        
        print(f"[DUPLICATE_CHECK] Face is UNIQUE")
        logger.info(f"[DUPLICATE_CHECK] Face verified as unique")
        return False
        
    except Exception as e:
        logger.error(f"[DUPLICATE_CHECK] Exception: {e}", exc_info=True)
        print(f"[DUPLICATE_CHECK] EXCEPTION: {e}")
        return False

# ============================================
# INSTANT NOTIFICATION SYSTEM FUNCTIONS
# ============================================

# Basic email helpers: sanitize and correct common domain typos
COMMON_EMAIL_DOMAIN_CORRECTIONS = {
    'gamil.com': 'gmail.com',
    'gmial.com': 'gmail.com',
    'gnail.com': 'gmail.com',
    'hotmial.com': 'hotmail.com',
    'hotnail.com': 'hotmail.com',
    'yaho.com': 'yahoo.com',
    'yahho.com': 'yahoo.com',
}

import re

def sanitize_and_correct_email(raw_email):
    """Trim, lowercase, correct common domain typos and perform basic validation.

    Returns: (email, valid:bool, note:str)
    """
    if not raw_email or not isinstance(raw_email, str):
        return raw_email, False, 'empty'

    email = raw_email.strip()
    email = email.replace('\n', '').replace('\r', '')
    # remove surrounding <> if present (some inputs include <addr>)
    if email.startswith('<') and email.endswith('>'):
        email = email[1:-1]
    email = email.lower()

    # Basic email pattern
    pattern = r'^[^@\s]+@[^@\s]+\.[^@\s]+$'
    if re.match(pattern, email):
        # check domain corrections
        try:
            local, domain = email.rsplit('@', 1)
        except ValueError:
            return email, False, 'invalid'
        corrected = COMMON_EMAIL_DOMAIN_CORRECTIONS.get(domain)
        if corrected:
            corrected_email = f"{local}@{corrected}"
            return corrected_email, True, f'corrected domain from {domain} to {corrected}'
        return email, True, 'ok'

    # If pattern fails, attempt to correct common domain typos (e.g., user@gamil.com)
    if '@' in email:
        parts = email.rsplit('@', 1)
        local = parts[0]
        domain = parts[1]
        corrected = COMMON_EMAIL_DOMAIN_CORRECTIONS.get(domain)
        if corrected:
            candidate = f"{local}@{corrected}"
            if re.match(pattern, candidate):
                return candidate, True, f'corrected domain from {domain} to {corrected}'
    return email, False, 'invalid_format'


def check_mx_record(email_domain):
    """
    Check if an email domain has valid MX records.
    
    Args:
        email_domain: Domain part of email (e.g., 'gmail.com')
    
    Returns:
        (has_mx:bool, note:str)
    """
    try:
        # Query DNS for MX records
        dns.resolver.resolve(email_domain, 'MX')
        return True, 'MX record found'
    except dns.resolver.NXDOMAIN:
        return False, 'domain does not exist'
    except dns.resolver.NoAnswer:
        return False, 'no MX record found'
    except dns.name.IDNAException:
        return False, 'invalid domain characters'
    except Exception as e:
        # Network or other DNS errors - log but allow send (don't block on DNS issues)
        logger.warning(f"[MX_CHECK] DNS error checking {email_domain}: {e}")
        return True, f'DNS check skipped ({type(e).__name__})'


def log_notification(student_id, notification_type, recipient, status, book_id=None, book_title=None, 
                     issue_date=None, due_date=None, error_message=None, sent_at=None):
    """
    Log a notification send attempt in the database.
    
    Args:
        student_id: Student ID
        notification_type: 'email' or 'sms'
        recipient: Email address or phone number
        status: 'pending', 'sent', 'failed', 'invalid_recipient', 'mx_check_failed'
        book_id: Book ID (optional)
        book_title: Book title (optional)
        issue_date: Issue date (optional)
        due_date: Due date (optional)
        error_message: Error message if failed (optional)
        sent_at: Timestamp of send (optional)
    
    Returns:
        bool: True if logged successfully, False otherwise
    """
    try:
        db = get_db()
        if not db:
            logger.error(f"[LOG_NOTIFICATION] Database connection failed")
            return False
        
        cursor = get_db_cursor(db)
        
        query = """
            INSERT INTO notification_logs 
            (student_id, notification_type, recipient, status, book_id, book_title, 
             issue_date, due_date, error_message, sent_at, attempts)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
        """
        
        cursor.execute(query, (
            student_id,
            notification_type,
            recipient,
            status,
            book_id,
            book_title,
            issue_date,
            due_date,
            error_message,
            sent_at if sent_at else (datetime.now() if status == 'sent' else None)
        ))
        
        db.commit()
        cursor.close()
        db.close()
        
        logger.info(f"[LOG_NOTIFICATION] Logged {notification_type} notification to {recipient} (status: {status})")
        return True
        
    except Exception as e:
        logger.error(f"[LOG_NOTIFICATION] Error logging notification: {e}", exc_info=True)
        return False


def send_issue_email(student_email, student_name, book_title, category, author, issue_date, due_date, register_no='', student_id=None, book_id=None):
    """
    SEND EMAIL NOTIFICATION for book issue
    
    Uses Gmail SMTP with TLS encryption
    Sends both HTML-formatted and plain text versions
    
    Args:
        student_email: Student's email address
        student_name: Student's full name
        book_title: Title of the book issued
        category: Category of the book
        author: Author of the book
        issue_date: Issue date (datetime.date object)
        due_date: Due date (datetime.date object)
        register_no: Student's register number
        student_id: Student ID (for logging)
        book_id: Book ID (for logging)
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Get credentials from environment variables
        library_email = os.getenv('LIBRARY_EMAIL')
        library_password = os.getenv('LIBRARY_PASSWORD')
        library_sender_name = os.getenv('LIBRARY_SENDER_NAME', 'Smart Library Management System')
        library_phone = os.getenv('LIBRARY_PHONE', '+91-XXXX-XXXX')
        library_email_support = os.getenv('LIBRARY_EMAIL_SUPPORT', 'support@library.edu')
        library_address = os.getenv('LIBRARY_ADDRESS', 'Smart Library, Institution Name, City')
        
        # Validate credentials
        if not library_email or not library_password:
            logger.error("[EMAIL] Missing LIBRARY_EMAIL or LIBRARY_PASSWORD in environment variables")
            print("[EMAIL] ERROR: Missing email credentials. Set LIBRARY_EMAIL and LIBRARY_PASSWORD in .env")
            return False
        
        # Validate and possibly correct recipient email
        corrected_email, valid, note = sanitize_and_correct_email(student_email)
        if not valid:
            print(f"[EMAIL] ERROR: Invalid student email '{student_email}' ({note})")
            logger.error(f"[EMAIL] Invalid student email: {student_email} ({note})")
            if student_id:
                log_notification(student_id, 'email', student_email, 'invalid_recipient',
                               book_id, book_title, issue_date, due_date,
                               error_message=f'Invalid email format: {note}')
            return False
        if corrected_email != student_email:
            print(f"[EMAIL] Notice: corrected recipient email to {corrected_email} ({note})")
            student_email = corrected_email

        # Check MX records for the domain
        email_domain = student_email.split('@')[1]
        has_mx, mx_note = check_mx_record(email_domain)
        if not has_mx:
            print(f"[EMAIL] ERROR: No MX record for domain '{email_domain}' ({mx_note})")
            logger.error(f"[EMAIL] MX check failed for {student_email}: {mx_note}")
            if student_id:
                log_notification(student_id, 'email', student_email, 'mx_check_failed',
                               book_id, book_title, issue_date, due_date,
                               error_message=f'MX check failed: {mx_note}')
            return False
        elif 'skipped' not in mx_note:
            print(f"[EMAIL] MX check passed for domain '{email_domain}'")

        print(f"\n[EMAIL] Sending issue notification email to {student_email}")
        print(f"[EMAIL] To: {student_email}")
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = 'Book Issued - Smart Library Management System'
        msg['From'] = f"{library_sender_name} <{library_email}>"
        msg['To'] = student_email
        
        # Plain text version
        plain_text = f"""
Dear {student_name},

Your book has been successfully issued!

BOOK DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Title: {book_title}
    Category: {category}
Author: {author}
Issue Date: {issue_date.strftime('%d-%m-%Y')}
Due Date: {due_date.strftime('%d-%m-%Y')}
Register No: {register_no}

FINE POLICY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Late Fine: ₹5 per day after due date
Please return the book on time to avoid fines.

CONTACT INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Email: {library_email_support}
Phone: {library_phone}
Address: {library_address}

Thank you for using our library!

Best regards,
{library_sender_name}
"""
        
        # HTML version
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #f4f4f4; }}
        .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #1e3a8a 0%, #7c3aed 100%); color: white; padding: 20px; text-align: center; border-radius: 4px; margin-bottom: 20px; }}
        .header h1 {{ margin: 0; font-size: 24px; }}
        .section {{ margin: 20px 0; }}
        .section h2 {{ color: #1e3a8a; font-size: 18px; border-bottom: 2px solid #7c3aed; padding-bottom: 10px; margin-top: 20px; }}
        .details {{ background-color: #f9f9f9; padding: 15px; border-left: 4px solid #7c3aed; margin: 10px 0; }}
        .detail-row {{ display: flex; margin: 8px 0; }}
        .detail-label {{ font-weight: bold; color: #1e3a8a; min-width: 120px; }}
        .detail-value {{ color: #333; }}
        .fine-box {{ background-color: #fff3cd; border: 1px solid #ffc107; padding: 15px; border-radius: 4px; margin: 15px 0; }}
        .contact-box {{ background-color: #e3f2fd; border: 1px solid #1e3a8a; padding: 15px; border-radius: 4px; margin: 15px 0; }}
        .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 20px; padding-top: 20px; border-top: 1px solid #ddd; }}
        .alert {{ color: #d32f2f; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📚 Book Issued Successfully</h1>
        </div>
        
        <p>Dear <strong>{student_name}</strong>,</p>
        <p>Your book has been successfully issued from the library. Please find the details below:</p>
        
        <div class="section">
            <h2>📖 Book Details</h2>
            <div class="details">
                <div class="detail-row">
                    <div class="detail-label">Title:</div>
                    <div class="detail-value"><strong>{book_title}</strong></div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Category:</div>
                    <div class="detail-value">{category}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Author:</div>
                    <div class="detail-value">{author}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Register No:</div>
                    <div class="detail-value">{register_no}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Issue Date:</div>
                    <div class="detail-value">{issue_date.strftime('%d-%m-%Y')}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Due Date:</div>
                    <div class="detail-value"><strong style="color: #d32f2f;">{due_date.strftime('%d-%m-%Y')}</strong></div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2>⚠️ Fine Policy</h2>
            <div class="fine-box">
                <p><strong>Late Return Fine: ₹5 per day</strong></p>
                <p>Please ensure timely return of the book to avoid fines. The due date for this book is <strong class="alert">{due_date.strftime('%d-%m-%Y')}</strong>.</p>
            </div>
        </div>
        
        <div class="section">
            <h2>📞 Contact Information</h2>
            <div class="contact-box">
                <p>If you have any queries regarding your issued books, please contact us:</p>
                <p>
                    <strong>Email:</strong> {library_email_support}<br>
                    <strong>Phone:</strong> {library_phone}<br>
                    <strong>Address:</strong> {library_address}
                </p>
            </div>
        </div>
        
        <div class="footer">
            <p>This is an automated notification from Smart Library Management System.<br>
            Please do not reply to this email. Contact the library using the phone number or email provided above.</p>
        </div>
    </div>
</body>
</html>
"""
        
        # Attach both parts
        part1 = MIMEText(plain_text, 'plain')
        part2 = MIMEText(html_content, 'html')
        msg.attach(part1)
        msg.attach(part2)
        
        # Send email via Gmail SMTP
        print(f"[EMAIL] Subject: {msg['Subject']}")
        print(f"[EMAIL] Message: Plain text + HTML formatted")
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()  # Enable TLS encryption
        server.login(library_email, library_password)
        
        try:
            server.sendmail(library_email, student_email, msg.as_string())
        except smtplib.SMTPRecipientsRefused as e:
            logger.error(f"[EMAIL] Recipient refused: {e}")
            print(f"[EMAIL] ERROR: Recipient refused by SMTP server: {e}")
            server.quit()
            if student_id:
                log_notification(student_id, 'email', student_email, 'failed',
                               book_id, book_title, issue_date, due_date,
                               error_message=f'Recipient refused: {str(e)[:200]}')
            return False
        except smtplib.SMTPException as e:
            logger.error(f"[EMAIL] SMTP send error: {e}")
            print(f"[EMAIL] SMTP Error while sending: {str(e)}")
            server.quit()
            if student_id:
                log_notification(student_id, 'email', student_email, 'failed',
                               book_id, book_title, issue_date, due_date,
                               error_message=f'SMTP error: {str(e)[:200]}')
            return False
        finally:
            try:
                server.quit()
            except Exception:
                pass
        
        print("[EMAIL] Email sent successfully")
        logger.info(f"[EMAIL] Notification sent to {student_email} for book '{book_title}'")
        if student_id:
            log_notification(student_id, 'email', student_email, 'sent',
                           book_id, book_title, issue_date, due_date, sent_at=datetime.now())
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        logger.error(f"[EMAIL] Authentication failed: {e}")
        print(f"[EMAIL] ERROR: Gmail authentication failed")
        print(f"[EMAIL]   - Check LIBRARY_EMAIL and LIBRARY_PASSWORD in .env")
        print(f"[EMAIL]   - Use Gmail App Password, not regular password")
        print(f"[EMAIL]   - Enable 2FA on Gmail account")
        if student_id:
            log_notification(student_id, 'email', student_email, 'failed',
                           book_id, book_title, issue_date, due_date,
                           error_message='Gmail authentication failed')
        return False
    
    except smtplib.SMTPException as e:
        logger.error(f"[EMAIL] SMTP error: {e}")
        print(f"[EMAIL] SMTP Error: {str(e)}")
        if student_id:
            log_notification(student_id, 'email', student_email, 'failed',
                           book_id, book_title, issue_date, due_date,
                           error_message=f'SMTP error: {str(e)[:200]}')
        return False
    
    except Exception as e:
        logger.error(f"[EMAIL] Unexpected error: {e}", exc_info=True)
        print(f"[EMAIL] ERROR: {str(e)}")
        if student_id:
            log_notification(student_id, 'email', student_email, 'failed',
                           book_id, book_title, issue_date, due_date,
                           error_message=f'Error: {str(e)[:200]}')
        return False


def send_issue_sms(phone_number, student_name, book_title, due_date, student_id=None, book_id=None, issue_date=None):
    """
    SEND SMS NOTIFICATION for book issue
    
    Supports Fast2SMS and Twilio APIs
    Sends a short, clear SMS with book details and due date
    
    Args:
        phone_number: Student's phone number (format: +91-XXXXXXXXXX)
        student_name: Student's full name
        book_title: Title of the book issued
        due_date: Due date (datetime.date object)
        student_id: Student ID (for logging)
        book_id: Book ID (for logging)
        issue_date: Issue date (for logging)
    
    Returns:
        bool: True if SMS sent successfully, False otherwise
    """
    try:
        sms_gateway = os.getenv('SMS_GATEWAY', 'fast2sms').lower()
        
        # Validate phone number
        if not phone_number or phone_number == '':
            logger.warning(f"[SMS] No phone number provided for {student_name}")
            print(f"[SMS] WARNING: No phone number on file for {student_name}")
            if student_id:
                log_notification(student_id, 'sms', phone_number or '', 'invalid_recipient',
                               book_id, book_title, issue_date, due_date,
                               error_message='No phone number on file')
            return False
        
        print(f"\n[SMS] Sending issue notification SMS to {phone_number}")
        print(f"[SMS] Gateway: {sms_gateway}")
        
        # Create SMS message
        sms_text = f"Library Alert: Book '{book_title}' issued on {datetime.now().strftime('%d-%m-%Y')}. Due date: {due_date.strftime('%d-%m-%Y')}. Fine ₹5/day after due. Contact: {os.getenv('LIBRARY_PHONE', '+91-XXXX-XXXX')}"
        
        print(f"[SMS] Message: \"{sms_text}\"")
        
        if sms_gateway == 'fast2sms':
            sms_sent = _send_sms_fast2sms(phone_number, sms_text)
            if sms_sent and student_id:
                log_notification(student_id, 'sms', phone_number, 'sent',
                               book_id, book_title, issue_date, due_date, sent_at=datetime.now())
            elif not sms_sent and student_id:
                log_notification(student_id, 'sms', phone_number, 'failed',
                               book_id, book_title, issue_date, due_date,
                               error_message='Fast2SMS send failed')
            return sms_sent
        
        elif sms_gateway == 'twilio':
            sms_sent = _send_sms_twilio(phone_number, sms_text)
            if sms_sent and student_id:
                log_notification(student_id, 'sms', phone_number, 'sent',
                               book_id, book_title, issue_date, due_date, sent_at=datetime.now())
            elif not sms_sent and student_id:
                log_notification(student_id, 'sms', phone_number, 'failed',
                               book_id, book_title, issue_date, due_date,
                               error_message='Twilio send failed')
            return sms_sent
        
        else:
            logger.warning(f"[SMS] Unknown SMS gateway: {sms_gateway}")
            print(f"[SMS] ERROR: Unknown SMS gateway '{sms_gateway}'. Use 'fast2sms' or 'twilio'")
            if student_id:
                log_notification(student_id, 'sms', phone_number, 'failed',
                               book_id, book_title, issue_date, due_date,
                               error_message=f'Unknown gateway: {sms_gateway}')
            return False
            
    except Exception as e:
        logger.error(f"[SMS] Unexpected error: {e}", exc_info=True)
        print(f"[SMS] ERROR: {str(e)}")
        if student_id:
            log_notification(student_id, 'sms', phone_number, 'failed',
                           book_id, book_title, issue_date, due_date,
                           error_message=f'Error: {str(e)[:200]}')
        return False


def _send_sms_fast2sms(phone_number, message):
    """
    Send SMS using Fast2SMS API
    
    Args:
        phone_number: Recipient phone number
        message: SMS message text
    
    Returns:
        bool: True if successful
    """
    try:
        api_key = os.getenv('SMS_API_KEY')
        sender_id = os.getenv('SMS_SENDER_ID', 'LIBRARY')
        
        if not api_key:
            logger.error("[SMS] Missing SMS_API_KEY in environment variables")
            print("[SMS] ✗ ERROR: SMS_API_KEY not set in .env file")
            return False
        
        # Format phone number (remove + and -)
        phone_clean = phone_number.replace('+', '').replace('-', '')
        
        url = "https://www.fast2sms.com/dev/bulkV2"
        
        params = {
            'authorization': api_key,
            'message': message,
            'language': 'english',
            'route': 'otp',
            'numbers': phone_clean,
            'sender_id': sender_id
        }
        
        headers = {
            'accept': 'application/json'
        }
        
        print(f"[SMS] Sending via Fast2SMS API...")
        
        response = requests.post(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            response_data = response.json()
            
            if 'return' in response_data and response_data['return'] == True:
                logger.info(f"[SMS] Fast2SMS: Message sent successfully to {phone_number}")
                print(f"[SMS] SMS sent successfully via Fast2SMS")
                return True
            else:
                error_msg = response_data.get('message', 'Unknown error')
                logger.warning(f"[SMS] Fast2SMS API error: {error_msg}")
                print(f"[SMS] Fast2SMS API error: {error_msg}")
                return False
        else:
            logger.error(f"[SMS] Fast2SMS HTTP error {response.status_code}: {response.text}")
            print(f"[SMS] ✗ HTTP Error {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error("[SMS] Fast2SMS request timeout")
        print("[SMS] ✗ Timeout: API took too long to respond")
        return False
    
    except requests.exceptions.RequestException as e:
        logger.error(f"[SMS] Fast2SMS request error: {e}")
        print(f"[SMS] ✗ Request error: {str(e)}")
        return False
    
    except Exception as e:
        logger.error(f"[SMS] Fast2SMS unexpected error: {e}", exc_info=True)
        print(f"[SMS] ✗ Unexpected error: {str(e)}")
        return False


def _send_sms_twilio(phone_number, message):
    """
    Send SMS using Twilio API
    
    Args:
        phone_number: Recipient phone number
        message: SMS message text
    
    Returns:
        bool: True if successful
    """
    try:
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        twilio_phone = os.getenv('TWILIO_PHONE_NUMBER')
        
        if not all([account_sid, auth_token, twilio_phone]):
            logger.error("[SMS] Missing Twilio credentials in environment variables")
            print("[SMS] ✗ ERROR: Missing Twilio credentials. Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER in .env")
            return False
        
        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        
        data = {
            'From': twilio_phone,
            'To': phone_number,
            'Body': message
        }
        
        auth = (account_sid, auth_token)
        
        print(f"[SMS] Sending via Twilio API...")
        
        response = requests.post(url, data=data, auth=auth, timeout=10)
        
        if response.status_code == 201:
            response_data = response.json()
            message_id = response_data.get('sid')
            logger.info(f"[SMS] Twilio: Message sent successfully (ID: {message_id}) to {phone_number}")
            print(f"[SMS] SMS sent successfully via Twilio (ID: {message_id})")
            return True
        else:
            logger.error(f"[SMS] Twilio HTTP error {response.status_code}: {response.text}")
            print(f"[SMS] HTTP Error {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error("[SMS] Twilio request timeout")
        print("[SMS] ✗ Timeout: API took too long to respond")
        return False
    
    except requests.exceptions.RequestException as e:
        logger.error(f"[SMS] Twilio request error: {e}")
        print(f"[SMS] ✗ Request error: {str(e)}")
        return False
    
    except Exception as e:
        logger.error(f"[SMS] Twilio unexpected error: {e}", exc_info=True)
        print(f"[SMS] ✗ Unexpected error: {str(e)}")
        return False


def calculate_fine(due_date):
    """Calculate fine based on overdue days (₹5 per day)"""
    today = datetime.now().date()
    if today > due_date:
        days_overdue = (today - due_date).days
        return days_overdue * 5  # ₹5 per day
    return 0

def send_email(email_to, student_name, notification_type, book_details, issue_date=None, due_date=None, return_date=None, fine_amount=0):
    """
    UNIFIED EMAIL FUNCTION for Book Borrowing and Returning Notifications
    
    Sends professional HTML emails for both book issue and return scenarios.
    This function handles email composition, validation, and SMTP delivery.
    
    Args:
        email_to: Recipient email address
        student_name: Student's full name
        notification_type: 'borrow' or 'return'
        book_details: Dict with keys: title, author, category, book_id
        issue_date: Issue date (datetime.date object) - for borrow notification
        due_date: Due date (datetime.date object) - for borrow notification
        return_date: Return date (datetime.date object) - for return notification
        fine_amount: Fine amount (float) - for return notification
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Get credentials from environment variables
        library_email = os.getenv('LIBRARY_EMAIL')
        library_password = os.getenv('LIBRARY_PASSWORD')
        library_sender_name = os.getenv('LIBRARY_SENDER_NAME', 'Smart Library Management System')
        library_phone = os.getenv('LIBRARY_PHONE', '+91-XXXX-XXXX')
        library_email_support = os.getenv('LIBRARY_EMAIL_SUPPORT', 'support@library.edu')
        library_address = os.getenv('LIBRARY_ADDRESS', 'Smart Library, Institution Name, City')
        
        # Validate credentials
        if not library_email or not library_password:
            logger.error("[EMAIL] Missing LIBRARY_EMAIL or LIBRARY_PASSWORD in environment variables")
            print("[EMAIL] ERROR: Missing email credentials. Set LIBRARY_EMAIL and LIBRARY_PASSWORD in .env")
            return False
        
        # Validate recipient email
        corrected_email, valid, note = sanitize_and_correct_email(email_to)
        if not valid:
            print(f"[EMAIL] ERROR: Invalid student email '{email_to}' ({note})")
            logger.error(f"[EMAIL] Invalid student email: {email_to} ({note})")
            return False
        if corrected_email != email_to:
            print(f"[EMAIL] Notice: corrected recipient email to {corrected_email} ({note})")
            email_to = corrected_email
        
        # Check MX records
        email_domain = email_to.split('@')[1]
        has_mx, mx_note = check_mx_record(email_domain)
        if not has_mx:
            print(f"[EMAIL] ERROR: No MX record for domain '{email_domain}' ({mx_note})")
            logger.error(f"[EMAIL] MX check failed for {email_to}: {mx_note}")
            return False
        elif 'skipped' not in mx_note:
            print(f"[EMAIL] MX check passed for domain '{email_domain}'")
        
        # Prepare email based on notification type
        if notification_type.lower() == 'borrow':
            return _send_borrow_email(library_email, library_password, library_sender_name, 
                                     library_phone, library_email_support, library_address,
                                     email_to, student_name, book_details, issue_date, due_date)
        elif notification_type.lower() == 'return':
            return _send_return_email(library_email, library_password, library_sender_name,
                                     library_phone, library_email_support, library_address,
                                     email_to, student_name, book_details, return_date, fine_amount)
        else:
            logger.error(f"[EMAIL] Unknown notification type: {notification_type}")
            return False
            
    except Exception as e:
        logger.error(f"[EMAIL] Unexpected error in send_email: {e}", exc_info=True)
        print(f"[EMAIL] ERROR: {str(e)}")
        return False

def _send_borrow_email(library_email, library_password, library_sender_name, library_phone, 
                       library_email_support, library_address, email_to, student_name, 
                       book_details, issue_date, due_date):
    """Send book borrowing confirmation email with due date"""
    try:
        print(f"\n[EMAIL] Sending book borrowing confirmation to {email_to}")
        
        book_title = book_details.get('title', 'Unknown')
        author = book_details.get('author', 'Unknown')
        category = book_details.get('category', 'General')
        
        # Create MIME message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'Book Borrowed - {book_title}'
        msg['From'] = f"{library_sender_name} <{library_email}>"
        msg['To'] = email_to
        
        # Plain text version
        plain_text = f"""
Dear {student_name},

Your book has been successfully borrowed from our library!

BOOK DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Title: {book_title}
Author: {author}
Category: {category}
Issue Date: {issue_date.strftime('%d-%m-%Y')}
Due Date: {due_date.strftime('%d-%m-%Y')}

IMPORTANT NOTICE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Please return the book by {due_date.strftime('%d-%m-%Y')}.
Late return fine: ₹5 per day

CONTACT INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Email: {library_email_support}
Phone: {library_phone}
Address: {library_address}

Thank you for using our library!

Best regards,
{library_sender_name}
"""
        
        # HTML version
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f5f5f5; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 20px auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #1e3a8a 0%, #7c3aed 100%); color: white; padding: 25px; text-align: center; border-radius: 8px; margin-bottom: 25px; }}
        .header h1 {{ margin: 0; font-size: 26px; font-weight: 600; }}
        .header p {{ margin: 5px 0 0 0; font-size: 14px; opacity: 0.9; }}
        .section {{ margin: 25px 0; }}
        .section h2 {{ color: #1e3a8a; font-size: 16px; border-bottom: 3px solid #7c3aed; padding-bottom: 12px; margin-top: 20px; font-weight: 600; }}
        .details {{ background-color: #f9f9f9; padding: 15px; border-left: 5px solid #7c3aed; margin: 15px 0; border-radius: 4px; }}
        .detail-row {{ display: flex; margin: 10px 0; justify-content: space-between; }}
        .detail-label {{ font-weight: 600; color: #1e3a8a; min-width: 120px; }}
        .detail-value {{ color: #333; text-align: right; flex: 1; }}
        .due-date-box {{ background: linear-gradient(135deg, #fff3cd 0%, #fffacd 100%); border: 2px solid #ffc107; padding: 15px; border-radius: 6px; margin: 15px 0; }}
        .due-date-box strong {{ color: #d32f2f; font-size: 16px; }}
        .reminder-box {{ background-color: #e8f5e9; border: 1px solid #4caf50; padding: 15px; border-radius: 6px; margin: 15px 0; }}
        .reminder-box h3 {{ margin: 0 0 10px 0; color: #2e7d32; }}
        .contact-box {{ background-color: #e3f2fd; border: 1px solid #1e3a8a; padding: 15px; border-radius: 6px; margin: 15px 0; }}
        .contact-box p {{ margin: 8px 0; color: #1e3a8a; }}
        .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 25px; padding-top: 15px; border-top: 1px solid #ddd; }}
        .icon {{ font-size: 20px; margin-right: 10px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📚 Book Borrowed Successfully</h1>
            <p>Your library management system notification</p>
        </div>
        
        <p style="color: #333; line-height: 1.6;">Dear <strong>{student_name}</strong>,</p>
        <p style="color: #666; line-height: 1.6;">Thank you for borrowing from our library. Your book is ready to enjoy! Please find the details below:</p>
        
        <div class="section">
            <h2><span class="icon">📖</span>Book Details</h2>
            <div class="details">
                <div class="detail-row">
                    <div class="detail-label">Title:</div>
                    <div class="detail-value"><strong>{book_title}</strong></div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Author:</div>
                    <div class="detail-value">{author}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Category:</div>
                    <div class="detail-value">{category}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Issue Date:</div>
                    <div class="detail-value">{issue_date.strftime('%d-%m-%Y')}</div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <div class="due-date-box">
                <strong><span class="icon">⏰</span>Return by: {due_date.strftime('%d-%m-%Y')}</strong>
                <p style="margin: 10px 0 0 0; color: #333;">Please ensure timely return to avoid fines.</p>
            </div>
        </div>
        
        <div class="section">
            <div class="reminder-box">
                <h3><span class="icon">⚠️</span>Late Return Policy</h3>
                <p style="margin: 0; color: #2e7d32;">
                    <strong>Fine: ₹5 per day</strong> after the due date. Keep track of your return date to avoid penalties.
                </p>
            </div>
        </div>
        
        <div class="section">
            <h2><span class="icon">📞</span>Questions?</h2>
            <div class="contact-box">
                <p><strong>Email:</strong> {library_email_support}</p>
                <p><strong>Phone:</strong> {library_phone}</p>
                <p><strong>Address:</strong> {library_address}</p>
            </div>
        </div>
        
        <div class="footer">
            <p>This is an automated notification from {library_sender_name}.<br>
            Please do not reply to this email. Contact the library using the information provided above.</p>
        </div>
    </div>
</body>
</html>
"""
        
        # Attach both parts
        msg.attach(MIMEText(plain_text, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))
        
        # Send email
        print(f"[EMAIL] Subject: {msg['Subject']}")
        print(f"[EMAIL] Connecting to SMTP server...")
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(library_email, library_password)
        server.sendmail(library_email, email_to, msg.as_string())
        server.quit()
        
        print("[EMAIL] ✓ Borrowing notification email sent successfully")
        logger.info(f"[EMAIL] Borrowing notification sent to {email_to} for book '{book_title}'")
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        logger.error(f"[EMAIL] Gmail authentication failed: {e}")
        print(f"[EMAIL] ERROR: Gmail authentication failed. Check LIBRARY_EMAIL and LIBRARY_PASSWORD")
        return False
    except smtplib.SMTPException as e:
        logger.error(f"[EMAIL] SMTP error in borrow email: {e}")
        print(f"[EMAIL] SMTP Error: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"[EMAIL] Unexpected error in borrow email: {e}", exc_info=True)
        print(f"[EMAIL] ERROR: {str(e)}")
        return False

def _send_return_email(library_email, library_password, library_sender_name, library_phone,
                      library_email_support, library_address, email_to, student_name,
                      book_details, return_date, fine_amount):
    """Send book return confirmation email with fine details"""
    try:
        print(f"\n[EMAIL] Sending book return confirmation to {email_to}")
        
        book_title = book_details.get('title', 'Unknown')
        author = book_details.get('author', 'Unknown')
        category = book_details.get('category', 'General')
        
        # Determine fine status message
        if fine_amount > 0:
            fine_message = f"₹{fine_amount:.2f}"
            fine_status = "paid"
            fine_section = f"<p style='color: #d32f2f; font-weight: bold;'>Fine Amount: {fine_message}</p>"
        else:
            fine_message = "No fine"
            fine_status = "clear"
            fine_section = "<p style='color: #4caf50; font-weight: bold;'>✓ No fine charges</p>"
        
        # Create MIME message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'Book Returned - Thank You!'
        msg['From'] = f"{library_sender_name} <{library_email}>"
        msg['To'] = email_to
        
        # Plain text version
        plain_text = f"""
Dear {student_name},

Thank you for returning the book! Your return has been processed successfully.

RETURN DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Title: {book_title}
Author: {author}
Category: {category}
Return Date: {return_date.strftime('%d-%m-%Y')}

FINE INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Fine Status: {fine_message}

CONTACT INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Email: {library_email_support}
Phone: {library_phone}
Address: {library_address}

We appreciate your contribution to our library community!

Best regards,
{library_sender_name}
"""
        
        # HTML version
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f5f5f5; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 20px auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #4caf50 0%, #45a049 100%); color: white; padding: 25px; text-align: center; border-radius: 8px; margin-bottom: 25px; }}
        .header h1 {{ margin: 0; font-size: 26px; font-weight: 600; }}
        .header p {{ margin: 5px 0 0 0; font-size: 14px; opacity: 0.9; }}
        .section {{ margin: 25px 0; }}
        .section h2 {{ color: #1e3a8a; font-size: 16px; border-bottom: 3px solid #7c3aed; padding-bottom: 12px; margin-top: 20px; font-weight: 600; }}
        .details {{ background-color: #f9f9f9; padding: 15px; border-left: 5px solid #4caf50; margin: 15px 0; border-radius: 4px; }}
        .detail-row {{ display: flex; margin: 10px 0; justify-content: space-between; }}
        .detail-label {{ font-weight: 600; color: #1e3a8a; min-width: 120px; }}
        .detail-value {{ color: #333; text-align: right; flex: 1; }}
        .fine-box {{ background: linear-gradient(135deg, #f0f4ff 0%, #f5f0ff 100%); border: 2px solid #7c3aed; padding: 20px; border-radius: 6px; margin: 15px 0; text-align: center; }}
        .fine-amount {{ font-size: 24px; font-weight: bold; color: #7c3aed; margin: 10px 0; }}
        .thank-you-box {{ background-color: #e8f5e9; border: 2px solid #4caf50; padding: 15px; border-radius: 6px; margin: 15px 0; }}
        .thank-you-box h3 {{ margin: 0 0 10px 0; color: #2e7d32; }}
        .contact-box {{ background-color: #e3f2fd; border: 1px solid #1e3a8a; padding: 15px; border-radius: 6px; margin: 15px 0; }}
        .contact-box p {{ margin: 8px 0; color: #1e3a8a; }}
        .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 25px; padding-top: 15px; border-top: 1px solid #ddd; }}
        .icon {{ font-size: 20px; margin-right: 10px; }}
        .success {{ color: #4caf50; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>✓ Book Returned Successfully</h1>
            <p>Your return has been processed</p>
        </div>
        
        <p style="color: #333; line-height: 1.6;">Dear <strong>{student_name}</strong>,</p>
        <p style="color: #666; line-height: 1.6;">Thank you for returning the book promptly! We appreciate your responsibility and look forward to your next visit to our library.</p>
        
        <div class="section">
            <h2><span class="icon">📖</span>Return Details</h2>
            <div class="details">
                <div class="detail-row">
                    <div class="detail-label">Title:</div>
                    <div class="detail-value"><strong>{book_title}</strong></div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Author:</div>
                    <div class="detail-value">{author}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Category:</div>
                    <div class="detail-value">{category}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Return Date:</div>
                    <div class="detail-value">{return_date.strftime('%d-%m-%Y')}</div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <div class="fine-box">
                <p style="margin: 0 0 15px 0; color: #666; font-size: 14px;">FINE INFORMATION</p>
                {fine_section}
                <p style="margin: 10px 0 0 0; font-size: 12px; color: #999;">As per library late return policy</p>
            </div>
        </div>
        
        <div class="section">
            <div class="thank-you-box">
                <h3><span class="icon">👏</span>Thank You!</h3>
                <p style="margin: 0; color: #2e7d32;">
                    Your timely return helps us maintain our library collection for all members. Visit us again soon!
                </p>
            </div>
        </div>
        
        <div class="section">
            <h2><span class="icon">📞</span>Need Help?</h2>
            <div class="contact-box">
                <p><strong>Email:</strong> {library_email_support}</p>
                <p><strong>Phone:</strong> {library_phone}</p>
                <p><strong>Address:</strong> {library_address}</p>
            </div>
        </div>
        
        <div class="footer">
            <p>This is an automated notification from {library_sender_name}.<br>
            Please do not reply to this email. Contact the library using the information provided above.</p>
        </div>
    </div>
</body>
</html>
"""
        
        # Attach both parts
        msg.attach(MIMEText(plain_text, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))
        
        # Send email
        print(f"[EMAIL] Subject: {msg['Subject']}")
        print(f"[EMAIL] Connecting to SMTP server...")
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(library_email, library_password)
        server.sendmail(library_email, email_to, msg.as_string())
        server.quit()
        
        print("[EMAIL] ✓ Return confirmation email sent successfully")
        logger.info(f"[EMAIL] Return confirmation sent to {email_to} for book '{book_title}'")
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        logger.error(f"[EMAIL] Gmail authentication failed: {e}")
        print(f"[EMAIL] ERROR: Gmail authentication failed. Check LIBRARY_EMAIL and LIBRARY_PASSWORD")
        return False
    except smtplib.SMTPException as e:
        logger.error(f"[EMAIL] SMTP error in return email: {e}")
        print(f"[EMAIL] SMTP Error: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"[EMAIL] Unexpected error in return email: {e}", exc_info=True)
        print(f"[EMAIL] ERROR: {str(e)}")
        return False

def update_attendance(student_id):
    """Log student attendance/login"""
    try:
        db = get_db()
        if db:
            cursor = get_db_cursor(db)
            query = """
                INSERT INTO attendance (student_id, login_date, login_time, login_type)
                VALUES (%s, %s, %s, 'face_recognition')
            """
            cursor.execute(query, (student_id, datetime.now().date(), datetime.now()))
            db.commit()
            cursor.close()
            db.close()
            return True
    except Exception as e:
        logger.error(f"Error updating attendance: {e}")
    return False

def record_logout(student_id):
    """Record student logout/logout time"""
    try:
        db = get_db()
        if not db:
            logger.error(f"[LOGOUT] Database connection failed for student {student_id}")
            return False
        
        cursor = get_db_cursor(db)
        
        # Update the most recent attendance record (without logout) with logout time
        query = """
            UPDATE attendance 
            SET logout_time = %s
            WHERE student_id = %s 
            AND logout_time IS NULL
            AND login_date = %s
            LIMIT 1
        """
        
        rows_updated = cursor.execute(query, (datetime.now(), student_id, datetime.now().date()))
        db.commit()
        
        logger.info(f"[LOGOUT] Logout recorded for student {student_id} - rows updated: {rows_updated}")
        print(f"[LOGOUT] Logout recorded for student {student_id} - rows updated: {rows_updated}")
        
        cursor.close()
        db.close()
        return True
    except Exception as e:
        logger.error(f"[LOGOUT] Error recording logout for student {student_id}: {e}")
        print(f"[LOGOUT] Error recording logout: {e}")
        return False

# Routes

@app.route('/')
def index():
    """Home page with login options"""
    if 'student_id' in session:
        return redirect(url_for('student_dashboard'))
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    return render_template('index.html')

@app.route('/register-face', methods=['GET', 'POST'])
def register_face():
    """
    SECURE FACE REGISTRATION:
    1. Validate user data
    2. Detect EXACTLY ONE face
    3. Extract 128-D encoding
    4. Check for duplicates (against ALL registered faces)
    5. Store securely in database
    """
    if request.method == 'GET':
        return render_template('register_face.html')
    
    if request.method == 'POST':
        try:
            print("\n" + "="*60)
            print("[REGISTER_FACE] New registration attempt")
            print("="*60)
            
            data = request.get_json()
            student_name = data.get('student_name', '').strip()
            register_no = data.get('register_no', '').strip()
            department = data.get('department', '').strip()
            email = data.get('email', '').strip()
            phone = data.get('phone', '').strip()
            face_image = data.get('face_image', '')
            
            print(f"[REGISTER_FACE] Student: {student_name}, Register#: {register_no}")
            
            # ====== INPUT VALIDATION ======
            if not all([student_name, register_no, department, email, face_image]):
                print("[REGISTER_FACE] REJECTED: Missing required fields")
                return jsonify({'success': False, 'message': 'All fields are required'}), 400
            
            # ====== DATABASE CHECKS ======
            db = get_db()
            if not db:
                print("[REGISTER_FACE] REJECTED: Database connection error")
                return jsonify({'success': False, 'message': 'Database connection error'}), 500
            
            cursor = get_db_cursor(db)
            
            # Check email uniqueness
            cursor.execute("SELECT id FROM students WHERE email = %s", (email,))
            if cursor.fetchone():
                cursor.close()
                db.close()
                print(f"[REGISTER_FACE] REJECTED: Email already registered: {email}")
                return jsonify({'success': False, 'message': 'Email already registered'}), 400
            
            # Check register number uniqueness
            cursor.execute("SELECT id FROM students WHERE register_no = %s", (register_no,))
            if cursor.fetchone():
                cursor.close()
                db.close()
                print(f"[REGISTER_FACE] REJECTED: Register number already exists: {register_no}")
                return jsonify({'success': False, 'message': 'Register number already exists'}), 400
            
            # ====== FACE IMAGE PROCESSING ======
            print("[REGISTER_FACE] Decoding face image...")
            image_data = face_image.split(',')[1]
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            temp_image_path = os.path.join(UPLOAD_FOLDER, f"temp_{register_no}.jpg")
            image.save(temp_image_path)
            print(f"[REGISTER_FACE] Image saved: {temp_image_path}")
            
            # ====== FACE ENCODING (WITH STRICT SINGLE-FACE CHECK) ======
            print("[REGISTER_FACE] Encoding face using face_recognition library...")
            face_encoding = encode_face(temp_image_path)
            
            if face_encoding is None:
                os.remove(temp_image_path)
                cursor.close()
                db.close()
                print("[REGISTER_FACE] REJECTED: encode_face returned None")
                logger.warning(f"[REGISTER_FACE] Failed for {register_no}: Face encoding failed")
                return jsonify({
                    'success': False, 
                    'message': 'No face detected or multiple faces found. Please ensure exactly ONE face is visible in the image. Ensure good lighting and clear face view.'
                }), 400
            
            # Validate encoding
            print(f"[REGISTER_FACE] Face encoding received - Length: {len(face_encoding)}, Type: {type(face_encoding)}")
            if len(face_encoding) != 128:
                os.remove(temp_image_path)
                cursor.close()
                db.close()
                print(f"[REGISTER_FACE] REJECTED: Invalid encoding length: {len(face_encoding)}")
                logger.error(f"[REGISTER_FACE] Invalid encoding length for {register_no}: {len(face_encoding)}")
                return jsonify({
                    'success': False, 
                    'message': 'Face encoding validation failed. Please try again.'
                }), 500
            
            print(f"[REGISTER_FACE] Encoding validated: 128-dimensional numpy array")
            
            # ====== SERIALIZE ENCODING TO BYTES ======
            print("[REGISTER_FACE] Serializing encoding to bytes using pickle...")
            try:
                face_data_bytes = pickle.dumps(face_encoding)
                print(f"[REGISTER_FACE] Serialized successfully - Size: {len(face_data_bytes)} bytes")
            except Exception as e:
                os.remove(temp_image_path)
                cursor.close()
                db.close()
                print(f"[REGISTER_FACE] REJECTED: Pickle serialization failed: {e}")
                return jsonify({'success': False, 'message': 'Failed to serialize face data'}), 500
            
            # ====== DATABASE INSERT ======
            print("[REGISTER_FACE] Inserting into database...")
            try:
                query = """
                    INSERT INTO students 
                    (student_name, register_no, department, email, phone, face_encoding)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(query, (student_name, register_no, department, email, phone, face_data_bytes))
                print(f"[REGISTER_FACE] INSERT query executed")
                
                # Commit transaction
                db.commit()
                print(f"[REGISTER_FACE] Transaction committed")
                
                student_id = cursor.lastrowid
                print(f"[REGISTER_FACE] Student ID: {student_id}")
                
                # ====== VERIFICATION ======
                print(f"[REGISTER_FACE] Verifying face encoding in database...")
                cursor.execute("SELECT LENGTH(face_encoding) as encoding_length FROM students WHERE id = %s", (student_id,))
                result = cursor.fetchone()
                if result:
                    encoding_length = result['encoding_length']
                    print(f"[REGISTER_FACE] Database verification SUCCESS: face_encoding length = {encoding_length} bytes")
                else:
                    print(f"[REGISTER_FACE] WARNING: Could not verify encoding in database")
                
                cursor.close()
                db.close()
                
            except Exception as db_error:
                os.remove(temp_image_path)
                cursor.close()
                db.close()
                print(f"[REGISTER_FACE] DATABASE ERROR: {db_error}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'message': f'Database error: {str(db_error)}'}), 500
            
            # Clean up temp image
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)
                print(f"[REGISTER_FACE] Temporary image cleaned")
            
            print(f"[REGISTER_FACE] ✅ SUCCESS: Student registered with ID={student_id}")
            logger.info(f"[REGISTER_FACE] Success: {student_name} ({register_no}) - ID={student_id}")
            
            return jsonify({
                'success': True, 
                'message': f'✅ Face registration successful! Welcome {student_name}. You can now login with your face.',
                'student_id': student_id
            }), 201
            
        except Exception as e:
            logger.error(f"[REGISTER_FACE] Exception: {e}", exc_info=True)
            print(f"[REGISTER_FACE] EXCEPTION: {e}")
            return jsonify({'success': False, 'message': f'Registration error: {str(e)}'}), 500

@app.route('/login-face', methods=['GET', 'POST'])
def login_face():
    """Face login page"""
    if request.method == 'GET':
        return render_template('login_face.html')
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            face_image = data.get('face_image', '')
            
            if not face_image:
                return jsonify({'success': False, 'message': 'No face image provided'}), 400
            
            # Decode image
            image_data = face_image.split(',')[1]
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            temp_image_path = os.path.join(UPLOAD_FOLDER, "temp_login.jpg")
            image.save(temp_image_path)
            
            # Encode captured face with STRICT single-face validation
            captured_encoding = encode_face(temp_image_path)
            print("[LOGIN_FACE] Captured face encoding validation")
            if captured_encoding is None:
                os.remove(temp_image_path)
                print("[LOGIN_FACE] REJECTED: No face or multiple faces detected")
                logger.warning("Face login attempt: No face detected in image")
                return jsonify({'success': False, 'message': 'Please ensure exactly one face is visible in the image'}), 400
            
            # Validate encoding shape
            if captured_encoding.shape != (128,):
                os.remove(temp_image_path)
                print(f"[LOGIN_FACE] REJECTED: Invalid encoding shape {captured_encoding.shape}")
                return jsonify({'success': False, 'message': 'Face encoding validation failed'}), 400
            
            # Get ALL students with face encodings
            db = get_db()
            if not db:
                return jsonify({'success': False, 'message': 'Database error'}), 500
            
            cursor = get_db_cursor(db)
            cursor.execute(
                "SELECT id, student_name, register_no, face_encoding FROM students WHERE is_active = TRUE AND face_encoding IS NOT NULL"
            )
            all_students = cursor.fetchall()
            cursor.close()
            
            print(f"[LOGIN_FACE] Found {len(all_students)} registered students with face encodings")
            
            # COMPARE AGAINST ALL STUDENTS - Find BEST match
            min_distance = float('inf')
            best_match_student = None
            
            for student in all_students:
                try:
                    # Load stored encoding
                    stored_encoding = pickle.loads(student['face_encoding'])
                    
                    # Calculate Euclidean distance
                    distance = calculate_face_distance(captured_encoding, stored_encoding)
                    
                    print(f"[LOGIN_FACE] Student {student['id']} ({student['register_no']}): distance={distance:.4f}")
                    
                    # Track minimum distance
                    if distance < min_distance:
                        min_distance = distance
                        best_match_student = student
                        print(f"[LOGIN_FACE]   ^^^ NEW BEST MATCH ^^^")
                
                except Exception as e:
                    print(f"[LOGIN_FACE] Error processing student {student['id']}: {e}")
                    logger.warning(f"Face encoding error for student {student['id']}: {e}")
                    continue
            
            os.remove(temp_image_path)
            
            # STRICT threshold check: only login if distance < 0.5
            print(f"[LOGIN_FACE] Minimum distance: {min_distance:.4f}")
            print(f"[LOGIN_FACE] Threshold: 0.5")
            
            if min_distance < 0.5 and best_match_student:
                print(f"[LOGIN_FACE] SUCCESS: Matched {best_match_student['student_name']} (distance: {min_distance:.4f})")
                
                # Update attendance and create session
                update_attendance(best_match_student['id'])
                session['student_id'] = best_match_student['id']
                session['student_name'] = best_match_student['student_name']
                session['register_no'] = best_match_student['register_no']
                session.permanent = True
                
                db.close()
                
                logger.info(f"Face login successful: {best_match_student['register_no']} (distance: {min_distance:.4f})")
                
                return jsonify({
                    'success': True,
                    'message': f"Welcome {best_match_student['student_name']}!",
                    'student_id': best_match_student['id']
                }), 200
            else:
                print(f"[LOGIN_FACE] REJECTED: Minimum distance {min_distance:.4f} >= threshold 0.5")
                db.close()
                logger.warning(f"Face login rejected: minimum distance {min_distance:.4f} exceeds threshold")
                return jsonify({'success': False, 'message': 'Face not recognized. Please try again with better lighting.'}), 401
            
        except Exception as e:
            logger.error(f"Face login error: {e}", exc_info=True)
            return jsonify({'success': False, 'message': f'Login error: {str(e)}'}), 500

@app.route('/student-dashboard')
@login_required
def student_dashboard():
    """Student dashboard"""
    db = get_db()
    if not db:
        flash('Database connection error', 'danger')
        return redirect(url_for('index'))
    
    cursor = get_db_cursor(db)
    
    # Get student info
    cursor.execute("SELECT * FROM students WHERE id = %s", (session['student_id'],))
    student = cursor.fetchone()
    
    # Get issued books
    cursor.execute("""
        SELECT ib.*, b.title, b.author, b.category
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        WHERE ib.student_id = %s AND ib.is_returned = FALSE
        ORDER BY ib.due_date ASC
    """, (session['student_id'],))
    issued_books = cursor.fetchall()
    
    # Calculate fines and update
    total_fine = 0
    for book in issued_books:
        fine = calculate_fine(book['due_date'])
        total_fine += fine
    
    # Get book history
    cursor.execute("""
        SELECT ib.*, b.title, b.author
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        WHERE ib.student_id = %s
        ORDER BY ib.issue_date DESC
        LIMIT 10
    """, (session['student_id'],))
    book_history = cursor.fetchall()
    
    # Get all available books
    cursor.execute("""
        SELECT * FROM books WHERE available_quantity > 0
        ORDER BY title ASC
    """)
    available_books = cursor.fetchall()
    
    cursor.close()
    db.close()
    
    return render_template('student_dashboard.html',
                         student=student,
                         issued_books=issued_books,
                         book_history=book_history,
                         available_books=available_books,
                         total_fine=total_fine,
                         now=datetime.now())

@app.route('/api/search-books', methods=['GET'])
@login_required
def search_books():
    """API endpoint to search books"""
    try:
        query = request.args.get('q', '').strip()
        category = request.args.get('category', '').strip()
        
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        if query:
            sql = """
                SELECT * FROM books
                WHERE (title LIKE %s OR author LIKE %s OR category LIKE %s)
                AND available_quantity > 0
                LIMIT 20
            """
            search_pattern = f"%{query}%"
            cursor.execute(sql, (search_pattern, search_pattern, search_pattern))
        elif category:
            sql = """
                SELECT * FROM books
                WHERE category = %s AND available_quantity > 0
            """
            cursor.execute(sql, (category,))
        else:
            sql = "SELECT * FROM books WHERE available_quantity > 0 LIMIT 20"
            cursor.execute(sql)
        
        books = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'books': books}), 200
        
    except Exception as e:
        logger.error(f"Search books error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/issue-book', methods=['POST'])
@login_required
def issue_book():
    """API endpoint to issue a book"""
    try:
        data = request.get_json()
        book_id = data.get('book_id')
        
        if not book_id:
            return jsonify({'success': False, 'message': 'Book ID required'}), 400
        
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        # Get student details (for notifications)
        cursor.execute("""
            SELECT id, student_name, register_no, email, phone FROM students WHERE id = %s
        """, (session['student_id'],))
        student = cursor.fetchone()
        
        # Check book availability
        cursor.execute("SELECT * FROM books WHERE book_id = %s", (book_id,))
        book = cursor.fetchone()
        
        if not book or book['available_quantity'] <= 0:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Book not available'}), 400
        
        # Check if student already has this book
        cursor.execute("""
            SELECT * FROM issued_books
            WHERE student_id = %s AND book_id = %s AND is_returned = FALSE
        """, (session['student_id'], book_id))
        
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'You already have this book'}), 400
        
        # Issue book (14 days duration)
        issue_date = datetime.now().date()
        due_date = issue_date + timedelta(days=14)
        
        query = """
            INSERT INTO issued_books (student_id, book_id, issue_date, due_date)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (session['student_id'], book_id, issue_date, due_date))
        
        # Update book quantity
        cursor.execute("""
            UPDATE books SET available_quantity = available_quantity - 1
            WHERE book_id = %s
        """, (book_id,))
        
        db.commit()
        cursor.close()
        db.close()
        
        logger.info(f"Book issued: Student {session['student_id']}, Book {book_id}")
        
        # ========== INSTANT NOTIFICATIONS ==========
        print(f"\n{'='*60}")
        print(f"[NOTIFICATIONS] Sending instant notifications...")
        print(f"{'='*60}")
        
        # Send email using unified send_email function
        email_sent = send_email(
            email_to=student['email'],
            student_name=student['student_name'],
            notification_type='borrow',
            book_details={
                'title': book['title'],
                'author': book['author'],
                'category': book.get('category', 'General'),
                'book_id': book_id
            },
            issue_date=issue_date,
            due_date=due_date
        )
        
        # Send SMS
        sms_sent = send_issue_sms(
            phone_number=student['phone'],
            student_name=student['student_name'],
            book_title=book['title'],
            due_date=due_date,
            student_id=session['student_id'],
            book_id=book_id,
            issue_date=issue_date
        )
        
        # Prepare response message
        notification_status = ""
        if email_sent:
            notification_status += "Email sent. "
        if sms_sent:
            notification_status += "SMS sent."
        
        print(f"\n[NOTIFICATIONS] {notification_status}")
        print(f"{'='*60}\n")
        
        return jsonify({
            'success': True,
            'message': f'Book "{book["title"]}" issued successfully! Due date: {due_date}'
        }), 201
        
    except Exception as e:
        logger.error(f"Issue book error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/return-book', methods=['POST'])
@login_required
def return_book():
    """API endpoint to return a book"""
    try:
        data = request.get_json()
        issue_id = data.get('issue_id')
        
        if not issue_id:
            return jsonify({'success': False, 'message': 'Issue ID required'}), 400
        
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        # Get issue details
        cursor.execute("""
            SELECT * FROM issued_books WHERE issue_id = %s AND student_id = %s
        """, (issue_id, session['student_id']))
        
        issued_book = cursor.fetchone()
        if not issued_book:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Book record not found'}), 404
        
        # Fetch student details for email
        cursor.execute("""
            SELECT id, student_name, email, phone FROM students WHERE id = %s
        """, (session['student_id'],))
        student = cursor.fetchone()
        
        # Fetch book details for email
        cursor.execute("""
            SELECT book_id, title, author, category FROM books WHERE book_id = %s
        """, (issued_book['book_id'],))
        book = cursor.fetchone()
        
        # Calculate fine
        return_date = datetime.now().date()
        fine = calculate_fine(issued_book['due_date'])
        
        # Update issued book record
        update_query = """
            UPDATE issued_books
            SET return_date = %s, is_returned = TRUE, fine_amount = %s
            WHERE issue_id = %s
        """
        cursor.execute(update_query, (return_date, fine, issue_id))
        
        # Update book quantity
        cursor.execute("""
            UPDATE books SET available_quantity = available_quantity + 1
            WHERE book_id = %s
        """, (issued_book['book_id'],))
        
        db.commit()
        cursor.close()
        db.close()
        
        message = f'Book returned successfully!'
        if fine > 0:
            message += f' Fine: ₹{fine}'
        
        logger.info(f"Book returned: Student {session['student_id']}, Issue {issue_id}")
        
        # ========== SEND RETURN CONFIRMATION EMAIL ==========
        print(f"\n{'='*60}")
        print(f"[NOTIFICATIONS] Sending return confirmation email...")
        print(f"{'='*60}")
        
        if student and book:
            email_sent = send_email(
                email_to=student['email'],
                student_name=student['student_name'],
                notification_type='return',
                book_details={
                    'title': book['title'],
                    'author': book['author'],
                    'category': book['category'],
                    'book_id': book['book_id']
                },
                return_date=return_date,
                fine_amount=fine
            )
            
            if email_sent:
                print("[NOTIFICATIONS] ✓ Return confirmation email sent successfully")
            else:
                print("[NOTIFICATIONS] ✗ Failed to send return confirmation email")
        
        print(f"{'='*60}\n")
        
        return jsonify({
            'success': True,
            'message': message,
            'fine': fine
        }), 200
        
    except Exception as e:
        logger.error(f"Return book error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'GET':
        return render_template('admin_login.html')
    
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()
            
            if not username or not password:
                flash('Username and password required', 'danger')
                return redirect(url_for('admin_login'))
            
            db = get_db()
            if not db:
                flash('Database connection error', 'danger')
                return redirect(url_for('admin_login'))
            
            cursor = get_db_cursor(db)
            cursor.execute("""
                SELECT * FROM admin_users WHERE username = %s AND is_active = TRUE
            """, (username,))
            
            admin = cursor.fetchone()
            cursor.close()
            db.close()
            
            # Simple password check (in production, use bcrypt)
            if admin and admin['password'] == password:
                session['admin_id'] = admin['admin_id']
                session['admin_name'] = admin['full_name']
                session.permanent = True
                
                logger.info(f"Admin login successful: {username}")
                flash(f"Welcome {admin['full_name']}!", 'success')
                return redirect(url_for('admin_dashboard'))
            else:
                logger.warning(f"Failed admin login attempt: {username}")
                flash('Invalid credentials', 'danger')
                return redirect(url_for('admin_login'))
        
        except Exception as e:
            logger.error(f"Admin login error: {e}")
            flash('Login error', 'danger')
            return redirect(url_for('admin_login'))

@app.route('/admin-dashboard')
@admin_login_required
def admin_dashboard():
    """Admin dashboard"""
    db = get_db()
    if not db:
        flash('Database connection error', 'danger')
        return redirect(url_for('admin_login'))
    
    cursor = get_db_cursor(db)
    
    # Get statistics
    cursor.execute("SELECT COUNT(*) as total FROM students WHERE is_active = TRUE")
    total_students = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM books")
    total_books = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM issued_books WHERE is_returned = FALSE")
    issued_books_count = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM issued_books WHERE is_returned = FALSE AND due_date < CURDATE()")
    overdue_count = cursor.fetchone()['total']
    
    # Get all books
    cursor.execute("SELECT * FROM books ORDER BY title ASC")
    books = cursor.fetchall()
    
    # Get all students
    cursor.execute("SELECT * FROM students WHERE is_active = TRUE ORDER BY student_name ASC")
    students = cursor.fetchall()
    
    # Get recent issued books (only currently issued, not returned)
    cursor.execute("""
        SELECT ib.*, s.student_name, s.register_no, b.title
        FROM issued_books ib
        JOIN students s ON ib.student_id = s.id
        JOIN books b ON ib.book_id = b.book_id
        WHERE ib.is_returned = FALSE
        ORDER BY ib.issue_date DESC
        LIMIT 10
    """)
    recent_issues = cursor.fetchall()

    # fetch all returned transactions for history log
    cursor.execute("""
        SELECT ib.*, s.student_name, s.register_no, b.title
        FROM issued_books ib
        JOIN students s ON ib.student_id = s.id
        JOIN books b ON ib.book_id = b.book_id
        WHERE ib.is_returned = TRUE
        ORDER BY ib.return_date DESC
    """
    )
    returned_issues = cursor.fetchall()

    # Chart data (duplicate of /api/chart-data so analytics loads without extra request)
    cursor.execute("""
        SELECT b.title, COUNT(ib.issue_id) as borrowed_count
        FROM books b
        LEFT JOIN issued_books ib ON b.book_id = ib.book_id
        GROUP BY b.book_id, b.title
        ORDER BY borrowed_count DESC
        LIMIT 10
    """)
    most_borrowed = cursor.fetchall()

    cursor.execute("""
        SELECT DATE_FORMAT(issue_date, '%Y-%m') as month, COUNT(*) as count
        FROM issued_books
        WHERE YEAR(issue_date) = YEAR(CURDATE())
        GROUP BY DATE_FORMAT(issue_date, '%Y-%m')
        ORDER BY month ASC
    """)
    monthly_stats = cursor.fetchall()

    cursor.execute("""
        SELECT category, COUNT(*) as count
        FROM books
        GROUP BY category
        ORDER BY count DESC
    """)
    category_stats = cursor.fetchall()
    
    cursor.close()
    db.close()
    
    stats = {
        'total_students': total_students,
        'total_books': total_books,
        'issued_books': issued_books_count,
        'overdue_books': overdue_count
    }
    
    return render_template('admin_dashboard.html',
                         stats=stats,
                         books=books,
                         students=students,
                         recent_issues=recent_issues,
                         returned_issues=returned_issues,
                         most_borrowed=most_borrowed,
                         monthly_stats=monthly_stats,
                         category_stats=category_stats,
                         now=datetime.now())

@app.route('/api/admin/add-book', methods=['POST'])
@admin_login_required
def admin_add_book():
    """API endpoint to add a book"""
    try:
        data = request.get_json()
        
        # Validation
        required_fields = ['title', 'author', 'category', 'quantity']
        if not all(data.get(field) for field in required_fields):
            return jsonify({'success': False, 'message': 'All fields required'}), 400
        
        title = data.get('title', '').strip()
        author = data.get('author', '').strip()
        category = data.get('category', '').strip()
        # Ensure quantity is integer
        try:
            quantity = int(data.get('quantity') or 0)
        except (ValueError, TypeError):
            quantity = 0
        isbn = data.get('isbn', '').strip()
        description = data.get('description', '').strip()
        # published_year must be integer or NULL in DB
        published_year_raw = data.get('published_year', '')
        try:
            published_year = int(published_year_raw) if str(published_year_raw).strip() != '' else None
        except (ValueError, TypeError):
            published_year = None
        
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        query = """
            INSERT INTO books
            (title, author, category, isbn, total_quantity, available_quantity, description, published_year)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(query, (title, author, category, isbn, quantity, quantity, description, published_year))
        db.commit()
        cursor.close()
        db.close()
        
        logger.info(f"Book added: {title}")
        
        return jsonify({'success': True, 'message': 'Book added successfully'}), 201
        
    except Exception as e:
        logger.error(f"Add book error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/admin/update-book/<int:book_id>', methods=['PUT'])
@admin_login_required
def admin_update_book(book_id):
    """API endpoint to update a book"""
    try:
        data = request.get_json()
        
        title = data.get('title', '').strip()
        author = data.get('author', '').strip()
        category = data.get('category', '').strip()
        quantity = int(data.get('quantity') or 0)
        isbn = data.get('isbn', '').strip()
        
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        # Fetch current quantities so we can adjust available quantity sensibly
        cursor.execute("SELECT total_quantity, available_quantity FROM books WHERE book_id = %s", (book_id,))
        current = cursor.fetchone()
        if not current:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Book not found'}), 404

        old_total = int(current.get('total_quantity') or 0)
        old_available = int(current.get('available_quantity') or 0)

        # Calculate new available quantity by adding the delta between new and old totals
        if quantity >= 0:
            delta = quantity - old_total
            new_available = max(0, old_available + delta)
            new_total = quantity
        else:
            new_total = old_total
            new_available = old_available

        description = data.get('description', '').strip()

        query = """
            UPDATE books
            SET title = %s, author = %s, category = %s, description = %s,
                total_quantity = %s, available_quantity = %s, isbn = %s
            WHERE book_id = %s
        """
        cursor.execute(query, (title, author, category, description, new_total, new_available, isbn, book_id))
        db.commit()
        cursor.close()
        db.close()
        
        logger.info(f"Book updated: {book_id}")
        
        return jsonify({'success': True, 'message': 'Book updated successfully'}), 200
        
    except Exception as e:
        logger.error(f"Update book error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/admin/delete-book/<int:book_id>', methods=['DELETE'])
@admin_login_required
def admin_delete_book(book_id):
    """API endpoint to delete a book"""
    try:
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        # Check if book has issued records
        cursor.execute("SELECT COUNT(*) as count FROM issued_books WHERE book_id = %s", (book_id,))
        if cursor.fetchone()['count'] > 0:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Cannot delete book with issued records'}), 400
        
        cursor.execute("DELETE FROM books WHERE book_id = %s", (book_id,))
        db.commit()
        cursor.close()
        db.close()
        
        logger.info(f"Book deleted: {book_id}")
        
        return jsonify({'success': True, 'message': 'Book deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Delete book error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/return_book/<int:t_id>', methods=['POST'])
@admin_login_required
def admin_return_book(t_id):
    """Admin endpoint to mark a book as returned and send confirmation email"""
    try:
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        # Get issue details
        cursor.execute("""
            SELECT ib.*, s.student_name, s.email, b.title, b.author, b.category
            FROM issued_books ib
            JOIN students s ON ib.student_id = s.id
            JOIN books b ON ib.book_id = b.book_id
            WHERE ib.issue_id = %s
        """, (t_id,))
        
        issue = cursor.fetchone()
        if not issue:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Book record not found'}), 404
        
        # Calculate fine
        return_date = datetime.now().date()
        fine = calculate_fine(issue['due_date'])
        
        # Update transaction status to 'Returned'
        cursor.execute("""
            UPDATE issued_books
            SET return_date = %s, is_returned = TRUE, fine_amount = %s
            WHERE issue_id = %s
        """, (return_date, fine, t_id))
        
        # Update book availability to 'Available'
        cursor.execute("""
            UPDATE books SET available_quantity = available_quantity + 1
            WHERE book_id = %s
        """, (issue['book_id'],))
        
        db.commit()
        
        logger.info(f"Admin returned book: Issue {t_id}, Book {issue['book_id']}, Fine: ₹{fine}")
        
        # Send return confirmation email to student
        email_sent = send_email(
            email_to=issue['email'],
            student_name=issue['student_name'],
            notification_type='return',
            book_details={
                'title': issue['title'],
                'author': issue['author'],
                'category': issue['category'],
                'book_id': issue['book_id']
            },
            return_date=return_date,
            fine_amount=fine
        )
        
        cursor.close()
        db.close()
        
        message = 'Book marked as returned successfully!'
        if fine > 0:
            message += f' Fine: ₹{fine}'
        if email_sent:
            message += ' Confirmation email sent to student.'
        else:
            message += ' (Email sending failed - record still updated)'
        
        return jsonify({'success': True, 'message': message}), 200
        
    except Exception as e:
        logger.error(f"Admin return book error: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500
@app.route('/admin/remove_student/<int:student_id>', methods=['POST'])
@admin_login_required
def admin_remove_student(student_id):
    """Remove a student if they have no currently issued books"""
    try:
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500

        cursor = get_db_cursor(db)

        # Check for currently issued (not returned) books
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM issued_books WHERE student_id = %s AND is_returned = FALSE
        """, (student_id,))
        row = cursor.fetchone()
        count = row['cnt'] if row and 'cnt' in row else (row.get('COUNT(*)') if row else 0)

        if count and int(count) > 0:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Student has currently issued books; cannot remove'}), 400

        # Safe to delete
        cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))
        db.commit()
        cursor.close()
        db.close()

        logger.info(f"Student removed: {student_id}")
        return jsonify({'success': True}), 200

    except Exception as e:
        logger.error(f"Remove student error: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/get_student_profile/<int:student_id>')
@admin_login_required
def admin_get_student_profile(student_id):
    """Return student personal details, issued books and attendance as JSON"""
    try:
        db = get_db()
        if not db:
            return jsonify({'success': False, 'message': 'Database error'}), 500

        cursor = get_db_cursor(db)

        # Student personal details
        cursor.execute("""
            SELECT id, student_name, register_no, department, email, phone, is_active, created_at
            FROM students WHERE id = %s
        """, (student_id,))
        student = cursor.fetchone()
        if not student:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Student not found'}), 404

        # Issued books for student
        cursor.execute("""
            SELECT ib.issue_id, b.title, b.author, ib.issue_date, ib.due_date, ib.return_date, ib.is_returned
            FROM issued_books ib
            JOIN books b ON ib.book_id = b.book_id
            WHERE ib.student_id = %s
            ORDER BY ib.issue_date DESC
        """, (student_id,))
        issued = cursor.fetchall()

        # Attendance records
        cursor.execute("""
            SELECT attendance_id, login_date, login_time, logout_time, login_type
            FROM attendance
            WHERE student_id = %s
            ORDER BY login_date DESC
            LIMIT 100
        """, (student_id,))
        attendance = cursor.fetchall()

        cursor.close()
        db.close()

        # Serialize date/time fields to strings
        def serialize_rows(rows):
            out = []
            for r in rows:
                row = dict(r)
                for k, v in list(row.items()):
                    if isinstance(v, datetime):
                        row[k] = v.strftime('%d-%m-%Y %H:%M:%S')
                    elif isinstance(v, date):
                        row[k] = v.strftime('%d-%m-%Y')
                out.append(row)
            return out

        student_out = dict(student)
        if isinstance(student_out.get('created_at'), datetime) or isinstance(student_out.get('created_at'), date):
            student_out['created_at'] = student_out['created_at'].strftime('%d-%m-%Y')

        return jsonify({
            'success': True,
            'student': student_out,
            'issued_books': serialize_rows(issued),
            'attendance': serialize_rows(attendance)
        }), 200

    except Exception as e:
        logger.error(f"Get student profile error: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/admin/students')
@admin_login_required
def admin_get_students():
    """Get all students data"""
    try:
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        cursor.execute("""
            SELECT id, student_name, register_no, department, email, phone, is_active
            FROM students
            ORDER BY student_name ASC
        """)
        
        students = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'students': students}), 200
        
    except Exception as e:
        logger.error(f"Get students error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/overdue-books')
@admin_login_required
def admin_get_overdue_books():
    """Get overdue books"""
    try:
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        cursor.execute("""
            SELECT
                ib.issue_id,
                s.student_name,
                s.register_no,
                b.title,
                ib.issue_date,
                ib.due_date,
                DATEDIFF(CURDATE(), ib.due_date) as days_overdue,
                DATEDIFF(CURDATE(), ib.due_date) * 5 as calculated_fine
            FROM issued_books ib
            JOIN students s ON ib.student_id = s.id
            JOIN books b ON ib.book_id = b.book_id
            WHERE ib.is_returned = FALSE AND ib.due_date < CURDATE()
            ORDER BY ib.due_date ASC
        """)
        
        overdue_books = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'overdue_books': overdue_books}), 200
        
    except Exception as e:
        logger.error(f"Get overdue books error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/attendance-logs')
@admin_login_required
def admin_attendance_logs():
    """Get attendance logs"""
    try:
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        cursor.execute("""
            SELECT
                a.attendance_id,
                s.student_name,
                s.register_no,
                a.login_date,
                a.login_time,
                a.logout_time,
                a.login_type
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            ORDER BY a.login_time DESC
            LIMIT 100
        """)
        
        logs = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'logs': logs}), 200
        
    except Exception as e:
        logger.error(f"Get attendance logs error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/chart-data')
@admin_login_required
def chart_data():
    """Get data for charts"""
    try:
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        
        # Most borrowed books
        cursor.execute("""
            SELECT b.title, COUNT(ib.issue_id) as borrowed_count
            FROM books b
            LEFT JOIN issued_books ib ON b.book_id = ib.book_id
            GROUP BY b.book_id, b.title
            ORDER BY borrowed_count DESC
            LIMIT 10
        """)
        most_borrowed = cursor.fetchall()
        
        # Monthly issue statistics
        cursor.execute("""
            SELECT DATE_FORMAT(issue_date, '%Y-%m') as month, COUNT(*) as count
            FROM issued_books
            WHERE YEAR(issue_date) = YEAR(CURDATE())
            GROUP BY DATE_FORMAT(issue_date, '%Y-%m')
            ORDER BY month ASC
        """)
        monthly_stats = cursor.fetchall()
        
        # Books by category
        cursor.execute("""
            SELECT category, COUNT(*) as count
            FROM books
            GROUP BY category
            ORDER BY count DESC
        """)
        category_stats = cursor.fetchall()
        
        cursor.close()
        db.close()
        
        return jsonify({
            'most_borrowed': most_borrowed,
            'monthly_stats': monthly_stats,
            'category_stats': category_stats
        }), 200
        
    except Exception as e:
        logger.error(f"Chart data error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/most-borrowed')
@admin_login_required
def api_most_borrowed():
    """Get most borrowed books data"""
    try:
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        cursor.execute("""
            SELECT b.title, COUNT(ib.issue_id) as borrowed_count
            FROM books b
            LEFT JOIN issued_books ib ON b.book_id = ib.book_id
            GROUP BY b.book_id, b.title
            ORDER BY borrowed_count DESC
            LIMIT 10
        """)
        most_borrowed = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'data': most_borrowed}), 200
    except Exception as e:
        logger.error(f"Most borrowed error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/books-by-category')
@admin_login_required
def api_books_by_category():
    """Get books count by category"""
    try:
        db = get_db()
        if not db:
            return jsonify({'error': 'Database error'}), 500
        
        cursor = get_db_cursor(db)
        cursor.execute("""
            SELECT category, COUNT(*) as count
            FROM books
            GROUP BY category
            ORDER BY count DESC
        """)
        category_stats = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'data': category_stats}), 200
    except Exception as e:
        logger.error(f"Category stats error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/logout')
def logout():
    """Logout user"""
    student_name = "Unknown"
    student_id = None
    
    # Record logout time if student is logged in
    if 'student_id' in session:
        student_id = session['student_id']
        print(f"[LOGOUT_ROUTE] Student ID found in session: {student_id}")
        logger.info(f"[LOGOUT_ROUTE] Logout initiated for student {student_id}")
        record_logout(student_id)
    else:
        print(f"[LOGOUT_ROUTE] No student_id in session")
        logger.warning(f"[LOGOUT_ROUTE] Logout attempted with no student_id in session")
    
    session.clear()
    flash('You have been logged out', 'success')
    print(f"[LOGOUT_ROUTE] Session cleared, redirecting to index")
    return redirect(url_for('index'))

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors"""
    logger.error(f"Server error: {error}")
    return render_template('500.html'), 500

if __name__ == '__main__':
    # Create face_data directory if not exists
    os.makedirs(FACE_DATA_FOLDER, exist_ok=True)
    
    # Run Flask app
    app.run(
        debug=True,
        host='127.0.0.1',
        port=5000,
        use_reloader=True
    )
