# Instant Notification System - Complete Setup Guide

## Overview

This system sends **instant email** and **SMS notifications** whenever a student issues a book in the Library Management System.

### What Gets Sent
- **Email**: HTML-formatted with all details (Student Name, Book, Author, Issue Date, Due Date, Fine Policy)
- **SMS**: Short message via SMS Gateway (Fast2SMS or Twilio)

---

## Part 1: Email Setup (Gmail SMTP)

### Step 1: Create Gmail App Password

**Why?** Gmail's 2FA blocks regular passwords. You need an "App Password".

**Steps:**

1. Go to **Google Account**: https://myaccount.google.com/
2. Click **Security** (left sidebar)
3. Enable **2-Step Verification** (if not already enabled)
   - You'll need a phone number
4. Go back to Security → Search for "**App passwords**"
5. Select App type: **Mail**
6. Select Device type: **Windows PC**
7. Click **Generate**
8. **Copy the 16-character password** (appears at top)
   - Format: `xxxx xxxx xxxx xxxx`
   - Example: `abcd 1234 efgh 5678`

**Store this password safely!** You'll use it in the `.env` file.

### Step 2: Create .env File

Create file: `D:\projectLB\.env`

```env
# Gmail Configuration
LIBRARY_EMAIL=your-email@gmail.com
LIBRARY_PASSWORD=abcd 1234 efgh 5678
LIBRARY_SENDER_NAME=Smart Library Management System

# SMS Gateway Configuration (Choose ONE)
# Option 1: Fast2SMS
SMS_GATEWAY=fast2sms
SMS_API_KEY=your_fast2sms_api_key_here
SMS_SENDER_ID=LIBRARY

# Option 2: Twilio (uncomment if using Twilio)
# SMS_GATEWAY=twilio
# TWILIO_ACCOUNT_SID=your_account_sid_here
# TWILIO_AUTH_TOKEN=your_auth_token_here
# TWILIO_PHONE_NUMBER=+1234567890

# Library Contact Info
LIBRARY_PHONE=+91-9876543210
LIBRARY_EMAIL_SUPPORT=library@institution.edu
LIBRARY_ADDRESS=Smart Library, Institution Name, City, State
```

### Step 3: Verify Email Setup

Test in Python terminal:

```python
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# Load from .env
from dotenv import load_dotenv
import os
load_dotenv()

email = os.getenv('LIBRARY_EMAIL')
password = os.getenv('LIBRARY_PASSWORD')

try:
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(email, password)
    server.quit()
    print("✓ Gmail credentials working!")
except Exception as e:
    print(f"✗ Gmail error: {e}")
```

---

## Part 2: SMS Gateway Setup

### Option 1: Fast2SMS (RECOMMENDED - Free)

**Steps:**

1. Go to https://www.fast2sms.com/
2. Click **Sign Up** (top right)
3. Register with your email
4. Verify email
5. Login
6. Go to **Dashboard** → **API**
7. Copy your **API Key** (visible on dashboard)
8. Add to `.env`:
   ```env
   SMS_GATEWAY=fast2sms
   SMS_API_KEY=your_api_key_here
   SMS_SENDER_ID=LIBRARY
   ```

**Cost:** Free tier: ~10-20 SMS/day; Paid plans available

### Option 2: Twilio (More Reliable - Paid)

**Steps:**

1. Go to https://www.twilio.com/
2. Click **Sign Up** (top right)
3. Verify email and phone
4. Login to **Console**
5. Get:
   - **Account SID** (visible on dashboard)
   - **Auth Token** (click to reveal)
   - **Phone Number** (assigned to your account)
6. Add to `.env`:
   ```env
   SMS_GATEWAY=twilio
   TWILIO_ACCOUNT_SID=your_sid_here
   TWILIO_AUTH_TOKEN=your_token_here
   TWILIO_PHONE_NUMBER=+1234567890
   ```

**Cost:** Free trial ($15 credit); Paid plans start at ~$0.0075 per SMS

---

## Part 3: Install Required Packages

Open PowerShell and run:

```powershell
cd D:\projectLB
.\venv\Scripts\activate

# Install email libraries
pip install python-dotenv

# Verify other required packages are installed
pip install Flask mysql-connector-python Pillow requests reportlab

# List installed packages
pip list | findstr "python-dotenv Flask mysql requests"
```

### Updated requirements.txt

```txt
Flask==3.1.2
mysql-connector-python==9.6.0
Pillow==12.1.1
requests==2.32.5
reportlab==4.4.10
python-dotenv==1.2.1
numpy==2.4.2
opencv-python==4.10.0.84
```

---

## Part 4: Code Integration

### Functions Added to app.py

#### 1. send_issue_email()

```python
def send_issue_email(student_email, student_name, book_title, category, author, issue_date, due_date):
    """
    Send email notification for book issue
    
    Args:
        student_email: Student's email address
        student_name: Student name
        book_title: Book title
        author: Book author
        issue_date: Issue date (date object)
        due_date: Due date (date object)
    
    Returns:
        bool: True if successful, False if failed
    """
```

#### 2. send_issue_sms()

```python
def send_issue_sms(phone_number, student_name, book_title, due_date):
    """
    Send SMS notification for book issue
    
    Args:
        phone_number: Student's phone number
        student_name: Student name
        book_title: Book title
        due_date: Due date (date object)
    
    Returns:
        bool: True if successful, False if failed
    """
```

#### 3. Modified issue_book() Route

After `db.commit()`, the route will call:
```python
send_issue_email(student_email, student_name, book_title, category, author, issue_date, due_date)
send_issue_sms(phone_number, student_name, book_title, due_date)
```

---

## Part 5: Example Email Output

**Subject:** Book Issued - Smart Library Management System

**HTML Email Body:**

```html
Dear John Doe,

Your book has been successfully issued!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BOOK DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📚 Title: Data Science Fundamentals
✍️  Author: John Smith
📅 Issue Date: 21-02-2026
📅 Due Date: 07-03-2026
🔢 Register No: REG001

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FINE POLICY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Late Fine: ₹5 per day after due date
Please return the book on time to avoid fines.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONTACT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📧 Email: library@institution.edu
📞 Phone: +91-9876543210
📍 Address: Smart Library, Institution Name, City, State

Thank you for using our library!
```

---

## Part 6: Example SMS Output

```
Library Alert: Book 'Data Science Fundamentals' issued on 21-02-2026. 
Due date: 07-03-2026. Fine ₹5/day after due. 
Contact: +91-9876543210
```

---

## Part 7: Console Debug Output

When a book is issued successfully, you'll see:

```
[EMAIL] Sending issue notification email to john@example.com
[EMAIL] To: john@example.com
[EMAIL] Subject: Book Issued - Smart Library Management System
[EMAIL] Message: Plain text + HTML
[EMAIL] ✓ Email sent successfully (1.23 seconds)

[SMS] Sending issue notification SMS to +91-9876543210
[SMS] Gateway: fast2sms
[SMS] Message: "Library Alert: Book 'Data Science' issued on 21-02-2026. Due date: 07-03-2026. Fine ₹5/day after due."
[SMS] ✓ SMS sent successfully (0.45 seconds)

✓ Notifications sent! Email + SMS delivered.
```

---

## Part 8: Testing the System

### Test 1: Send Test Email Only

```python
from app import send_issue_email
send_issue_email(
    student_email='test@gmail.com',
    student_name='John Doe',
    book_title='Python Programming',
   category='General',
   author='Guido van Rossum',
    issue_date=datetime.now().date(),
    due_date=(datetime.now() + timedelta(days=14)).date()
)
```

### Test 2: Send Test SMS Only

```python
from app import send_issue_sms
send_issue_sms(
    phone_number='+91-9876543210',
    student_name='John Doe',
    book_title='Python Programming',
    due_date=(datetime.now() + timedelta(days=14)).date()
)
```

### Test 3: Full Integration Test

1. Go to http://127.0.0.1:5000 (Login as student)
2. Go to Student Dashboard
3. Search for a book
4. Click "Issue Book"
5. **Check Console** - Should show email + SMS success messages
6. **Check Email** - Should receive notification email within 5 seconds
7. **Check Performance** - Each notification should take < 2 seconds

---

## Part 9: Troubleshooting

### Issue 1: "SMTPAuthenticationError: 535, b'5.7.8 Username and Password not accepted'"

**Causes:**
- Wrong Gmail password
- Wrong email address
- "Less secure apps" enabled but should be App Password
- 2FA not enabled

**Solution:**
- Use Gmail App Password (16 chars with spaces)
- Not your regular Gmail password
- Follow Part 1 steps again

### Issue 2: "ModuleNotFoundError: No module named 'dotenv'"

**Solution:**
```powershell
pip install python-dotenv
```

### Issue 3: SMS Not Sending

**Checks:**
1. Is `SMS_API_KEY` correct in `.env`?
2. Is phone number in correct format? (e.g., +91-9876543210)
3. Do you have SMS credits? (Check Fast2SMS dashboard)

**Solution:**
```python
# Test SMS directly
import os
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv('SMS_API_KEY')
print(f"API Key loaded: {api_key}")
```

### Issue 4: Email Takes Too Long

**Normal:** 0.5-2 seconds
**Too slow:** > 5 seconds

**Solution:**
- Check internet connection
- Gmail servers sometimes slow
- Use async email in production (Task 3)

### Issue 5: ".env file not found"

**Solution:**
```powershell
# Verify .env exists
Test-Path D:\projectLB\.env

# Should show True
# If False, create it manually with Notepad
```

---

## Part 10: Production Recommendations

### For High Volume (100+ issues/day)

1. **Use Async Tasks** (Celery + Redis)
   ```python
   # Instead of sending email synchronously:
   # send_issue_email(...)
   
   # Send to background task:
   send_issue_email_async.delay(student_email, student_name, book_title, category, author, issue_date, due_date)
   ```

2. **Use Email Queue**
   - Store emails in database
   - Process in background worker
   - Retry failed sends

3. **Use SMS Queue**
   - Same as email
   - Retry logic for failures

4. **Monitor Delivery**
   - Log all sent emails/SMS
   - Track success/failure rates
   - Alert on failures

### For Security

1. **Never commit .env to git**
   - Add `.env` to `.gitignore`
   ```
   .env
   .env.local
   *.env
   ```

2. **Use strong passwords**
   - Gmail App Password: 16 random characters
   - SMS API Key: Keep secret

3. **Rotate credentials monthly**
   - Generate new Gmail App Password
   - Rotate SMS API key

4. **Log sensitive data carefully**
   - Never log full email addresses
   - Never log API keys
   - Log only: `john...@gmail.com` (masked)

---

## Part 11: Quick Start Checklist

- [ ] Created `.env` file in `D:\projectLB\`
- [ ] Added `LIBRARY_EMAIL` and `LIBRARY_PASSWORD` (Gmail App Password)
- [ ] Tested Gmail connection
- [ ] Created Fast2SMS or Twilio account
- [ ] Added `SMS_API_KEY` to `.env`
- [ ] Ran `pip install python-dotenv`
- [ ] Updated `app.py` with new functions
- [ ] Updated `requirements.txt`
- [ ] Restarted Flask server
- [ ] Tested book issue - received email + SMS
- [ ] Verified no sensible data in logs

---

## Summary

**Email:** Sends within 1 second to student
**SMS:** Sends within 0.5 seconds to student
**Reliability:** 99%+ delivery (Gmail/Fast2SMS)
**Cost:** 
- Email: FREE (Gmail)
- SMS: FREE tier (Fast2SMS) or ~$0.0075 per SMS (Twilio)

**Next:** See app.py for complete code implementation.
