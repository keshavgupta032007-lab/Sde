import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).with_name("students.db")


# -------------------- DATABASE --------------------
def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                semester INTEGER NOT NULL,
                academic_year TEXT,
                email TEXT,
                phone TEXT,
                attendance REAL DEFAULT 0,
                cgpa REAL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def fetch_students(search=""):
    with get_connection() as conn:
        if search:
            pattern = f"%{search}%"
            return pd.read_sql_query(
                """
                SELECT id, roll_no, name, department, semester, academic_year,
                       email, phone, attendance, cgpa
                FROM students
                WHERE roll_no LIKE ? OR name LIKE ? OR department LIKE ?
                ORDER BY id DESC
                """,
                conn,
                params=(pattern, pattern, pattern),
            )
        return pd.read_sql_query(
            """
            SELECT id, roll_no, name, department, semester, academic_year,
                   email, phone, attendance, cgpa
            FROM students ORDER BY id DESC
            """,
            conn,
        )


def add_student(data):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO students
            (roll_no, name, department, semester, academic_year, email,
             phone, attendance, cgpa)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            data,
        )


def update_student(student_id, data):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE students
            SET roll_no=?, name=?, department=?, semester=?, academic_year=?,
                email=?, phone=?, attendance=?, cgpa=?
            WHERE id=?
            """,
            (*data, student_id),
        )


def delete_student(student_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM students WHERE id=?", (student_id,))


# -------------------- PAGE CONFIG / STYLE --------------------
st.set_page_config(
    page_title="Student Academic Record",
    page_icon="🎓",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main-title {font-size: 2.15rem; font-weight: 750; margin-bottom: 0.15rem;}
    .sub-title {color: #7b8494; margin-bottom: 1.4rem;}
    div[data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.16);
        padding: 14px 16px;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()

st.markdown('<div class="main-title">🎓 Student Academic Record System</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Manage student profiles, academic performance and records in one place.</div>',
    unsafe_allow_html=True,
)

# -------------------- NAVIGATION --------------------
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Student", "View / Search Records", "Update Student", "Delete Student"],
)
st.sidebar.divider()
st.sidebar.caption("Data is stored locally in students.db")


# Reusable student form
def student_fields(prefix, existing=None):
    existing = existing or {}
    c1, c2 = st.columns(2)
    with c1:
        roll_no = st.text_input("Roll Number *", value=existing.get("roll_no", ""), key=f"{prefix}_roll")
        name = st.text_input("Student Name *", value=existing.get("name", ""), key=f"{prefix}_name")
        department = st.selectbox(
            "Department *",
            ["Computer Science", "Information Technology", "Mechanical", "Civil",
             "Electronics", "Electrical", "Business", "Other"],
            index=(["Computer Science", "Information Technology", "Mechanical", "Civil",
                    "Electronics", "Electrical", "Business", "Other"].index(existing["department"])
                   if existing.get("department") in
                   ["Computer Science", "Information Technology", "Mechanical", "Civil",
                    "Electronics", "Electrical", "Business", "Other"] else 0),
            key=f"{prefix}_dept",
        )
        semester = st.selectbox(
            "Semester *", list(range(1, 9)),
            index=max(0, min(7, int(existing.get("semester", 1)) - 1)),
            key=f"{prefix}_sem",
        )
        academic_year = st.text_input(
            "Academic Year", value=existing.get("academic_year") or "2026-27",
            key=f"{prefix}_year",
        )
    with c2:
        email = st.text_input("Email", value=existing.get("email") or "", key=f"{prefix}_email")
        phone = st.text_input("Phone", value=existing.get("phone") or "", key=f"{prefix}_phone")
        attendance = st.number_input(
            "Attendance (%)", min_value=0.0, max_value=100.0,
            value=float(existing.get("attendance") or 0), step=0.5,
            key=f"{prefix}_attendance",
        )
        cgpa = st.number_input(
            "CGPA", min_value=0.0, max_value=10.0,
            value=float(existing.get("cgpa") or 0), step=0.1,
            key=f"{prefix}_cgpa",
        )
    return (
        roll_no.strip(), name.strip(), department, int(semester),
        academic_year.strip(), email.strip(), phone.strip(),
        float(attendance), float(cgpa),
    )


# -------------------- DASHBOARD --------------------
if page == "Dashboard":
    df = fetch_students()
    total = len(df)
    avg_cgpa = float(df["cgpa"].mean()) if total else 0
    avg_attendance = float(df["attendance"].mean()) if total else 0
    departments = int(df["department"].nunique()) if total else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Students", total)
    m2.metric("Average CGPA", f"{avg_cgpa:.2f}")
    m3.metric("Average Attendance", f"{avg_attendance:.1f}%")
    m4.metric("Departments", departments)

    st.subheader("Recent Student Records")
    if df.empty:
        st.info("No student records yet. Open **Add Student** to create the first record.")
    else:
        st.dataframe(df.head(10), use_container_width=True, hide_index=True)

        left, right = st.columns(2)
        with left:
            st.subheader("Students by Department")
            dept_counts = df["department"].value_counts().rename_axis("Department").reset_index(name="Students")
            st.bar_chart(dept_counts.set_index("Department"))
        with right:
            st.subheader("CGPA Overview")
            st.line_chart(df[["cgpa"]].reset_index(drop=True))


# -------------------- CREATE --------------------
elif page == "Add Student":
    st.subheader("➕ Add New Student")
    st.write("Enter the student's personal and academic details.")
    with st.form("add_student_form", clear_on_submit=True):
        data = student_fields("add")
        submitted = st.form_submit_button("Save Student", type="primary", use_container_width=True)

    if submitted:
        if not data[0] or not data[1]:
            st.error("Roll Number and Student Name are required.")
        elif data[5] and "@" not in data[5]:
            st.error("Please enter a valid email address.")
        else:
            try:
                add_student(data)
                st.success(f"Student {data[1]} added successfully.")
            except sqlite3.IntegrityError:
                st.error("That Roll Number already exists. Please use a unique Roll Number.")


# -------------------- READ --------------------
elif page == "View / Search Records":
    st.subheader("📋 Student Records")
    search = st.text_input("Search by roll number, student name or department")
    df = fetch_students(search.strip())
    st.caption(f"{len(df)} record(s) found")
    if df.empty:
        st.info("No matching student records found.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download records as CSV",
            data=csv,
            file_name="student_academic_records.csv",
            mime="text/csv",
        )


# -------------------- UPDATE --------------------
elif page == "Update Student":
    st.subheader("✏️ Update Student Record")
    df = fetch_students()
    if df.empty:
        st.info("There are no records to update. Add a student first.")
    else:
        options = {
            f'{row["roll_no"]} — {row["name"]} (ID: {row["id"]})': row
            for _, row in df.iterrows()
        }
        selected_label = st.selectbox("Select student", list(options.keys()))
        selected = options[selected_label]
        existing = selected.to_dict()

        with st.form("update_student_form"):
            data = student_fields("update", existing)
            submitted = st.form_submit_button("Update Record", type="primary", use_container_width=True)

        if submitted:
            if not data[0] or not data[1]:
                st.error("Roll Number and Student Name are required.")
            elif data[5] and "@" not in data[5]:
                st.error("Please enter a valid email address.")
            else:
                try:
                    update_student(int(existing["id"]), data)
                    st.success("Student record updated successfully.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That Roll Number is already assigned to another student.")


# -------------------- DELETE --------------------
elif page == "Delete Student":
    st.subheader("🗑️ Delete Student Record")
    df = fetch_students()
    if df.empty:
        st.info("There are no records to delete.")
    else:
        options = {
            f'{row["roll_no"]} — {row["name"]} (ID: {row["id"]})': int(row["id"])
            for _, row in df.iterrows()
        }
        selected_label = st.selectbox("Select student to delete", list(options.keys()))
        student_id = options[selected_label]
        st.warning("Deleting a record is permanent. Make sure you selected the correct student.")
        confirm = st.checkbox("I understand that this student record will be permanently deleted.")
        if st.button("Delete Student", type="primary", disabled=not confirm):
            delete_student(student_id)
            st.success("Student record deleted successfully.")
            st.rerun()
