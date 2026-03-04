# Email Notification System - API & Code Reference

## Table of Contents
1. [Function Signatures](#function-signatures)
2. [Usage Examples](#usage-examples)
3. [Database Integration](#database-integration)
4. [Error Handling](#error-handling)
5. [Response Examples](#response-examples)

---

## Function Signatures

### `send_email()` - Main Unified Function

```python
def send_email(
    email_to: str,
    student_name: str,
    notification_type: str,
    book_details: dict,
    issue_date: Optional[date] = None,
    due_date: Optional[date] = None,
    return_date: Optional[date] = None,
    fine_amount: float = 0
) -> bool:
    """
    Send professional HTML email for book borrowing or returning.
    
    Args:
        email_to (str): Recipient's email address
        student_name (str): Student's full name
        notification_type (str): 'borrow' or 'return'
        book_details (dict): {title, author, category, book_id}
        issue_date (date): For borrow notifications
        due_date (date): For borrow notifications (14 days from issue)
        return_date (date): For return notifications
        fine_amount (float): For return notifications (default 0)
        
    Returns:
        bool: True if sent successfully, False on error
        
    Raises:
        None (logs errors internally)
        
    Example:
        success = send_email(
            email_to='student@university.edu',
            student_name='Alice Johnson',
            notification_type='borrow',
            book_details={'title': 'Physics 101', 'author': 'Stephen Hawking', 
                         'category': 'Science', 'book_id': 42},
            issue_date=date.today(),
            due_date=date.today() + timedelta(days=14)
        )
    """
```

### `_send_borrow_email()` - Borrowing Handler

```python
def _send_borrow_email(
    library_email: str,
    library_password: str,
    library_sender_name: str,
    library_phone: str,
    library_email_support: str,
    library_address: str,
    email_to: str,
    student_name: str,
    book_details: dict,
    issue_date: date,
    due_date: date
) -> bool:
    """
    Send borrowing confirmation email.
    
    Internal function - called by send_email() for 'borrow' notification_type.
    Sends HTML email with book details and due date.
    """
```

### `_send_return_email()` - Return Handler

```python
def _send_return_email(
    library_email: str,
    library_password: str,
    library_sender_name: str,
    library_phone: str,
    library_email_support: str,
    library_address: str,
    email_to: str,
    student_name: str,
    book_details: dict,
    return_date: date,
    fine_amount: float
) -> bool:
    """
    Send return confirmation email.
    
    Internal function - called by send_email() for 'return' notification_type.
    Sends HTML email with return details and fine information.
    """
```

---

## Usage Examples

### Example 1: Send Borrowing Notification

```python
from datetime import date, timedelta

# In the `/api/issue-book` route
def issue_book():
    try:
        # ... existing code ...
        
        # After inserting into issued_books table
        issue_date = datetime.now().date()
        due_date = issue_date + timedelta(days=14)
        
        # Send email to student
        email_sent = send_email(
            email_to=student['email'],
            student_name=student['student_name'],
            notification_type='borrow',
            book_details={
                'title': book['title'],
                'author': book['author'],
                'category': book['category'],
                'book_id': book_id
            },
            issue_date=issue_date,
            due_date=due_date
        )
        
        if email_sent:
            print("✓ Borrowing email sent successfully")
        else:
            print("✗ Failed to send borrowing email")
            
    except Exception as e:
        logger.error(f"Issue book error: {e}")
```

### Example 2: Send Return Confirmation

```python
from datetime import date

# In the `/api/return-book` route
def return_book():
    try:
        # ... existing code ...
        
        # After updating issued_books table
        return_date = datetime.now().date()
        fine = calculate_fine(issued_book['due_date'])
        
        # Send email to student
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
            print(f"✓ Return confirmation email sent (Fine: ₹{fine})")
        else:
            print("✗ Failed to send return confirmation email")
            
    except Exception as e:
        logger.error(f"Return book error: {e}")
```

### Example 3: Batch Email Sending (Admin Feature)

```python
def send_due_reminders():
    """Send reminder emails to students with books due soon"""
    try:
        db = get_db()
        cursor = get_db_cursor(db)
        
        # Get books due in 3 days
        cursor.execute("""
            SELECT 
                s.id, s.student_name, s.email,
                b.book_id, b.title, b.author, b.category,
                ib.due_date, ib.issue_date
            FROM issued_books ib
            JOIN students s ON ib.student_id = s.id
            JOIN books b ON ib.book_id = b.book_id
            WHERE ib.is_returned = FALSE
            AND ib.due_date = CURDATE() + INTERVAL 3 DAY
        """)
        
        pending_books = cursor.fetchall()
        
        sent_count = 0
        for record in pending_books:
            email_sent = send_email(
                email_to=record['email'],
                student_name=record['student_name'],
                notification_type='borrow',
                book_details={
                    'title': record['title'],
                    'author': record['author'],
                    'category': record['category'],
                    'book_id': record['book_id']
                },
                issue_date=record['issue_date'],
                due_date=record['due_date']
            )
            
            if email_sent:
                sent_count += 1
                
        cursor.close()
        db.close()
        
        print(f"Sent {sent_count} reminder emails")
        logger.info(f"Due date reminders: {sent_count} sent")
        
    except Exception as e:
        logger.error(f"Reminder email error: {e}")
```

---

## Database Integration

### Query: Fetch Student Details for Email

```python
cursor.execute("""
    SELECT id, student_name, email, phone, register_no
    FROM students
    WHERE id = %s
""", (student_id,))

student = cursor.fetchone()
# Returns: {id, student_name, email, phone, register_no}
```

### Query: Fetch Book Details for Email

```python
cursor.execute("""
    SELECT book_id, title, author, category, isbn
    FROM books
    WHERE book_id = %s
""", (book_id,))

book = cursor.fetchone()
# Returns: {book_id, title, author, category, isbn}
```

### Query: Fetch Issue Details

```python
cursor.execute("""
    SELECT 
        ib.issue_id, ib.student_id, ib.book_id,
        ib.issue_date, ib.due_date, ib.return_date,
        ib.fine_amount, ib.is_returned
    FROM issued_books ib
    WHERE ib.issue_id = %s AND ib.student_id = %s
""", (issue_id, student_id))

issued_book = cursor.fetchone()
# Returns: {issue_id, student_id, book_id, issue_date, due_date, ...}
```

### Complete Transaction Example

```python
def process_book_return_with_email(student_id, issue_id):
    """Complete book return with email notification"""
    try:
        db = get_db()
        cursor = get_db_cursor(db)
        
        # 1. Get issue details
        cursor.execute("""
            SELECT * FROM issued_books 
            WHERE issue_id = %s AND student_id = %s
        """, (issue_id, student_id))
        
        issued_book = cursor.fetchone()
        if not issued_book:
            raise Exception("Issue record not found")
        
        # 2. Get student details
        cursor.execute("""
            SELECT id, student_name, email, phone 
            FROM students WHERE id = %s
        """, (student_id,))
        
        student = cursor.fetchone()
        if not student:
            raise Exception("Student not found")
        
        # 3. Get book details
        cursor.execute("""
            SELECT book_id, title, author, category 
            FROM books WHERE book_id = %s
        """, (issued_book['book_id'],))
        
        book = cursor.fetchone()
        if not book:
            raise Exception("Book not found")
        
        # 4. Calculate fine
        return_date = date.today()
        fine = calculate_fine(issued_book['due_date'])
        
        # 5. Update database
        cursor.execute("""
            UPDATE issued_books
            SET return_date = %s, is_returned = TRUE, fine_amount = %s
            WHERE issue_id = %s
        """, (return_date, fine, issue_id))
        
        cursor.execute("""
            UPDATE books
            SET available_quantity = available_quantity + 1
            WHERE book_id = %s
        """, (issued_book['book_id'],))
        
        db.commit()
        
        # 6. Send email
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
        
        cursor.close()
        db.close()
        
        return {
            'success': True,
            'message': f'Book returned. Fine: ₹{fine}',
            'fine': fine,
            'email_sent': email_sent
        }
        
    except Exception as e:
        logger.error(f"Return process error: {e}")
        raise
```

---

## Error Handling

### Email Validation Errors

```python
# The send_email() function handles:
- Invalid email format
- Missing @ symbol
- Missing domain
- Whitespace issues
- MX record checking

# Example error:
[EMAIL] ERROR: Invalid student email 'student@.educom' (Invalid domain)
```

### SMTP Errors

```python
# 1. Authentication Failure
smtplib.SMTPAuthenticationError
→ Check LIBRARY_EMAIL and LIBRARY_PASSWORD in .env
→ Verify Gmail App Password is used

# 2. Recipient Rejected
smtplib.SMTPRecipientsRefused
→ Verify student email exists in database
→ Check email format

# 3. SMTP Server Error
smtplib.SMTPException
→ Check internet connection
→ Verify Gmail SMTP settings
→ Check firewall/network rules

# 4. TLS Error
→ Ensure starttls() is called before login
→ Verify port 587 is open
```

### Database Errors

```python
# 1. Connection Error
mysql.connector.Error: Database connection failed
→ Check MySQL server status
→ Verify credentials in config

# 2. Query Error
mysql.connector.Error: Query execution error
→ Check SQL syntax
→ Verify table/column names
→ Check foreign key constraints

# 3. No Data Found
cursor.fetchone() returns None
→ Verify student exists
→ Verify book exists
→ Check student ID/book ID
```

### Error Recovery

```python
def safe_send_email(student_id, book_id, email_type):
    """Send email with error recovery"""
    try:
        # ... fetch details ...
        
        success = send_email(...)
        
        if not success:
            # Log failure but don't break user experience
            logger.warning(f"Email failed for student {student_id}")
            # Show message to user but continue
            return {
                'success': True,
                'warning': 'Book processed but email notification failed'
            }
        
        return {'success': True}
        
    except Exception as e:
        logger.error(f"Email error: {e}")
        # Don't expose internal errors to user
        return {
            'success': False,
            'message': 'An error occurred. Please try again later.'
        }
```

---

## Response Examples

### Successful Borrow Response

```json
{
    "success": true,
    "message": "Book \"Python Programming\" issued successfully! Due date: 2026-03-12"
}
```

### Successful Return Response

```json
{
    "success": true,
    "message": "Book returned successfully! Fine: ₹0",
    "fine": 0
}
```

### Return with Fine Response

```json
{
    "success": true,
    "message": "Book returned successfully! Fine: ₹15",
    "fine": 15
}
```

### Email Console Output

```
============================================================
[NOTIFICATIONS] Sending instant notifications...
============================================================

[EMAIL] Sending book borrowing confirmation to student@university.edu
[EMAIL] Subject: Book Borrowed - Python Programming
[EMAIL] MX check passed for domain 'university.edu'
[EMAIL] Connecting to SMTP server...
[EMAIL] ✓ Borrowing notification email sent successfully

[SMS] Sending issue notification SMS to +919876543210
[SMS] Gateway: fast2sms
...

[NOTIFICATIONS] Email sent. SMS sent.
============================================================
```

---

## Testing the System

### Unit Test Example

```python
import unittest
from datetime import date, timedelta

class TestEmailNotifications(unittest.TestCase):
    
    def test_send_borrow_email(self):
        """Test borrowing email sending"""
        result = send_email(
            email_to='test@example.com',
            student_name='Test Student',
            notification_type='borrow',
            book_details={
                'title': 'Test Book',
                'author': 'Test Author',
                'category': 'Test',
                'book_id': 1
            },
            issue_date=date.today(),
            due_date=date.today() + timedelta(days=14)
        )
        self.assertTrue(result)
    
    def test_send_return_email_no_fine(self):
        """Test return email with no fine"""
        result = send_email(
            email_to='test@example.com',
            student_name='Test Student',
            notification_type='return',
            book_details={
                'title': 'Test Book',
                'author': 'Test Author',
                'category': 'Test',
                'book_id': 1
            },
            return_date=date.today(),
            fine_amount=0
        )
        self.assertTrue(result)
    
    def test_send_return_email_with_fine(self):
        """Test return email with fine"""
        result = send_email(
            email_to='test@example.com',
            student_name='Test Student',
            notification_type='return',
            book_details={
                'title': 'Test Book',
                'author': 'Test Author',
                'category': 'Test',
                'book_id': 1
            },
            return_date=date.today(),
            fine_amount=25.00
        )
        self.assertTrue(result)
```

---

## Logging & Debugging

### Enable Debug Logging

```python
import logging

# Set to DEBUG for verbose output
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Check logs for:
logger.debug("Email validation passed")
logger.info("Email sent successfully")
logger.warning("Email failed but process continued")
logger.error("Email error with details")
```

### View Email Logs

```bash
# Monitor real-time logs
tail -f app.log | grep EMAIL

# See all email operations
grep "EMAIL" app.log

# See specific student emails
grep "EMAIL.*student@example.com" app.log
```

---

## Performance Considerations

### Email Sending Speed
- Typical: 2-5 seconds per email
- Network dependent
- Async recommended for batch emails

### Database Impact
- Minimal: 3-4 SELECT queries per notification
- Indexed columns: `students.id`, `books.book_id`, `issued_books.student_id`
- No performance degradation expected

### SMTP Rate Limits
- Gmail: ~100 emails per day (free account)
- Business Gmail: ~10,000+ emails per day
- Consider mailing service providers for high volume

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-26 | Initial unified email system |

---

## Support & Troubleshooting

For issues:
1. Check console output for error messages
2. Review application logs
3. Verify MySQL database connectivity
4. Confirm `.env` file configuration
5. Test email sending separately
6. Contact support with error logs

---

**Last Updated:** February 26, 2026  
**Status:** Production Ready
