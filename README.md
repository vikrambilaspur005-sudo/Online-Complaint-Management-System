# Online Complaint Management System

A web-based complaint management application built with **Python, Flask, and SQLite** for users to submit and track complaints and for administrators to review and update them.

## Features

- User registration and login
- User dashboard and profile management
- Submit complaints with category, priority, description, and an attachment
- Search complaints and view their status
- Delete complaints while they are pending
- Admin dashboard with complaint statistics
- Admin search and filtering
- Update complaint status: Pending, In Progress, or Resolved
- Add administrator replies
- SQLite database storage
- Responsive interface with a locally stored background image

## Technology Stack

- Python 3
- Flask
- SQLite
- HTML and CSS

## Project Structure

```text
Online-Complaint-Management-System/
├── app.py
├── requirements.txt
├── static/
│   ├── nature.jpg
│   └── style.css
└── templates/
    ├── admin.html
    ├── complaint.html
    ├── dashboard.html
    ├── home.html
    ├── layout.html
    ├── login.html
    ├── profile.html
    └── register.html
```

## Setup on Windows

1. Install Python 3.
2. Open this project folder in VS Code.
3. Create and activate a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Set a strong session secret before running the application. In PowerShell, for the current terminal session:

   ```powershell
   $env:SECRET_KEY = "replace-with-a-long-random-secret"
   ```

6. Start the application:

   ```bash
   python app.py
   ```

7. Open http://127.0.0.1:5000 in your browser.

## Important Security Notes

- The application requires a strong, private `SECRET_KEY` in its environment when used beyond local development. Do not commit secrets to GitHub.
- Do not upload SQLite database files, user records, complaint attachments, or personal information.
- The current source should be reviewed and hardened before public deployment. In particular, configure an administrator account securely, use password hashing for all accounts, validate and safely store uploaded files, and disable Flask debug mode outside local development.
- No default administrator credentials are published in this repository. Configure administrator access privately before use.

## Academic Context

Developed as an Applied Software Engineering project.

## Future Improvements

- Add CSRF protection and stronger input validation
- Improve upload filename handling and file-size limits
- Add automated tests
- Add deployment configuration and production server guidance
