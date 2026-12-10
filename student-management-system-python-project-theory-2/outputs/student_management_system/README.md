# Student Management System

A polished desktop student record manager built with Python, Tkinter, and SQLite. It includes a dashboard, searchable and sortable student directory, course filters, attendance recording, and CSV export.

## Requirements

- Python 3.10 or newer
- Tkinter (included with most Windows and macOS Python installations; on some Linux distributions install the `python3-tk` package)

No third-party Python packages are required.

## Run

Open a terminal in this folder and run:

```bash
python main.py
```

The application creates `students.db` in this folder the first time it runs. Keep that file to preserve records; copy it while the app is closed to make a backup.

## Use

1. Enter full name, age, gender, and course. Email and phone are optional.
2. Choose **Add student** to register the student. IDs begin at 1 and increase for each new student.
3. Select a row to load its details into the form. Edit the values and choose **Save changes**.
4. Search by student ID, name, course, email, or phone. Use the course filter to narrow the directory. Click a table heading to sort by that column.
5. Select a row and choose **Mark attendance** to record Present or Absent for a date. Saving the same student's attendance for the same date updates that entry.
6. Choose **Export CSV** to export the currently filtered directory.
7. Select a row and choose **Delete** to remove it after confirming. Its attendance history is removed with it.

The dashboard shows enrolled students, active courses, and today's present count. Input checks require the main fields, an age from 1 to 120, and a valid email format when an email is provided. Attendance records use ISO dates (`YYYY-MM-DD`).

## Screenshots and walkthrough

The `images` folder contains dashboard, selected-student, and attendance-dialog screenshots. The `videos` folder contains a short MJPEG AVI walkthrough and an animated GIF preview. These visuals use fictional demo records.
