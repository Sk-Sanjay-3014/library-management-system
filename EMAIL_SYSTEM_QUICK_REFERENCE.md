# Email Notification System - Quick Reference Guide

## Overview
A unified email notification system that sends professional HTML emails for book borrowing and returning.

---

## 🚀 Quick Start

### Step 1: Configure Environment Variables
Create/update `.env` file in project directory:

```env
LIBRARY_EMAIL=your-email@gmail.com
LIBRARY_PASSWORD=your-app-password
LIBRARY_SENDER_NAME=Smart Library Management System
LIBRARY_PHONE=+91-XXXX-XXXX
LIBRARY_EMAIL_SUPPORT=support@library.edu
LIBRARY_ADDRESS=Smart Library, Your Institution, Your City
```

### Step 2: Setup Gmail
1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable 2-Factor Authentication
3. Create [App Password](https://myaccount.google.com/apppasswords)
4. Use App Password in `.env` file

### Step 3: Test the System
```bash
# Borrow a book
curl -X POST http://localhost:5000/api/issue-book \
  -H "Content-Type: application/json" \
  -d '{"book_id": 1}' \
  -b "session_cookie"

# Return a book
curl -X POST http://localhost:5000/api/return-book \
  -H "Content-Type: application/json" \
  -d '{"issue_id": 1}' \
  -b "session_cookie"
```

---

## 📧 Email System Functions

### Send Email (Unified Function)
```python
send_email(
    email_to='student@example.com',
    student_name='John Doe',
    notification_type='borrow',  # or 'return'
    book_details={
        'title': 'Python Programming',
        'author': 'Guido van Rossum',
        'category': 'Programming',
        'book_id': 1
    },
    issue_date=date(2026, 2, 26),  # For borrow
    due_date=date(2026, 3, 12),    # For borrow
    return_date=date(2026, 3, 1),  # For return
    fine_amount=15.00              # For return
)
```

---

## 📨 Email Types

### 1. Book Borrowing Email
**Triggered:** When student borrows a book  
**Contains:**
- Book details (title, author, category)
- Issue date
- Due date (14 days from issue)
- Late fine policy (₹5/day)
- Library contact information

**Template:** Professional blue gradient header

### 2. Book Return Confirmation Email
**Triggered:** When student returns a book  
**Contains:**
- Book details (title, author, category)
- Return date
- Fine amount (if applicable)
- Thank you message
- Library contact information

**Template:** Professional green success header

---

## 🔧 Routes Integrated

### `/api/issue-book` (POST)
- **When:** Student borrows a book
- **Email:** Borrowing notification
- **Sends:** Due date, fine policy
- **Database:** Fetches student & book details

### `/api/return-book` (POST)
- **When:** Student returns a book
- **Email:** Return confirmation
- **Sends:** Fine information (if any)
- **Database:** Fetches student & book details

---

## 💾 Database Queries

### Fetch Student Email
```sql
SELECT id, student_name, email, phone FROM students WHERE id = %s
```

### Fetch Book Details
```sql
SELECT book_id, title, author, category FROM books WHERE book_id = %s
```

### Fetch Issue Details
```sql
SELECT * FROM issued_books WHERE issue_id = %s AND student_id = %s
```

---

## ⚠️ Fine Calculation

**Formula:** `(return_date - due_date) × ₹5`

**Examples:**
- Return 2 days late: 2 × ₹5 = ₹10
- Return on time: ₹0
- Return 5 days late: 5 × ₹5 = ₹25

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Gmail authentication fails | Use App Password, not regular password |
| Emails not sending | Check `.env` file, verify Gmail SMTP settings |
| Wrong book details in email | Verify `books` table in MySQL |
| Wrong student email | Check `students.email` in MySQL |
| Fine not showing in email | Verify due_date and return_date are correct |

---

## 📋 Email Template Features

### Borrowing Email Structure
```
Header: 📚 Book Borrowed Successfully
Content:
  - Personal greeting
  - Book details table
  - Due date (highlighted in red)
  - Late return policy (yellow box)
  - Contact information
Footer: Automated notification message
```

### Return Email Structure
```
Header: ✓ Book Returned Successfully
Content:
  - Personal greeting
  - Book details table
  - Fine information (₹ or no fine)
  - Thank you message
  - Contact information
Footer: Automated notification message
```

---

## 📊 Supported Features

✅ HTML + Plain Text emails  
✅ Email validation  
✅ MX record verification  
✅ Gmail SMTP TLS encryption  
✅ Error handling & logging  
✅ Database integration  
✅ Fine calculation  
✅ Professional styling  
✅ Responsive design  
✅ Mobile-friendly  

---

## 🔐 Security Features

- Email address validation
- MX record verification
- TLS encryption for SMTP
- Error logging without sensitive data
- Secure credential management via `.env`
- Transaction-based database updates

---

## 📚 Database Tables Used

| Table | Columns Used |
|-------|--------------|
| students | id, student_name, email, phone |
| books | book_id, title, author, category |
| issued_books | All columns for full tracking |

---

## 💡 Best Practices

1. **Always use App Password** from Gmail, not regular password
2. **Test with your email first** before deployment
3. **Configure all environment variables** before running
4. **Check logs** if emails fail to send
5. **Verify MX records** for recipient domains
6. **Update book details** in database to ensure accuracy
7. **Keep SMTP credentials secure** in `.env` file

---

## 📞 Support

**If emails fail:**
1. Check application console for error messages
2. Review `.env` file for missing configuration
3. Verify Gmail App Password is correct
4. Check database connectivity
5. Review system logs in `app.log`

---

## Version Information
- **Created:** February 26, 2026
- **Status:** Production Ready
- **Python Version:** 3.x
- **Flask Version:** 3.1.2

---

## Quick Configuration Checklist

- [ ] `.env` file created
- [ ] `LIBRARY_EMAIL` set
- [ ] `LIBRARY_PASSWORD` (App Password) set
- [ ] `LIBRARY_PHONE` configured
- [ ] `LIBRARY_EMAIL_SUPPORT` configured
- [ ] `LIBRARY_ADDRESS` configured
- [ ] Gmail 2FA enabled
- [ ] Gmail App Password created
- [ ] Test email sending
- [ ] Database verified
