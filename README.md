# Smart Library Management System with Face Recognition

A complete, production-ready AI-powered library management system featuring advanced face recognition for secure authentication, comprehensive book management, student dashboards, and powerful admin analytics.

## 🌟 Features

### Student Features
- **Face Recognition Login**: Secure facial authentication using OpenCV and face_recognition library
- **Face Registration**: Register multiple face samples with duplicate detection
- **Book Management**: Search, issue, and return books
- **Automatic Fine Calculation**: ₹5 per day for overdue books
- **Book History**: View complete borrowing history with return dates and fines
- **Due Date Alerts**: Visual indicators for overdue and due soon books
- **Profile Management**: View and manage student information
- **Attendance Tracking**: Automatic login history via face recognition

### Admin Features
- **Admin Dashboard**: Comprehensive overview with statistics
- **Book Management**: Add, edit, delete books with quantity tracking
- **Student Management**: View all registered students
- **Issued Books Tracking**: Monitor all current book issuances
- **Overdue Books Management**: Track and manage overdue books
- **Analytics Dashboard**: 
  - Most borrowed books chart
  - Books by category distribution
  - Monthly issue statistics
- **Attendance Logs**: Detailed login history with timestamps
- **Username/Password Authentication**: Secure admin access

### System Features
- **Modern UI Design**: Glassmorphism design with gradient themes
- **Responsive Layout**: Works on desktop, tablet, and mobile devices
- **Session Management**: Automatic logout after inactivity
- **Role-Based Access Control**: Student and Admin roles
- **Input Validation**: Comprehensive form validation
- **Error Handling**: User-friendly error messages
- **Database Optimization**: MySQL with proper indexing and views
- **Security**: Secure database queries, HTTPS ready

## 📋 System Requirements

- Python 3.7+
- MySQL 5.7+
- Modern Web Browser (Chrome, Firefox, Safari, Edge)
- Webcam for face recognition
- Good lighting for face recognition accuracy

## 🚀 Installation & Setup

### 1. Clone/Download Project
```bash
cd d:\projectLB
```

### 2. Create Virtual Environment (Recommended)
```bash
python -m venv venv
```

### 3. Activate Virtual Environment
```bash
# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 4. Install Python Dependencies
```bash
pip install -r requirements.txt
```

**Note**: For Windows, you may need to install dlib first:
```bash
pip install dlib-19.24.0
```

### 5. Setup MySQL Database

#### Option 1: Using MySQL Workbench or Command Line
```bash
# Start MySQL Service
# Windows
net start MySQL80

# macOS
mysql.server start

# Linux
sudo systemctl start mysql
```

#### Option 2: Import Database Schema
```bash
mysql -u root -p < database.sql
```

Or manually:
1. Create database: `CREATE DATABASE library_system;`
2. Run all SQL commands from [database.sql](database.sql)

### 6. Configure Database Connection

Edit `app.py` and update database credentials:
```python
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'your_password'
app.config['MYSQL_DB'] = 'library_system'
```

### 7. Run Flask Application
```bash
python app.py
```

The application will be available at: `http://127.0.0.1:5000`

## 🔐 Default Credentials

### Student
- **Registration**: New students can register with face recognition
- **Login**: Use face recognition for automatic login

### Admin
- **Username**: `admin`
- **Password**: `admin123`

**⚠️ Security Warning**: Change admin password in production!

## 📁 Project Structure

```
projectLB/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── database.sql                    # MySQL database schema
├── templates/                      # HTML templates
│   ├── base.html                  # Base template with navigation
│   ├── index.html                 # Home page
│   ├── register_face.html         # Face registration
│   ├── login_face.html            # Face login
│   ├── student_dashboard.html     # Student dashboard
│   ├── admin_login.html           # Admin login
│   ├── admin_dashboard.html       # Admin dashboard
│   ├── 404.html                   # 404 error page
│   └── 500.html                   # 500 error page
├── static/                         # Static files
│   ├── css/
│   │   └── style.css              # Main stylesheet
│   ├── js/
│   │   └── script.js              # Main JavaScript
│   └── uploads/                   # Temporary image uploads
└── face_data/                      # Face encoding storage
```

## 🎯 How to Use

### Student Registration
1. Go to Home Page
2. Click "New Registration"
3. Fill in student details
4. Start camera and capture face photo
5. Click "Complete Registration"
6. Use face login to access dashboard

### Student Dashboard
1. **My Profile**: View student information
2. **Issue Books**: Search and issue books (14-day duration)
3. **Issued Books**: View, manage, and return books
4. **Book History**: View past borrowing records
5. **Fine Calculation**: Automatic fine display (₹5/day overdue)

### Admin Dashboard
1. **Analytics**: View charts and statistics
2. **Books Management**: Add, edit, delete books
3. **Students**: View registered students
4. **Issued Books**: Track active book issuances
5. **Overdue Books**: Manage late returns
6. **Attendance**: View login history

## 🔧 Configuration

### Session Timeout
Edit in `app.py`:
```python
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)
```

### Face Recognition Tolerance
Edit in `app.py`:
```python
tolerance=0.6  # Lower value = stricter matching (0.6 recommended)
```

### Book Issue Duration
Edit in `app.py`:
```python
due_date = issue_date + timedelta(days=14)  # Change 14 to desired days
```

### Fine Amount
Edit in `app.py`:
```python
fine_amount = days_overdue * 5  # Change 5 to desired rupee amount
```

## 📱 API Endpoints

### Face Recognition
- `POST /register-face` - Register student with face
- `POST /login-face` - Login using face recognition

### Student Operations
- `GET /student-dashboard` - Student dashboard
- `GET /api/search-books` - Search books
- `POST /api/issue-book` - Issue a book
- `POST /api/return-book` - Return a book

### Admin Operations
- `GET /admin-dashboard` - Admin dashboard
- `GET /api/admin/students` - Get all students
- `GET /api/admin/overdue-books` - Get overdue books
- `GET /api/admin/attendance-logs` - Get attendance logs
- `POST /api/admin/add-book` - Add new book
- `PUT /api/admin/update-book/<id>` - Update book
- `DELETE /api/admin/delete-book/<id>` - Delete book
- `GET /api/chart-data` - Get analytics data

## 🎨 UI/UX Features

- **Modern Gradient Theme**: Purple and blue gradients
- **Glassmorphism Design**: Frosted glass card effects
- **Responsive Bootstrap Layout**: Mobile-first design
- **FontAwesome Icons**: Professional icon library
- **Smooth Animations**: Fade, slide, and pulse effects
- **Dark Mode Ready**: Easy to adapt for dark theme
- **Accessibility**: WCAG compliant

## 🛡️ Security Features

- **Session Management**: Secure session handling
- **Input Validation**: Client and server-side validation
- **SQL Injection Prevention**: Parameterized queries
- **CSRF Protection**: Flask built-in protection
- **Password Security**: Ready for bcrypt integration
- **Face Duplicate Detection**: Prevent duplicate registrations
- **Auto Logout**: Inactivity timeout
- **Role-Based Access**: Student and Admin roles

## 🐛 Troubleshooting

### Camera Not Working
- Check browser camera permissions
- Ensure webcam is connected and working
- Try different browser (Chrome recommended)

### Face Recognition Not Working
- Ensure good lighting conditions
- Position face clearly in frame
- Remove sunglasses/obstacles
- Try registering again with better photos

### Database Connection Error
- Verify MySQL is running
- Check database credentials in `app.py`
- Ensure database and tables are created
- Check MySQL user permissions

### Module Import Error
- Make sure virtual environment is activated
- Reinstall requirements: `pip install -r requirements.txt`
- For dlib issues on Windows: download pre-built wheels

## 📊 Database Schema

### Students Table
- `id` - Primary Key
- `student_name`, `register_no`, `department`
- `email`, `phone`
- `face_encoding` - Stored face data (BLOB)
- Timestamps for creation and updates

### Books Table
- `book_id` - Primary Key
- `title`, `author`, `category`
- `quantity`, `available_quantity`
- ISBN, description, published year

### Issued_Books Table
- `issue_id` - Primary Key
- `student_id`, `book_id` - Foreign Keys
- `issue_date`, `due_date`, `return_date`
- `fine_amount`
- `is_returned` - Boolean flag

### Attendance Table
- `attendance_id` - Primary Key
- `student_id` - Foreign Key
- `login_time`, `login_date`
- `login_type` - Authentication method

## 🚀 Deployment

### Production Checklist
- [ ] Change Flask debug mode to False
- [ ] Set strong SECRET_KEY
- [ ] Update admin password
- [ ] Configure HTTPS/SSL
- [ ] Use production WSGI server (Gunicorn, uWSGI)
- [ ] Enable database backups
- [ ] Configure email notifications
- [ ] Set up proper logging
- [ ] Test on multiple browsers
- [ ] Set up environment variables

### Deployment on AWS/Heroku
```bash
# Use Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Use environment variables
export FLASK_ENV=production
export MYSQL_HOST=your_db_host
export MYSQL_USER=your_user
export MYSQL_PASSWORD=your_password
```

## 📝 Code Documentation

All code files include comprehensive comments explaining:
- Function purposes and parameters
- Database operations
- Security considerations
- Business logic

## 🤝 Contributing

To improve this system:
1. Test thoroughly
2. Document changes
3. Follow PEP 8 for Python
4. Use meaningful variable names
5. Add comments for complex logic

## 📄 License

This project is provided as-is for educational and commercial use.

## 📧 Support

For issues, questions, or suggestions:
- Check documentation first
- Review troubleshooting section
- Check browser console for errors
- Verify all dependencies are installed

## 🎓 Learning Resources

- OpenCV Documentation: https://docs.opencv.org
- face_recognition: https://github.com/ageitgey/face_recognition
- Flask Documentation: https://flask.palletsprojects.com
- Bootstrap Documentation: https://getbootstrap.com
- MySQL Documentation: https://dev.mysql.com/doc

## 📈 Future Enhancements

- [ ] Email notifications for due books
- [ ] SMS alerts for overdue books
- [ ] Advanced analytics and reporting
- [ ] Multiple admin accounts
- [ ] Book recommendation engine
- [ ] QR code for quick book lookup
- [ ] Mobile application (Flutter/React Native)
- [ ] Two-factor authentication
- [ ] Integration with email service
- [ ] Export reports to PDF

## ⚠️ Important Notes

1. **Face Recognition Accuracy**: Depends on image quality and lighting
2. **Database Backup**: Regularly backup your MySQL database
3. **Updates**: Keep libraries updated for security patches
4. **Testing**: Test thoroughly before deploying to production
5. **Privacy**: Follow local privacy regulations for storing biometric data

---

**Version**: 1.0.0
**Last Updated**: 2026
**System Status**: Production Ready

Enjoy your Smart Library Management System! 📚✨
