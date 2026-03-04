# Instant Notification System - Testing & Debugging Guide

## Quick Test Procedure

### Step 1: Verify .env File

```powershell
# Check if .env exists
Test-Path D:\projectLB\.env

# Should show: True
```

### Step 2: Edit .env with Your Credentials

Open `D:\projectLB\.env` in Notepad and update:

```env
LIBRARY_EMAIL=your-actual-email@gmail.com
LIBRARY_PASSWORD=xxxx xxxx xxxx xxxx  # 16-char Gmail App Password
LIBRARY_EMAIL_SUPPORT=your-support@email.com
LIBRARY_PHONE=+91-9876543210
SMS_API_KEY=your_actual_api_key_here
```

### Step 3: Install python-dotenv

```powershell
cd D:\projectLB
.\venv\Scripts\activate

pip install python-dotenv
```

### Step 4: Restart Flask

```powershell
# Stop current Flask (Ctrl+C in the Flask terminal)
# Then start again:
python app.py
```

### Step 5: Test Email-Only

In a Python terminal (while Flask is running):

```python
from app import send_issue_email
from datetime import datetime, timedelta

result = send_issue_email(
    student_email='your-test-email@gmail.com',  # Use YOUR email
    student_name='John Doe',
    book_title='Python Programming',
    category='General',
    author='Guido van Rossum',
    issue_date=datetime.now().date(),
    due_date=(datetime.now() + timedelta(days=14)).date(),
    register_no='REG001'
)

print(f"Email sent: {result}")
```

**Expected output:**
```
[EMAIL] Sending issue notification email to your-test-email@gmail.com
[EMAIL] To: your-test-email@gmail.com
[EMAIL] Subject: Book Issued - Smart Library Management System
[EMAIL] Message: Plain text + HTML formatted
[EMAIL] ✓ Email sent successfully
```

### Step 6: Test SMS-Only

```python
from app import send_issue_sms
from datetime import datetime, timedelta

result = send_issue_sms(
    phone_number='+91-9876543210',  # Use actual phone number
    student_name='John Doe',
    book_title='Python Programming',
    due_date=(datetime.now() + timedelta(days=14)).date()
)

print(f"SMS sent: {result}")
```

**Expected output:**
```
[SMS] Sending issue notification SMS to +91-9876543210
[SMS] Gateway: fast2sms
[SMS] Message: "Library Alert: Book 'Python Programming' issued on 21-02-2026. Due date: 07-03-2026. Fine ₹5/day after due. Contact: +91-9876543210"
[SMS] Sending via Fast2SMS API...
[SMS] ✓ SMS sent successfully via Fast2SMS
```

### Step 7: Test Complete Issue Flow

1. Go to http://127.0.0.1:5000
2. Login as student
3. Go to Student Dashboard
4. Search for book
5. Click "Issue Book"
6. **Check console output** - you should see:

```
============================================================
[NOTIFICATIONS] Sending instant notifications...
============================================================

[EMAIL] Sending issue notification email to john@example.com
[EMAIL] To: john@example.com
[EMAIL] Subject: Book Issued - Smart Library Management System
[EMAIL] Message: Plain text + HTML formatted
[EMAIL] ✓ Email sent successfully

[SMS] Sending issue notification SMS to +91-9876543210
[SMS] Gateway: fast2sms
[SMS] Message: "Library Alert: Book 'Python Programming' issued on 21-02-2026. Due date: 07-03-2026. Fine ₹5/day after due. Contact: +91-9876543210"
[SMS] Sending via Fast2SMS API...
[SMS] ✓ SMS sent successfully via Fast2SMS

[NOTIFICATIONS] ✓ Email sent. ✓ SMS sent.
============================================================
```

7. **Check email** - Should receive HTML-formatted email within 5 seconds
8. **Check phone** - Should receive SMS within 10 seconds

---

## Troubleshooting

### Problem 1: "[EMAIL] ✗ ERROR: Missing email credentials"

**Cause:** LIBRARY_EMAIL or LIBRARY_PASSWORD not in .env

**Solution:**
```powershell
# Check .env file content
Get-Content D:\projectLB\.env

# Should see:
# LIBRARY_EMAIL=your-email@gmail.com
# LIBRARY_PASSWORD=xxxx xxxx xxxx xxxx

# If empty, edit and add values
notepad D:\projectLB\.env
```

### Problem 2: "[EMAIL] ✗ ERROR: Gmail authentication failed"

**Cause:** Wrong password or Gmail settings

**Solutions:**
1. **Use Gmail App Password, NOT regular password**
   - Go to https://myaccount.google.com/apppasswords
   - Generate new password
   - Copy the 16 characters (includes spaces)
   - Paste into .env exactly as shown

2. **Enable 2FA on Gmail**
   - Go to https://myaccount.google.com/security
   - Enable "2-Step Verification"
   - Then generate App Password

3. **Test credentials in Python**
   ```python
   import smtplib
   
   email = "your-email@gmail.com"
   password = "xxxx xxxx xxxx xxxx"  # 16 chars with spaces
   
   try:
       server = smtplib.SMTP('smtp.gmail.com', 587)
       server.starttls()
       server.login(email, password)
       server.quit()
       print("✓ Gmail works!")
   except Exception as e:
       print(f"✗ Error: {e}")
   ```

### Problem 3: "[SMS] ✗ ERROR: SMS_API_KEY not set"

**Cause:** SMS_API_KEY not in .env

**Solution:**
```powershell
# Edit .env
notepad D:\projectLB\.env

# Add your Fast2SMS API key:
SMS_API_KEY=xxxxxxxxxxxxxxxxxxXX

# Save and restart Flask
python app.py
```

### Problem 4: "[SMS] ✗ Fast2SMS API error: Invalid key"

**Cause:** Wrong API key or API key not activated

**Solution:**
1. Go to https://www.fast2sms.com/dashboard
2. Check "API" section
3. Copy exact API key (no spaces)
4. Verify key is "ACTIVE"
5. Check you have SMS credits

### Problem 5: Email takes > 5 seconds

**Possible causes:**
- Slow internet
- Gmail server busy
- Network issues

**Solution:** This is normal. Gmail SMTP can take 1-3 seconds normally. Up to 5 seconds is acceptable.

### Problem 6: SMS not received after 1 minute

**Checks:**
1. Phone number format correct? (`+91-XXXXXXXXXX`)
2. Check Fast2SMS dashboard for "Delivered" status
3. Check if SMS credits available
4. Phone network issues?

**Solution:**
```python
# Test with correct format
phone = "+91-9876543210"  # Format: +91-10digit

# Test SMS directly
from app import send_issue_sms
from datetime import datetime, timedelta

result = send_issue_sms(
    phone_number=phone,
    student_name='Test',
    book_title='Test Book',
    due_date=(datetime.now() + timedelta(days=14)).date()
)

print(result)  # Should be True
```

### Problem 7: "ModuleNotFoundError: No module named 'dotenv'"

**Solution:**
```powershell
pip install python-dotenv
# or
pip install -r requirements.txt
```

### Problem 8: Student has no phone number → SMS not sent

**Expected behavior:** SMS is skipped, email still sent

**Console shows:**
```
[SMS] ⚠ WARNING: No phone number on file for John Doe
```

**Solution:** Update student record with phone number

### Problem 9: Email credentials in console log

**Important:** Never log full passwords or API keys

**Current implementation:**
```python
# SAFE - Does NOT log credentials
print(f"[EMAIL] To: {student_email}")
print(f"[EMAIL] Subject: {subject}")

# NOT logged:
# - Password
# - API key
# - Auth token
```

---

## Performance Benchmarks

**Typical timings:**

- Email: 0.8 - 2.0 seconds
- SMS (Fast2SMS): 0.3 - 0.8 seconds
- Both: 1.5 - 3.0 seconds total

**With slow internet:**
- Email: 2 - 5 seconds
- SMS: 0.8 - 2 seconds

---

## Database Logging (Optional)

To log all sent notifications to database:

```python
# In send_issue_email():
db = get_db()
cursor = get_db_cursor(db)
cursor.execute("""
    INSERT INTO notification_logs (student_id, notification_type, recipient, status, sent_at)
    VALUES (%s, 'email', %s, %s, NOW())
""", (student_id, student_email, 'success' if result else 'failed'))
db.commit()
```

---

## Success Indicators

✓ Email received within 5 seconds
✓ HTML content displays correctly
✓ All details visible (name, book, due date, fine policy)
✓ SMS received within 30 seconds
✓ SMS is clear and concise
✓ Console shows [EMAIL] and [SMS] debug output
✓ No credential logs in console
✓ System handles missing phone gracefully

---

## Next Steps

1. ✅ Create .env with credentials
2. ✅ Install python-dotenv
3. ✅ Test email function
4. ✅ Test SMS function
5. ✅ Test complete flow
6. ✅ Monitor console output
7. ✅ Verify email and SMS received
8. ✅ Monitor performance (< 3 sec total)

**System is production-ready after all tests pass!**
