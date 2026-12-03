# Task Management Application

This is a simple task manager project made with Python Flask, SQLite, HTML, and CSS. It is suitable for a college project and can be run locally.

## Main features
- Create an account and log in
- Add, edit, and delete tasks
- Set a due date and priority
- Update task status
- View all tasks or filter by status
- Each user can see only their own tasks

## How to run it on Windows

1. Install Python and VS Code.
2. Extract the project ZIP file.
3. Open the project folder in VS Code.
4. Open **Terminal → New Terminal**.
5. Create a virtual environment:
   ```powershell
   py -m venv venv
   ```
6. Activate it:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks the command, run:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate.ps1
   ```
7. Install Flask:
   ```powershell
   pip install -r requirements.txt
   ```
8. Start the application:
   ```powershell
   python app.py
   ```
9. Open `http://127.0.0.1:5000` in your browser and create an account.

The `tasks.db` database file is created automatically when the application starts.

## Note
This is a learning project. Before deploying it publicly, replace the development secret key in `app.py`, turn off debug mode, and use a production server.
