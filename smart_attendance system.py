import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import datetime
import csv
import os
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import pandas as pd
import numpy as np
from collections import defaultdict


class SmartAttendanceSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Attendance System")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2c3e50')

        # Initialize database
        self.init_database()

        # Data storage
        self.classes = {}  # {class_name: {students: [], subjects: []}}
        self.attendance_records = []
        self.current_class = "Class A"
        self.current_subject = "Mathematics"

        # Load existing data
        self.load_data()

        # Create modern UI
        self.create_modern_ui()

        # Update displays
        self.update_class_list()
        self.create_attendance_list()
        self.update_statistics()

    def init_database(self):
        self.conn = sqlite3.connect('attendance.db')
        self.cursor = self.conn.cursor()

        # Create tables
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_name TEXT UNIQUE,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE,
                name TEXT,
                roll_number TEXT,
                reg_number TEXT,
                class_name TEXT,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (class_name) REFERENCES classes (class_name)
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT,
                date TEXT,
                class_name TEXT,
                subject TEXT,
                status TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')

        self.conn.commit()

    def create_modern_ui(self):
        # Create header
        header_frame = tk.Frame(self.root, bg='#34495e', height=80)
        header_frame.pack(fill=tk.X, padx=10, pady=10)
        header_frame.pack_propagate(False)

        title_label = tk.Label(header_frame, text="🎓 Smart Attendance System",
                               font=('Arial', 24, 'bold'), fg='white', bg='#34495e')
        title_label.pack(side=tk.LEFT, padx=20, pady=20)

        # Current time display
        self.time_label = tk.Label(header_frame, font=('Arial', 14),
                                   fg='#ecf0f1', bg='#34495e')
        self.time_label.pack(side=tk.RIGHT, padx=20, pady=20)
        self.update_time()

        # Main container
        main_container = tk.Frame(self.root, bg='#2c3e50')
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left panel - Class and Student management
        left_panel = tk.Frame(main_container, bg='#34495e', relief=tk.RAISED, bd=2)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        # Right panel - Attendance and analytics
        right_panel = tk.Frame(main_container, bg='#34495e', relief=tk.RAISED, bd=2)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # Left panel content
        self.create_class_management_section(left_panel)
        self.create_student_management_section(left_panel)

        # Right panel content
        self.create_attendance_section(right_panel)
        self.create_analytics_section(right_panel)

    def create_class_management_section(self, parent):
        # Class management frame
        class_frame = tk.LabelFrame(parent, text="🏫 Class Management",
                                    font=('Arial', 12, 'bold'), bg='#34495e',
                                    fg='#ecf0f1', padx=10, pady=10)
        class_frame.pack(fill=tk.X, padx=10, pady=10)

        # Class input form
        class_input_frame = tk.Frame(class_frame, bg='#34495e')
        class_input_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(class_input_frame, text="Class Name:", bg='#34495e', fg='#ecf0f1').grid(row=0, column=0, sticky=tk.W)
        self.class_name_var = tk.StringVar()
        tk.Entry(class_input_frame, textvariable=self.class_name_var, width=20).grid(row=0, column=1, padx=5,
                                                                                     sticky=tk.W)

        # Class buttons
        class_button_frame = tk.Frame(class_frame, bg='#34495e')
        class_button_frame.pack(fill=tk.X, pady=5)

        tk.Button(class_button_frame, text="➕ Add Class", command=self.add_class,
                  bg='#27ae60', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=2)
        tk.Button(class_button_frame, text="🗑️ Delete Class", command=self.delete_class,
                  bg='#e74c3c', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=2)

        # Class list
        class_list_frame = tk.Frame(class_frame, bg='#34495e')
        class_list_frame.pack(fill=tk.X, pady=5)

        tk.Label(class_list_frame, text="Available Classes:", bg='#34495e', fg='#ecf0f1').pack(anchor=tk.W)

        self.class_listbox = tk.Listbox(class_list_frame, height=4, bg='#ecf0f1', fg='#2c3e50')
        self.class_listbox.pack(fill=tk.X, pady=5)
        self.class_listbox.bind('<<ListboxSelect>>', self.on_class_select)

    def create_student_management_section(self, parent):
        # Student management frame
        student_frame = tk.LabelFrame(parent, text="👥 Student Management",
                                      font=('Arial', 12, 'bold'), bg='#34495e',
                                      fg='#ecf0f1', padx=10, pady=10)
        student_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Input form
        form_frame = tk.Frame(student_frame, bg='#34495e')
        form_frame.pack(fill=tk.X, pady=(0, 10))

        labels = ["Student ID:", "Full Name:", "Roll No:", "Reg No:", "Class:"]
        self.entry_vars = {}

        for i, label in enumerate(labels):
            tk.Label(form_frame, text=label, bg='#34495e', fg='#ecf0f1',
                     font=('Arial', 10)).grid(row=i, column=0, sticky=tk.W, pady=2)

            var = tk.StringVar()
            if label == "Class:":
                # Create dropdown for class selection
                class_combo = ttk.Combobox(form_frame, textvariable=var, state="readonly")
                class_combo.grid(row=i, column=1, sticky=tk.EW, padx=(10, 0), pady=2)
                self.class_combo = class_combo
            else:
                entry = tk.Entry(form_frame, textvariable=var, font=('Arial', 10),
                                 bg='#ecf0f1', fg='#2c3e50')
                entry.grid(row=i, column=1, sticky=tk.EW, padx=(10, 0), pady=2)

            self.entry_vars[label.lower().replace(':', '').replace(' ', '_')] = var

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Buttons
        button_frame = tk.Frame(student_frame, bg='#34495e')
        button_frame.pack(fill=tk.X, pady=10)

        buttons = [
            ("➕ Add Student", self.add_student, '#27ae60'),
            ("✏️ Update Student", self.update_student, '#f39c12'),
            ("🗑️ Delete Student", self.delete_student, '#e74c3c'),
            ("📋 Import CSV", self.import_students_csv, '#3498db')
        ]

        for text, command, color in buttons:
            btn = tk.Button(button_frame, text=text, command=command,
                            bg=color, fg='white', font=('Arial', 10, 'bold'),
                            relief=tk.RAISED, bd=2)
            btn.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        # Student list
        list_frame = tk.Frame(student_frame, bg='#34495e')
        list_frame.pack(fill=tk.BOTH, expand=True)

        # Treeview for students
        columns = ("ID", "Name", "Roll No", "Reg No", "Class")
        self.student_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=6)

        for col in columns:
            self.student_tree.heading(col, text=col)
            self.student_tree.column(col, width=100)

        # Scrollbar for treeview
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=scrollbar.set)

        self.student_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Bind selection
        self.student_tree.bind('<<TreeviewSelect>>', self.on_student_select)

    def create_attendance_section(self, parent):
        # Attendance frame
        attendance_frame = tk.LabelFrame(parent, text="📝 Daily Attendance",
                                         font=('Arial', 12, 'bold'), bg='#34495e',
                                         fg='#ecf0f1', padx=10, pady=10)
        attendance_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Control frame
        control_frame = tk.Frame(attendance_frame, bg='#34495e')
        control_frame.pack(fill=tk.X, pady=(0, 10))

        # Class and subject selection
        tk.Label(control_frame, text="Class:", bg='#34495e', fg='#ecf0f1').grid(row=0, column=0, sticky=tk.W)
        self.attendance_class_var = tk.StringVar(value=self.current_class)
        self.attendance_class_combo = ttk.Combobox(control_frame, textvariable=self.attendance_class_var,
                                                   state="readonly")
        self.attendance_class_combo.grid(row=0, column=1, padx=5, sticky=tk.W)
        self.attendance_class_combo.bind('<<ComboboxSelected>>', self.on_attendance_class_change)

        tk.Label(control_frame, text="Subject:", bg='#34495e', fg='#ecf0f1').grid(row=0, column=2, padx=(20, 0),
                                                                                  sticky=tk.W)
        self.subject_var = tk.StringVar(value=self.current_subject)
        subject_combo = ttk.Combobox(control_frame, textvariable=self.subject_var,
                                     values=["Mathematics", "Science", "English", "History", "Physics"],
                                     state="readonly")
        subject_combo.grid(row=0, column=3, padx=5, sticky=tk.W)
        subject_combo.bind('<<ComboboxSelected>>', self.on_subject_change)

        # Date display
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        tk.Label(control_frame, text=f"Date: {today}", font=('Arial', 12, 'bold'),
                 bg='#34495e', fg='#ecf0f1').grid(row=0, column=4, padx=(20, 0), sticky=tk.W)

        # Bulk actions
        bulk_frame = tk.Frame(attendance_frame, bg='#34495e')
        bulk_frame.pack(fill=tk.X, pady=5)

        bulk_buttons = [
            ("✅ Mark All Present", self.mark_all_present),
            ("❌ Mark All Absent", self.mark_all_absent),
            ("💾 Save Attendance", self.save_daily_attendance),
            ("📊 Generate Report", self.generate_attendance_report)
        ]

        for text, command in bulk_buttons:
            btn = tk.Button(bulk_frame, text=text, command=command,
                            bg='#9b59b6', fg='white', font=('Arial', 10, 'bold'),
                            relief=tk.RAISED, bd=2)
            btn.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        # Attendance list with checkboxes
        self.attendance_list_frame = tk.Frame(attendance_frame, bg='#34495e')
        self.attendance_list_frame.pack(fill=tk.BOTH, expand=True)

    def create_attendance_list(self):
        # Clear existing widgets
        for widget in self.attendance_list_frame.winfo_children():
            widget.destroy()

        if self.current_class not in self.classes:
            # Show message if no class selected or no students
            no_data_label = tk.Label(self.attendance_list_frame,
                                     text="No class selected or no students in class",
                                     font=('Arial', 14), bg='#34495e', fg='#ecf0f1')
            no_data_label.pack(expand=True)
            return

        # Create canvas and scrollbar
        canvas = tk.Canvas(self.attendance_list_frame, bg='#34495e', highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.attendance_list_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='#34495e')

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Header
        header_frame = tk.Frame(scrollable_frame, bg='#2c3e50')
        header_frame.pack(fill=tk.X, pady=(0, 10))

        headers = ["Present", "Student ID", "Name", "Roll No", "Reg No", "Status"]
        for i, header in enumerate(headers):
            width = 8 if i == 0 else 15 if i == 5 else 12
            tk.Label(header_frame, text=header, font=('Arial', 11, 'bold'),
                     bg='#2c3e50', fg='#ecf0f1', width=width).grid(row=0, column=i, padx=2, pady=5)

        # Add attendance rows with checkboxes
        self.attendance_vars = {}
        today = datetime.datetime.now().strftime("%Y-%m-%d")

        # Get today's attendance records for current class
        today_attendance = {}
        for record in self.attendance_records:
            if record['date'] == today and record['class_name'] == self.current_class:
                today_attendance[record['student_id']] = record['status']

        # Get students for current class
        students_in_class = []
        for student_id, student_info in self.get_all_students().items():
            if student_info['class_name'] == self.current_class:
                students_in_class.append((student_id, student_info))

        # Sort students by roll number
        students_in_class.sort(key=lambda x: x[1]['roll_number'])

        for student_id, student_info in students_in_class:
            row_frame = tk.Frame(scrollable_frame, bg='#34495e')
            row_frame.pack(fill=tk.X, pady=2)

            # Checkbox for present/absent
            present_var = tk.BooleanVar()
            default_status = today_attendance.get(student_id, "Present")
            present_var.set(default_status == "Present")

            checkbox = tk.Checkbutton(row_frame, variable=present_var, bg='#34495e',
                                      command=lambda sid=student_id, var=present_var: self.toggle_attendance(sid, var))
            checkbox.grid(row=0, column=0, padx=5)

            # Student info
            tk.Label(row_frame, text=student_id, bg='#34495e', fg='#ecf0f1', width=12).grid(row=0, column=1, padx=2)
            tk.Label(row_frame, text=student_info['name'], bg='#34495e', fg='#ecf0f1', width=15).grid(row=0, column=2,
                                                                                                      padx=2)
            tk.Label(row_frame, text=student_info['roll_number'], bg='#34495e', fg='#ecf0f1', width=12).grid(row=0,
                                                                                                             column=3,
                                                                                                             padx=2)
            tk.Label(row_frame, text=student_info['reg_number'], bg='#34495e', fg='#ecf0f1', width=12).grid(row=0,
                                                                                                            column=4,
                                                                                                            padx=2)

            # Status display
            status_var = tk.StringVar(value="Present" if present_var.get() else "Absent")
            status_label = tk.Label(row_frame, textvariable=status_var,
                                    font=('Arial', 10, 'bold'), width=8)
            status_label.grid(row=0, column=5, padx=2)
            self.update_status_color(status_label, status_var.get())

            # Store variables
            self.attendance_vars[student_id] = {
                'present_var': present_var,
                'status_var': status_var,
                'status_label': status_label
            }

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def toggle_attendance(self, student_id, present_var):
        status = "Present" if present_var.get() else "Absent"
        self.attendance_vars[student_id]['status_var'].set(status)
        self.update_status_color(self.attendance_vars[student_id]['status_label'], status)

    def create_analytics_section(self, parent):
        # Analytics frame
        analytics_frame = tk.LabelFrame(parent, text="📊 Attendance Analytics",
                                        font=('Arial', 12, 'bold'), bg='#34495e',
                                        fg='#ecf0f1', padx=10, pady=10)
        analytics_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Statistics display
        stats_frame = tk.Frame(analytics_frame, bg='#34495e')
        stats_frame.pack(fill=tk.X, pady=10)

        self.stats_labels = {}
        stats_data = [
            ("Total Students", "0", '#3498db'),
            ("Present Today", "0", '#27ae60'),
            ("Absent Today", "0", '#e74c3c'),
            ("Attendance %", "0%", '#f39c12')
        ]

        for i, (title, value, color) in enumerate(stats_data):
            stat_frame = tk.Frame(stats_frame, bg=color, relief=tk.RAISED, bd=2)
            stat_frame.grid(row=0, column=i, padx=5, sticky=tk.NSEW)

            tk.Label(stat_frame, text=title, font=('Arial', 10, 'bold'),
                     bg=color, fg='white').pack(pady=(5, 0))

            value_label = tk.Label(stat_frame, text=value, font=('Arial', 14, 'bold'),
                                   bg=color, fg='white')
            value_label.pack(pady=(0, 5))

            self.stats_labels[title] = value_label

        # Configure grid weights
        for i in range(4):
            stats_frame.columnconfigure(i, weight=1)

        # Charts frame
        self.charts_frame = tk.Frame(analytics_frame, bg='#34495e')
        self.charts_frame.pack(fill=tk.BOTH, expand=True)

        # Create initial charts
        self.create_analytics_charts()

    def create_analytics_charts(self):
        # Clear existing charts
        for widget in self.charts_frame.winfo_children():
            widget.destroy()

        if self.current_class not in self.classes:
            return

        # Create matplotlib figure
        fig = Figure(figsize=(10, 6), dpi=80, facecolor='#34495e')

        # Attendance distribution pie chart
        ax1 = fig.add_subplot(121)
        today = datetime.datetime.now().strftime("%Y-%m-%d")

        present_count = 0
        absent_count = 0

        for record in self.attendance_records:
            if record['date'] == today and record['class_name'] == self.current_class:
                if record['status'] == 'Present':
                    present_count += 1
                elif record['status'] == 'Absent':
                    absent_count += 1

        labels = ['Present', 'Absent']
        sizes = [present_count, absent_count]
        colors = ['#27ae60', '#e74c3c']

        if sum(sizes) > 0:
            ax1.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
            ax1.set_title('Today\'s Attendance Distribution', color='white', fontsize=12)
        else:
            ax1.text(0.5, 0.5, 'No data available', ha='center', va='center',
                     transform=ax1.transAxes, color='white', fontsize=12)

        # Weekly trend chart
        ax2 = fig.add_subplot(122)

        # Get last 7 days data
        dates = []
        attendance_rates = []

        for i in range(7):
            date = (datetime.datetime.now() - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
            dates.insert(0, date)

            day_records = [r for r in self.attendance_records if
                           r['date'] == date and r['class_name'] == self.current_class]
            if day_records:
                present = len([r for r in day_records if r['status'] == 'Present'])
                total = len(day_records)
                rate = (present / total * 100) if total > 0 else 0
            else:
                rate = 0

            attendance_rates.insert(0, rate)

        ax2.plot(range(len(dates)), attendance_rates, marker='o', linewidth=2, color='#3498db')
        ax2.set_xticks(range(len(dates)))
        ax2.set_xticklabels([d[5:] for d in dates])  # Show only day
        ax2.set_ylabel('Attendance Rate (%)', color='white')
        ax2.set_title('7-Day Attendance Trend', color='white', fontsize=12)
        ax2.set_facecolor('#2c3e50')
        ax2.tick_params(colors='white')
        ax2.grid(True, alpha=0.3)

        # Set figure background color
        fig.patch.set_facecolor('#34495e')

        # Embed in tkinter
        canvas = FigureCanvasTkAgg(fig, self.charts_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update_time(self):
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)

    def update_status_color(self, label, status):
        colors = {
            'Present': '#27ae60',
            'Absent': '#e74c3c'
        }
        label.config(bg=colors.get(status, '#95a5a6'), fg='white')

    def add_class(self):
        class_name = self.class_name_var.get().strip()
        if not class_name:
            messagebox.showerror("Error", "Please enter a class name!")
            return

        if class_name in self.classes:
            messagebox.showerror("Error", "Class already exists!")
            return

        # Add to memory
        self.classes[class_name] = {'students': [], 'subjects': []}

        # Add to database
        self.cursor.execute('INSERT INTO classes (class_name) VALUES (?)', (class_name,))
        self.conn.commit()

        # Clear input
        self.class_name_var.set('')

        # Update UI
        self.update_class_list()
        self.update_class_combos()

        messagebox.showinfo("Success", f"Class '{class_name}' added successfully!")

    def delete_class(self):
        selected = self.class_listbox.curselection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a class to delete")
            return

        class_name = self.class_listbox.get(selected[0])

        if messagebox.askyesno("Confirm",
                               f"Are you sure you want to delete class '{class_name}'? This will also delete all students in this class."):
            try:
                # Delete from memory
                del self.classes[class_name]

                # Delete from database
                self.cursor.execute('DELETE FROM classes WHERE class_name=?', (class_name,))
                self.cursor.execute('DELETE FROM students WHERE class_name=?', (class_name,))
                self.cursor.execute('DELETE FROM attendance WHERE class_name=?', (class_name,))
                self.conn.commit()

                # Update UI
                self.update_class_list()
                self.update_class_combos()
                self.create_attendance_list()
                self.update_statistics()

                messagebox.showinfo("Success", f"Class '{class_name}' deleted successfully!")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete class: {str(e)}")

    def update_class_list(self):
        self.class_listbox.delete(0, tk.END)
        for class_name in sorted(self.classes.keys()):
            student_count = len([s for s in self.get_all_students().values() if s['class_name'] == class_name])
            self.class_listbox.insert(tk.END, f"{class_name} ({student_count} students)")

    def update_class_combos(self):
        classes = sorted(self.classes.keys())
        self.class_combo['values'] = classes
        self.attendance_class_combo['values'] = classes
        if classes and self.current_class not in classes:
            self.current_class = classes[0]
            self.attendance_class_var.set(self.current_class)

    def on_class_select(self, event):
        selected = self.class_listbox.curselection()
        if selected:
            class_name = self.class_listbox.get(selected[0]).split(' (')[0]
            self.current_class = class_name
            self.attendance_class_var.set(class_name)
            self.create_attendance_list()
            self.update_statistics()
            self.create_analytics_charts()

    def on_attendance_class_change(self, event=None):
        self.current_class = self.attendance_class_var.get()
        self.create_attendance_list()
        self.update_statistics()
        self.create_analytics_charts()

    def add_student(self):
        try:
            student_id = self.entry_vars['student_id'].get().strip()
            name = self.entry_vars['full_name'].get().strip()
            roll_number = self.entry_vars['roll_no'].get().strip()
            reg_number = self.entry_vars['reg_no'].get().strip()
            class_name = self.entry_vars['class'].get().strip()

            if not all([student_id, name, roll_number, reg_number, class_name]):
                messagebox.showerror("Error", "All fields are required!")
                return

            if class_name not in self.classes:
                messagebox.showerror("Error", "Selected class does not exist!")
                return

            # Check if student ID already exists
            all_students = self.get_all_students()
            if student_id in all_students:
                messagebox.showerror("Error", "Student ID already exists!")
                return

            # Add to database
            self.cursor.execute('''
                INSERT INTO students (student_id, name, roll_number, reg_number, class_name)
                VALUES (?, ?, ?, ?, ?)
            ''', (student_id, name, roll_number, reg_number, class_name))
            self.conn.commit()

            # Clear form
            for var in self.entry_vars.values():
                var.set('')

            # Update UI
            self.update_student_list()
            self.update_class_list()
            self.create_attendance_list()
            self.update_statistics()

            messagebox.showinfo("Success", "Student added successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to add student: {str(e)}")

    def update_student(self):
        selected = self.student_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a student to update")
            return

        student_id = self.student_tree.item(selected[0])['values'][0]

        try:
            name = self.entry_vars['full_name'].get().strip()
            roll_number = self.entry_vars['roll_no'].get().strip()
            reg_number = self.entry_vars['reg_no'].get().strip()
            class_name = self.entry_vars['class'].get().strip()

            if not all([name, roll_number, reg_number, class_name]):
                messagebox.showerror("Error", "All fields are required!")
                return

            # Update in database
            self.cursor.execute('''
                UPDATE students SET name=?, roll_number=?, reg_number=?, class_name=?
                WHERE student_id=?
            ''', (name, roll_number, reg_number, class_name, student_id))
            self.conn.commit()

            # Clear form
            for var in self.entry_vars.values():
                var.set('')

            # Update UI
            self.update_student_list()
            self.update_class_list()
            self.create_attendance_list()
            self.update_statistics()

            messagebox.showinfo("Success", "Student updated successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update student: {str(e)}")

    def delete_student(self):
        selected = self.student_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a student to delete")
            return

        student_id = self.student_tree.item(selected[0])['values'][0]

        if messagebox.askyesno("Confirm", f"Are you sure you want to delete student {student_id}?"):
            try:
                # Delete from database
                self.cursor.execute('DELETE FROM students WHERE student_id=?', (student_id,))
                self.cursor.execute('DELETE FROM attendance WHERE student_id=?', (student_id,))
                self.conn.commit()

                # Update UI
                self.update_student_list()
                self.update_class_list()
                self.create_attendance_list()
                self.update_statistics()

                messagebox.showinfo("Success", "Student deleted successfully!")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete student: {str(e)}")

    def get_all_students(self):
        students = {}
        self.cursor.execute('SELECT student_id, name, roll_number, reg_number, class_name FROM students')
        for row in self.cursor.fetchall():
            students[row[0]] = {
                'name': row[1],
                'roll_number': row[2],
                'reg_number': row[3],
                'class_name': row[4]
            }
        return students

    def update_student_list(self):
        # Clear existing items
        for item in self.student_tree.get_children():
            self.student_tree.delete(item)

        # Add students
        for student_id, info in self.get_all_students().items():
            self.student_tree.insert("", "end", values=(
                student_id,
                info['name'],
                info['roll_number'],
                info['reg_number'],
                info['class_name']
            ))

    def on_student_select(self, event):
        selected = self.student_tree.selection()
        if selected:
            values = self.student_tree.item(selected[0])['values']
            self.entry_vars['student_id'].set(values[0])
            self.entry_vars['full_name'].set(values[1])
            self.entry_vars['roll_no'].set(values[2])
            self.entry_vars['reg_no'].set(values[3])
            self.entry_vars['class'].set(values[4])

    def mark_all_present(self):
        for student_id, vars_dict in self.attendance_vars.items():
            vars_dict['present_var'].set(True)
            self.toggle_attendance(student_id, vars_dict['present_var'])

    def mark_all_absent(self):
        for student_id, vars_dict in self.attendance_vars.items():
            vars_dict['present_var'].set(False)
            self.toggle_attendance(student_id, vars_dict['present_var'])

    def save_daily_attendance(self):
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        saved_count = 0

        for student_id, vars_dict in self.attendance_vars.items():
            status = "Present" if vars_dict['present_var'].get() else "Absent"

            # Remove existing record for today
            self.attendance_records = [r for r in self.attendance_records
                                       if not (r['student_id'] == student_id and
                                               r['date'] == today and
                                               r['class_name'] == self.current_class)]

            # Add new record
            record = {
                'student_id': student_id,
                'date': today,
                'class_name': self.current_class,
                'subject': self.current_subject,
                'status': status,
                'timestamp': datetime.datetime.now().isoformat()
            }
            self.attendance_records.append(record)

            # Save to database
            self.cursor.execute('''
                INSERT OR REPLACE INTO attendance (student_id, date, class_name, subject, status)
                VALUES (?, ?, ?, ?, ?)
            ''', (student_id, today, self.current_class, self.current_subject, status))
            saved_count += 1

        self.conn.commit()
        self.update_statistics()
        self.create_analytics_charts()

        messagebox.showinfo("Success", f"Attendance saved for {saved_count} students!")

    def update_statistics(self):
        today = datetime.datetime.now().strftime("%Y-%m-%d")

        # Count students in current class
        all_students = self.get_all_students()
        total_students = len([s for s in all_students.values() if s['class_name'] == self.current_class])

        # Count present students for today
        present_today = len([r for r in self.attendance_records
                             if r['date'] == today and
                             r['class_name'] == self.current_class and
                             r['status'] == 'Present'])

        absent_today = total_students - present_today
        attendance_rate = (present_today / total_students * 100) if total_students > 0 else 0

        self.stats_labels["Total Students"].config(text=str(total_students))
        self.stats_labels["Present Today"].config(text=str(present_today))
        self.stats_labels["Absent Today"].config(text=str(absent_today))
        self.stats_labels["Attendance %"].config(text=f"{attendance_rate:.1f}%")

    def on_subject_change(self, event=None):
        self.current_subject = self.subject_var.get()

    def generate_attendance_report(self):
        try:
            # Ask for report parameters
            class_name = self.current_class
            start_date = simpledialog.askstring("Report", "Start date (YYYY-MM-DD):",
                                                initialvalue=datetime.datetime.now().strftime("%Y-%m-01"))
            end_date = simpledialog.askstring("Report", "End date (YYYY-MM-DD):",
                                              initialvalue=datetime.datetime.now().strftime("%Y-%m-%d"))

            if not start_date or not end_date:
                return

            # Generate report
            filename = f"attendance_report_{class_name}_{start_date}_to_{end_date}.csv"
            with open(filename, 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(['Attendance Report', f'Class: {class_name}', f'Period: {start_date} to {end_date}'])
                writer.writerow(['Student ID', 'Student Name', 'Roll No', 'Reg No', 'Date', 'Status', 'Subject'])

                for record in self.attendance_records:
                    if (record['class_name'] == class_name and
                            start_date <= record['date'] <= end_date):
                        student_info = self.get_all_students().get(record['student_id'], {})
                        writer.writerow([
                            record['student_id'],
                            student_info.get('name', 'Unknown'),
                            student_info.get('roll_number', ''),
                            student_info.get('reg_number', ''),
                            record['date'],
                            record['status'],
                            record['subject']
                        ])

            messagebox.showinfo("Success", f"Report generated: {filename}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate report: {str(e)}")

    def import_students_csv(self):
        messagebox.showinfo("Info", "CSV import feature would be implemented here")

    def load_data(self):
        try:
            # Load classes from database
            self.cursor.execute('SELECT class_name FROM classes')
            classes_data = self.cursor.fetchall()

            for class_row in classes_data:
                self.classes[class_row[0]] = {'students': [], 'subjects': []}

            # Load attendance records from database
            self.cursor.execute('SELECT student_id, date, class_name, subject, status FROM attendance')
            attendance_data = self.cursor.fetchall()

            for record in attendance_data:
                self.attendance_records.append({
                    'student_id': record[0],
                    'date': record[1],
                    'class_name': record[2],
                    'subject': record[3],
                    'status': record[4]
                })

            # Update UI components
            self.update_class_combos()
            self.update_class_list()

        except Exception as e:
            print(f"Error loading data: {e}")

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()


def main():
    root = tk.Tk()
    app = SmartAttendanceSystem(root)
    root.mainloop()


if __name__ == "__main__":
    main()