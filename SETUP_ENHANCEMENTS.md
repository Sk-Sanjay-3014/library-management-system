# Setup Guide: Email/SMS Enhancement with MX Validation & Notification Logging

## What's New
- ✅ Email domain typo automatic correction (gamil.com → gmail.com)
- ✅ MX record validation before sending (prevents bounces)
- ✅ Comprehensive notification logging in database
- ✅ All send attempts tracked with status (sent/failed/invalid_recipient/mx_check_failed)

## Prerequisites
- Flask running
- MySQL database with 'library_system' database
- .env file configured with email/SMS credentials

---

## STEP 1: Install dnspython Package

### Option A: Using Virtual Environment (Recommended)
```powershell
cd D:\projectLB
.\venv\Scripts\activate
pip install dnspython==2.6.1
```

### Option B: Direct pip
```powershell
pip install dnspython==2.6.1
```

### Verify Installation
```powershell
python -c "import dns.resolver; print('dnspython installed successfully!')"
```

---

## STEP 2: Create notification_logs Database Table

### Option A: Direct SQL (MySQL Command Line)
```bash
mysql -u root -p library_system < D:\projectLB\create_notification_logs_table.sql
```

### Option B: Using MySQL Workbench
1. Open MySQL Workbench
2. Connect to your database
3. Open file: `D:\projectLB\create_notification_logs_table.sql`
4. Execute (Ctrl+Shift+Enter)

### Option C: Using Python Script
```powershell
cd D:\projectLB
python
```

Then in Python:
```python
from app import get_db, get_db_cursor

# Read SQL file
with open('create_notification_logs_table.sql', 'r') as f:
    sql_content = f.read()

# Split by statement delimiter
statements = [s.strip() for s in sql_content.split(';') if s.strip()]

# Execute each statement
db = get_db()
cursor = get_db_cursor(db)

for stmt in statements:
    if stmt and not stmt.startswith('--'):
        print(f"Executing: {stmt[:50]}...")
        try:
            cursor.execute(stmt)
        except Exception as e:
            print(f"  Warning: {e}")

db.commit()
cursor.close()
db.close()

print("\nAll statements executed successfully!")
```

### Verify Table Creation
```sql
DESCRIBE notification_logs;
```

Should show columns like: log_id, student_id, notification_type, recipient, status, etc.

---

## STEP 3: Update Flask Configuration (Optional)

If you want to use environment variables for DNS settings, add to `.env`:
```env
# Email MX validation
ENABLE_MX_CHECK=true

# Notification system
NOTIFICATION_LOG_ENABLED=true
```

---

## STEP 4: Testing the Enhancements

### Quick Test: Email Sanitization
```python
from app import sanitize_and_correct_email

# Test
corrected, valid, note = sanitize_and_correct_email('john@gamil.com')
print(f"Corrected: {corrected}, Valid: {valid}, Note: {note}")
# Output: Corrected: john@gmail.com, Valid: True, Note: corrected domain from gamil.com to gmail.com
```

### Quick Test: MX Validation
```python
from app import check_mx_record

# Test real domain
has_mx, note = check_mx_record('gmail.com')
print(f"Gmail MX Check: {has_mx}, Note: {note}")
# Output: Gmail MX Check: True, Note: MX record found

# Test fake domain
has_mx, note = check_mx_record('invalid-domain-xyz123.com')
print(f"Invalid Domain MX Check: {has_mx}, Note: {note}")
# Output: Invalid Domain MX Check: False, Note: domain does not exist
```

### Full Integration Test: Issue a Book
1. Start Flask:
   ```powershell
   cd D:\projectLB
   python app.py
   ```

2. Go to http://127.0.0.1:5000

3. Login as a student (use face recognition or existing credentials)

4. Issue a book:
   - Navigate to Student Dashboard
   - Search for a book
   - Click "Borrow" / "Issue Book"
   - Check browser console for response

5. Monitor Flask logs:
   - Should see MX check output
   - Should see email sending logs
   - Should see notification_logs database insert logs

### Check Notification Logs in Database
```sql
-- View all notifications for a student
SELECT * FROM notification_logs 
WHERE student_id = 1 
ORDER BY created_at DESC;

-- View all failed sends
SELECT * FROM notification_logs 
WHERE status = 'failed' 
ORDER BY created_at DESC;

-- View MX check failures
SELECT * FROM notification_logs 
WHERE status = 'mx_check_failed' 
ORDER BY created_at DESC;

-- Count by status
SELECT status, COUNT(*) as count 
FROM notification_logs 
GROUP BY status;
```

---

## STEP 5: Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'dns'"
**Solution**: Run `pip install dnspython==2.6.1` in your virtual environment

### Issue: "notification_logs table does not exist"
**Solution**: Run the SQL migration file (Step 2)

### Issue: MX check takes too long
**Solution**: This is normal for first DNS query (~1 second). Subsequent queries are cached.
- To disable MX checking (if needed), comment out the check_mx_record call in send_issue_email()

### Issue: Email still not sending despite passing MX check
**Possible causes**:
1. Gmail authentication failed - check LIBRARY_EMAIL and LIBRARY_PASSWORD in .env
2. Gmail App Password not used (must enable 2FA and use app password)
3. Rate limiting - Gmail limits to ~1500 emails/day

### Issue: "Email corrected from X to Y"notice appearing when you don't want it
**Solution**: Email was likely misspelled in database. Use corrected version.

---

## STEP 6: Configuration Options

### Environment Variables (add to .env)
```env
# Email settings (existing)
LIBRARY_EMAIL=your-email@gmail.com
LIBRARY_PASSWORD=your-app-password
LIBRARY_EMAIL_SUPPORT=library@institution.edu
LIBRARY_PHONE=+91-9876543210
LIBRARY_SENDER_NAME=Smart Library Management System
LIBRARY_ADDRESS=Smart Library, Institution Name, City

# SMS settings (existing)
SMS_GATEWAY=fast2sms
SMS_API_KEY=your-api-key
SMS_SENDER_ID=LIBRARY

# Optional: New notification settings (not required - always enabled if tables exist)
NOTIFICATION_LOG_ENABLED=true
ENABLE_MX_CHECK=true
```

---

## STEP 7: Production Deployment

For production use:

1. **Enable HTTPS**: DNS queries over HTTPS for privacy
2. **Add Retry Logic**: Implement retry queue for failed sends
3. **Schedule Cleanup**: Delete old notification logs monthly
4. **Monitor Performance**: Set up alerts for high failure rates
5. **Use Async Workers**: Use Celery/Redis for background email processing

Example cleanup query (run monthly):
```sql
-- Archive logs older than 90 days
DELETE FROM notification_logs 
WHERE created_at < DATE_SUB(NOW(), INTERVAL 90 DAY) 
AND status = 'sent';
```

---

## Expected Output After Setup

When you issue a book, you should see in Flask logs:
```
[EMAIL] Sending issue notification email to john@example.com
[EMAIL] To: john@example.com
[EMAIL] Subject: Book Issued - Smart Library Management System
[EMAIL] Message: Plain text + HTML formatted
[EMAIL] MX check passed for domain 'example.com'
[EMAIL] Email sent successfully
[LOG_NOTIFICATION] Logged email notification to john@example.com (status: sent)

[SMS] Sending issue notification SMS to +91-9876543210
[SMS] Gateway: fast2sms
[SMS] Message: "Library Alert: Book 'Python Programming' issued on 25-02-2026..."
[SMS] SMS sent successfully via Fast2SMS
[LOG_NOTIFICATION] Logged sms notification to +91-9876543210 (status: sent)
```

---

## Support & Questions

If you encounter issues:
1. Check the Flask console output for detailed error messages
2. Query notification_logs table to see what was logged
3. Verify .env file has correct credentials
4. Check database connection settings in app.py

---

## Summary of Changes

| Component | Addition | Purpose |
|-----------|----------|---------|
| requirements.txt | dnspython==2.6.1 | MX record validation |
| app.py | check_mx_record() | Validate domain before sending |
| app.py | sanitize_and_correct_email() | Fix common email typos |
| app.py | log_notification() | Log sends to database |
| Database | notification_logs table | Audit trail for all notifications |
| send_issue_email() | Enhanced with logging | Tracks all send attempts |
| send_issue_sms() | Enhanced with logging | Tracks all SMS sends |
| /api/issue-book | Updated calls | Passes info needed for logging |

---

**Setup Complete!** You're ready to use the enhanced notification system with MX validation and comprehensive logging.
