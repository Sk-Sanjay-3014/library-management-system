-- Smart Library Management System Database Schema
-- Created for AI-Based Face Recognition Library Management

-- Create Database
CREATE DATABASE IF NOT EXISTS library_system;
USE library_system;

-- Students Table - Stores student information and face encodings
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL,
    register_no VARCHAR(50) UNIQUE NOT NULL,
    department VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(15),
    face_encoding LONGBLOB NOT NULL,
    face_registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_register_no (register_no),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Books Table - Stores book information
CREATE TABLE IF NOT EXISTS books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    author VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    isbn VARCHAR(20),
    total_quantity INT DEFAULT 1,
    available_quantity INT DEFAULT 1,
    description TEXT,
    published_year INT,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_title (title),
    INDEX idx_category (category),
    INDEX idx_isbn (isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Issued Books Table - Tracks book issuance and returns
CREATE TABLE IF NOT EXISTS issued_books (
    issue_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    book_id INT NOT NULL,
    issue_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    due_date DATE NOT NULL,
    return_date DATE NULL,
    fine_amount DECIMAL(10, 2) DEFAULT 0.00,
    is_returned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE CASCADE,
    INDEX idx_student_id (student_id),
    INDEX idx_book_id (book_id),
    INDEX idx_return_date (return_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Attendance Table - Logs student login/attendance with face recognition
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    logout_time TIMESTAMP NULL,
    login_date DATE NOT NULL,
    login_type VARCHAR(20) DEFAULT 'face_recognition',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    INDEX idx_student_id (student_id),
    INDEX idx_login_date (login_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Admin Users Table - Stores admin credentials
CREATE TABLE IF NOT EXISTS admin_users (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100) NOT NULL,
    full_name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Notifications Table - Stores due book notifications
CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    issue_id INT NOT NULL,
    notification_type VARCHAR(50) DEFAULT 'due_book',
    message TEXT,
    is_sent BOOLEAN DEFAULT FALSE,
    sent_date TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (issue_id) REFERENCES issued_books(issue_id) ON DELETE CASCADE,
    INDEX idx_student_id (student_id),
    INDEX idx_is_sent (is_sent)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert default admin user (username: admin, password: admin123)
-- Note: In production, use bcrypt or similar for password hashing
INSERT INTO admin_users (username, password, email, full_name) 
VALUES ('admin', 'admin123', 'admin@library.com', 'System Administrator');

-- Insert sample books
INSERT INTO books (title, author, category, isbn, total_quantity, available_quantity, description, published_year) VALUES
('The Great Gatsby', 'F. Scott Fitzgerald', 'Fiction', '978-7432', 5, 5, 'A novel about the American Dream', 1925),
('To Kill a Mockingbird', 'Harper Lee', 'Fiction', '978-0061', 4, 4, 'A gripping tale of racial injustice', 1960),
('1984', 'George Orwell', 'Fiction', '978-0451', 3, 3, 'A dystopian social science fiction novel', 1949),
('Python Programming', 'Mark Lutz', 'Technical', '978-1449', 6, 6, 'Learn Python programming from basics', 2013),
('Database Design', 'C. J. Date', 'Technical', '978-0133', 3, 3, 'Guide to database design principles', 2015),
('The Catcher in the Rye', 'J.D. Salinger', 'Fiction', '978-0316', 2, 2, 'A coming-of-age novel', 1951),
('Pride and Prejudice', 'Jane Austen', 'Fiction', '978-0199', 4, 4, 'A romantic novel about love and marriage', 1813),
('Data Science Handbook', 'Jake VanderPlas', 'Technical', '978-1491', 5, 5, 'Essential tools and techniques for data science', 2016),
('The Hobbit', 'J.R.R. Tolkien', 'Fantasy', '978-0547', 3, 3, 'An adventure novel', 1937),
('Clean Code', 'Robert C. Martin', 'Technical', '978-0132', 4, 4, 'Writing clean and maintainable code', 2008);

-- Create stored procedure to calculate fine for overdue books
DELIMITER //
CREATE PROCEDURE CalculateFine(IN issue_id_param INT)
BEGIN
    DECLARE due_date_val DATE;
    DECLARE days_overdue INT;
    DECLARE fine_amount_calc DECIMAL(10, 2);
    
    SELECT due_date INTO due_date_val FROM issued_books WHERE issue_id = issue_id_param;
    
    IF due_date_val < CURDATE() AND (SELECT is_returned FROM issued_books WHERE issue_id = issue_id_param) = FALSE THEN
        SET days_overdue = DATEDIFF(CURDATE(), due_date_val);
        SET fine_amount_calc = days_overdue * 5;
        UPDATE issued_books SET fine_amount = fine_amount_calc WHERE issue_id = issue_id_param;
    END IF;
END //
DELIMITER ;

-- Create view for overdue books
CREATE VIEW overdue_books AS
SELECT 
    ib.issue_id,
    ib.student_id,
    s.student_name,
    s.register_no,
    b.title,
    b.book_id,
    ib.issue_date,
    ib.due_date,
    DATEDIFF(CURDATE(), ib.due_date) as days_overdue,
    DATEDIFF(CURDATE(), ib.due_date) * 5 as calculated_fine
FROM issued_books ib
JOIN students s ON ib.student_id = s.id
JOIN books b ON ib.book_id = b.book_id
WHERE ib.is_returned = FALSE AND ib.due_date < CURDATE();

-- Create view for book statistics
CREATE VIEW book_statistics AS
SELECT 
    b.book_id,
    b.title,
    b.author,
    COUNT(DISTINCT ib.issue_id) as total_issued,
    SUM(CASE WHEN ib.is_returned = FALSE THEN 1 ELSE 0 END) as currently_issued,
    b.available_quantity
FROM books b
LEFT JOIN issued_books ib ON b.book_id = ib.book_id
GROUP BY b.book_id, b.title, b.author, b.available_quantity;
