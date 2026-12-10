"""Student Management System — a polished Tkinter and SQLite desktop app."""

from __future__ import annotations

import csv
import re
import sqlite3
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


APP_TITLE = "CampusDesk | Student Management"
DB_PATH = Path(__file__).with_name("students.db")
COLORS = {
    "background": "#F3F6FB", "surface": "#FFFFFF", "ink": "#172B4D",
    "muted": "#72809A", "blue": "#315EFB", "blue_dark": "#2449D8",
    "border": "#E4EAF3", "green": "#138A68", "red": "#C74755",
    "pale_blue": "#EEF3FF", "pale_green": "#EAF7F2", "pale_gold": "#FFF5E3",
}


class StudentDatabase:
    def __init__(self, path: Path = DB_PATH) -> None:
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL, age INTEGER NOT NULL, gender TEXT NOT NULL,
                course TEXT NOT NULL, email TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT ''
            )"""
        )
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS attendance (
                attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
                attendance_date TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Present','Absent')),
                UNIQUE(student_id, attendance_date)
            )"""
        )
        self.connection.commit()

    def all(self, search: str = "", course: str = "All courses", sort: str = "student_id", descending: bool = True) -> list[sqlite3.Row]:
        allowed = {"student_id", "full_name", "age", "gender", "course", "email", "phone"}
        sort = sort if sort in allowed else "student_id"
        sql = "SELECT * FROM students WHERE 1=1"
        params: list[object] = []
        term = search.strip()
        if term:
            if term.isdecimal():
                sql += " AND (student_id=? OR full_name LIKE ? OR course LIKE ? OR email LIKE ?)"
                params.extend((int(term), f"%{term}%", f"%{term}%", f"%{term}%"))
            else:
                sql += " AND (full_name LIKE ? OR course LIKE ? OR email LIKE ? OR phone LIKE ?)"
                params.extend([f"%{term}%"] * 4)
        if course != "All courses":
            sql += " AND course=?"
            params.append(course)
        sql += f" ORDER BY {sort} {'DESC' if descending else 'ASC'}"
        return list(self.connection.execute(sql, params))

    def add(self, values: tuple[str, int, str, str, str, str]) -> None:
        self.connection.execute("INSERT INTO students (full_name,age,gender,course,email,phone) VALUES (?,?,?,?,?,?)", values)
        self.connection.commit()

    def update(self, student_id: int, values: tuple[str, int, str, str, str, str]) -> None:
        self.connection.execute("UPDATE students SET full_name=?,age=?,gender=?,course=?,email=?,phone=? WHERE student_id=?", (*values, student_id))
        self.connection.commit()

    def delete(self, student_id: int) -> None:
        self.connection.execute("DELETE FROM students WHERE student_id=?", (student_id,))
        if self.connection.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
            # SQLite AUTOINCREMENT remembers deleted IDs; an empty roster starts again at 1.
            self.connection.execute("DELETE FROM sqlite_sequence WHERE name='students'")
        self.connection.commit()

    def courses(self) -> list[str]:
        return [row[0] for row in self.connection.execute("SELECT DISTINCT course FROM students ORDER BY course COLLATE NOCASE")]

    def stats(self) -> tuple[int, int, int]:
        total = self.connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        courses = self.connection.execute("SELECT COUNT(DISTINCT course) FROM students").fetchone()[0]
        today = date.today().isoformat()
        present = self.connection.execute("SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status='Present'", (today,)).fetchone()[0]
        return total, courses, present

    def mark_attendance(self, student_id: int, day: str, status: str) -> None:
        self.connection.execute(
            "INSERT INTO attendance (student_id,attendance_date,status) VALUES (?,?,?) "
            "ON CONFLICT(student_id,attendance_date) DO UPDATE SET status=excluded.status",
            (student_id, day, status),
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()


class StudentManagementApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.db = StudentDatabase()
        self.selected_id: int | None = None
        self.sort_column, self.sort_descending = "student_id", True
        root.title(APP_TITLE)
        root.geometry("1260x820")
        root.minsize(980, 700)
        root.configure(bg=COLORS["background"])
        self._configure_style()
        self._build_ui()
        self.refresh_table()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=COLORS["background"])
        style.configure("Card.TFrame", background=COLORS["surface"])
        style.configure("TLabel", background=COLORS["background"], foreground=COLORS["ink"], font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=COLORS["surface"], foreground=COLORS["ink"], font=("Segoe UI", 10))
        style.configure("Muted.TLabel", foreground=COLORS["muted"], font=("Segoe UI", 9))
        style.configure("Eyebrow.TLabel", foreground=COLORS["blue"], font=("Segoe UI", 9, "bold"))
        style.configure("Heading.TLabel", font=("Segoe UI", 22, "bold"), foreground=COLORS["ink"])
        style.configure("Section.TLabel", background=COLORS["surface"], font=("Segoe UI", 13, "bold"), foreground=COLORS["ink"])
        style.configure("StatValue.TLabel", background=COLORS["surface"], font=("Segoe UI", 22, "bold"), foreground=COLORS["ink"])
        style.configure("TEntry", padding=(9, 8), fieldbackground="#FBFCFE", bordercolor=COLORS["border"])
        style.configure("TCombobox", padding=(8, 7), fieldbackground="#FBFCFE", bordercolor=COLORS["border"])
        style.configure("TButton", padding=(11, 8), background="#EDF1F7", foreground=COLORS["ink"], font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("TButton", background=[("active", "#E2E8F2")])
        style.configure("Primary.TButton", background=COLORS["blue"], foreground="white")
        style.map("Primary.TButton", background=[("active", COLORS["blue_dark"])], foreground=[("active", "white")])
        style.configure("Danger.TButton", background="#FFF0F0", foreground=COLORS["red"])
        style.configure("Treeview", rowheight=35, background="white", fieldbackground="white", foreground=COLORS["ink"], font=("Segoe UI", 9), borderwidth=0)
        style.configure("Treeview.Heading", background="#F6F8FC", foreground=COLORS["muted"], font=("Segoe UI", 9, "bold"), padding=(9, 10), relief="flat")
        style.map("Treeview", background=[("selected", COLORS["pale_blue"])], foreground=[("selected", COLORS["ink"])])

    def _card(self, parent: tk.Widget, **kwargs: object) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=kwargs.pop("padding", 18))
        return frame

    def _build_ui(self) -> None:
        shell = ttk.Frame(self.root, padding=(30, 25, 30, 22))
        shell.pack(fill="both", expand=True)

        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 18))
        titlebox = ttk.Frame(header)
        titlebox.pack(side="left")
        ttk.Label(titlebox, text="STUDENT ADMINISTRATION", style="Eyebrow.TLabel").pack(anchor="w", pady=(0, 5))
        ttk.Label(titlebox, text="Good morning, Administrator", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(titlebox, text="Manage your student community from one clear workspace.", style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        ttk.Label(header, text="●  LOCAL DATABASE", foreground=COLORS["green"], background=COLORS["pale_green"], padding=(12, 8), font=("Segoe UI", 9, "bold")).pack(side="right", anchor="n", pady=10)

        stats = ttk.Frame(shell)
        stats.pack(fill="x", pady=(0, 17))
        self.stat_vars = [tk.StringVar(value="0") for _ in range(3)]
        stat_data = (("ENROLLED STUDENTS", "👥", "#EEF3FF"), ("ACTIVE COURSES", "📚", "#EAF7F2"), ("PRESENT TODAY", "✓", "#FFF5E3"))
        for i, (label, icon, tint) in enumerate(stat_data):
            card = self._card(stats, padding=(17, 15))
            card.pack(side="left", fill="x", expand=True, padx=(0 if i == 0 else 8, 8 if i < 2 else 0))
            top = ttk.Frame(card, style="Card.TFrame")
            top.pack(fill="x")
            ttk.Label(top, text=label, style="Muted.TLabel", background=COLORS["surface"]).pack(side="left")
            ttk.Label(top, text=icon, background=tint, foreground=COLORS["blue"], padding=(7, 3), font=("Segoe UI", 12, "bold")).pack(side="right")
            ttk.Label(card, textvariable=self.stat_vars[i], style="StatValue.TLabel").pack(anchor="w", pady=(7, 0))

        form = self._card(shell, padding=(18, 15))
        form.pack(fill="x", pady=(0, 16))
        form_header = ttk.Frame(form, style="Card.TFrame")
        form_header.pack(fill="x", pady=(0, 12))
        ttk.Label(form_header, text="Student profile", style="Section.TLabel").pack(side="left")
        ttk.Label(form_header, text="Required fields marked with *", style="Muted.TLabel", background=COLORS["surface"]).pack(side="right")

        self.vars = {key: tk.StringVar() for key in ("name", "age", "gender", "course", "email", "phone")}
        fields = (("Full name *", "name"), ("Age *", "age"), ("Gender *", "gender"), ("Course *", "course"), ("Email address", "email"), ("Phone number", "phone"))
        fields_frame = ttk.Frame(form, style="Card.TFrame")
        fields_frame.pack(fill="x")
        for col, (label, key) in enumerate(fields):
            cell = ttk.Frame(fields_frame, style="Card.TFrame")
            cell.grid(row=0, column=col, sticky="ew", padx=(0, 10 if col < 5 else 0))
            ttk.Label(cell, text=label, style="Muted.TLabel", background=COLORS["surface"]).pack(anchor="w", pady=(0, 5))
            if key == "gender":
                field = ttk.Combobox(cell, textvariable=self.vars[key], values=("Female", "Male", "Other", "Prefer not to say"), state="readonly")
            else:
                field = ttk.Entry(cell, textvariable=self.vars[key])
            field.pack(fill="x")
            fields_frame.columnconfigure(col, weight=1)

        actions = ttk.Frame(form, style="Card.TFrame")
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="＋  Add student", style="Primary.TButton", command=self.add_student).pack(side="left", padx=(0, 7))
        ttk.Button(actions, text="Save changes", command=self.update_student).pack(side="left", padx=4)
        ttk.Button(actions, text="Clear", command=self.clear_form).pack(side="left", padx=4)
        ttk.Button(actions, text="Delete", style="Danger.TButton", command=self.delete_student).pack(side="left", padx=4)
        ttk.Button(actions, text="Mark attendance", command=self.mark_attendance).pack(side="right")

        records = self._card(shell, padding=(18, 15))
        records.pack(fill="both", expand=True)
        toolbar = ttk.Frame(records, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Label(toolbar, text="Student directory", style="Section.TLabel").pack(side="left")
        ttk.Button(toolbar, text="Export CSV", command=self.export_csv).pack(side="right")
        search_area = ttk.Frame(toolbar, style="Card.TFrame")
        search_area.pack(side="right", padx=(0, 8))
        self.search_var = tk.StringVar()
        search = ttk.Entry(search_area, textvariable=self.search_var, width=25)
        search.pack(side="left", padx=(0, 8))
        search.insert(0, "Search name, ID, course…")
        self.search_placeholder = True
        search.bind("<FocusIn>", self._clear_placeholder)
        search.bind("<FocusOut>", self._restore_placeholder)
        search.bind("<KeyRelease>", lambda _event: self.refresh_table())
        self.course_var = tk.StringVar(value="All courses")
        self.course_filter = ttk.Combobox(search_area, textvariable=self.course_var, values=("All courses",), state="readonly", width=17)
        self.course_filter.pack(side="left")
        self.course_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh_table())

        table_frame = ttk.Frame(records, style="Card.TFrame")
        table_frame.pack(fill="both", expand=True)
        self.columns = ("student_id", "full_name", "age", "gender", "course", "email", "phone")
        self.headings = {"student_id": "ID", "full_name": "STUDENT NAME", "age": "AGE", "gender": "GENDER", "course": "COURSE", "email": "EMAIL", "phone": "PHONE"}
        widths = {"student_id": 55, "full_name": 180, "age": 55, "gender": 125, "course": 150, "email": 210, "phone": 130}
        self.tree = ttk.Treeview(table_frame, columns=self.columns, show="headings", selectmode="browse")
        for col in self.columns:
            self.tree.heading(col, text=self.headings[col], command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=widths[col], minwidth=48, anchor="center" if col in ("student_id", "age") else "w")
        self.tree.tag_configure("odd", background="#FFFFFF")
        self.tree.tag_configure("even", background="#F8FAFD")
        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        bottom = ttk.Frame(records, style="Card.TFrame")
        bottom.pack(fill="x", pady=(10, 0))
        self.status = tk.StringVar(value="Ready")
        ttk.Label(bottom, textvariable=self.status, style="Muted.TLabel", background=COLORS["surface"]).pack(side="left")
        ttk.Label(bottom, text="Tip: select a row to edit or record attendance", style="Muted.TLabel", background=COLORS["surface"]).pack(side="right")

    def _clear_placeholder(self, _event: tk.Event) -> None:
        if self.search_placeholder:
            self.search_var.set("")
            self.search_placeholder = False

    def _restore_placeholder(self, _event: tk.Event) -> None:
        if not self.search_var.get():
            self.search_var.set("Search name, ID, course…")
            self.search_placeholder = True

    def _search_text(self) -> str:
        return "" if self.search_placeholder else self.search_var.get()

    def _refresh_stats(self) -> None:
        for variable, value in zip(self.stat_vars, self.db.stats()):
            variable.set(str(value))
        courses = ["All courses", *self.db.courses()]
        self.course_filter.configure(values=courses)
        if self.course_var.get() not in courses:
            self.course_var.set("All courses")

    def values_from_form(self) -> tuple[str, int, str, str, str, str] | None:
        name, age_text, gender, course, email, phone = (self.vars[key].get().strip() for key in ("name", "age", "gender", "course", "email", "phone"))
        if not name or not age_text or not gender or not course:
            messagebox.showerror("Missing information", "Full name, age, gender, and course are required.", parent=self.root)
            return None
        try:
            age = int(age_text)
        except ValueError:
            messagebox.showerror("Invalid age", "Enter age as a whole number.", parent=self.root)
            return None
        if not 1 <= age <= 120:
            messagebox.showerror("Invalid age", "Age must be between 1 and 120.", parent=self.root)
            return None
        if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            messagebox.showerror("Invalid email", "Enter a valid email address or leave it blank.", parent=self.root)
            return None
        return name, age, gender, course, email, phone

    def add_student(self) -> None:
        values = self.values_from_form()
        if values is None: return
        self.db.add(values)
        self.clear_form()
        self.refresh_table("Student registered successfully.")

    def update_student(self) -> None:
        if self.selected_id is None:
            messagebox.showinfo("Select a student", "Choose a student in the directory first.", parent=self.root)
            return
        values = self.values_from_form()
        if values is None: return
        self.db.update(self.selected_id, values)
        self.clear_form()
        self.refresh_table("Student profile updated.")

    def delete_student(self) -> None:
        if self.selected_id is None:
            messagebox.showinfo("Select a student", "Choose a student in the directory first.", parent=self.root)
            return
        if not messagebox.askyesno("Delete student", f"Permanently delete student ID {self.selected_id}?", parent=self.root): return
        self.db.delete(self.selected_id)
        self.clear_form()
        self.refresh_table("Student and associated attendance records deleted.")

    def mark_attendance(self) -> None:
        if self.selected_id is None:
            messagebox.showinfo("Select a student", "Choose a student in the directory before recording attendance.", parent=self.root)
            return
        row = self.db.connection.execute("SELECT full_name FROM students WHERE student_id=?", (self.selected_id,)).fetchone()
        dialog = tk.Toplevel(self.root)
        dialog.title("Record attendance")
        dialog.configure(bg=COLORS["background"])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        card = ttk.Frame(dialog, style="Card.TFrame", padding=22)
        card.pack(padx=14, pady=14, fill="both", expand=True)
        ttk.Label(card, text="Record attendance", style="Section.TLabel").pack(anchor="w")
        ttk.Label(card, text=f"{row['full_name']}  ·  ID {self.selected_id}", style="Muted.TLabel", background=COLORS["surface"]).pack(anchor="w", pady=(5, 16))
        day_var = tk.StringVar(value=date.today().isoformat())
        status_var = tk.StringVar(value="Present")
        ttk.Label(card, text="Date (YYYY-MM-DD)", style="Muted.TLabel", background=COLORS["surface"]).pack(anchor="w")
        ttk.Entry(card, textvariable=day_var, width=24).pack(anchor="w", pady=(4, 12))
        ttk.Label(card, text="Status", style="Muted.TLabel", background=COLORS["surface"]).pack(anchor="w")
        ttk.Combobox(card, textvariable=status_var, values=("Present", "Absent"), state="readonly", width=21).pack(anchor="w", pady=(4, 16))

        def save() -> None:
            try:
                parsed = date.fromisoformat(day_var.get().strip())
            except ValueError:
                messagebox.showerror("Invalid date", "Enter a valid date as YYYY-MM-DD.", parent=dialog)
                return
            self.db.mark_attendance(self.selected_id, parsed.isoformat(), status_var.get())
            dialog.destroy()
            self.refresh_table(f"Attendance saved as {status_var.get()} for {parsed.isoformat()}.")

        ttk.Button(card, text="Save attendance", style="Primary.TButton", command=save).pack(anchor="w")

    def export_csv(self) -> None:
        rows = self.db.all(self._search_text(), self.course_var.get(), self.sort_column, self.sort_descending)
        if not rows:
            messagebox.showinfo("Nothing to export", "No student records match the current filters.", parent=self.root)
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Export student directory", defaultextension=".csv", filetypes=(("CSV files", "*.csv"),), initialfile="student_directory.csv")
        if not path: return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(("Student ID", "Full name", "Age", "Gender", "Course", "Email", "Phone"))
            for row in rows:
                writer.writerow(tuple(row[key] for key in self.columns))
        self.status.set(f"Exported {len(rows)} student records to CSV.")

    def sort_by(self, column: str) -> None:
        if self.sort_column == column:
            self.sort_descending = not self.sort_descending
        else:
            self.sort_column, self.sort_descending = column, False
        self.refresh_table()

    def refresh_table(self, message: str | None = None) -> None:
        self._refresh_stats()
        for item in self.tree.get_children(): self.tree.delete(item)
        rows = self.db.all(self._search_text(), self.course_var.get(), self.sort_column, self.sort_descending)
        for index, row in enumerate(rows):
            self.tree.insert("", "end", values=tuple(row[key] for key in self.columns), tags=("even" if index % 2 else "odd",))
        self.status.set(message or f"Showing {len(rows)} student{'s' if len(rows) != 1 else ''}")

    def on_select(self, _event: tk.Event) -> None:
        selection = self.tree.selection()
        if not selection: return
        values = self.tree.item(selection[0], "values")
        self.selected_id = int(values[0])
        for key, value in zip(("name", "age", "gender", "course", "email", "phone"), values[1:]): self.vars[key].set(value)
        self.status.set(f"Selected {values[1]} · ID {self.selected_id}")

    def clear_form(self) -> None:
        self.selected_id = None
        for value in self.vars.values(): value.set("")
        for item in self.tree.selection(): self.tree.selection_remove(item)

    def close(self) -> None:
        self.db.close()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    StudentManagementApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
