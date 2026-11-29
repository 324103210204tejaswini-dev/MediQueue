import os
from dotenv import load_dotenv

load_dotenv()
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")
def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        cursorclass=pymysql.cursors.DictCursor
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/join-queue")
def join_queue():

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM doctors
        ORDER BY department, name
        """
    )

    doctors = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "join_queue.html",
        doctors=doctors
    )

@app.route("/doctor-login", methods=["GET", "POST"])
def doctor_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                users.id,
                users.username,
                users.password,
                users.role,
                users.doctor_id,
                doctors.name,
                doctors.department
            FROM users
            JOIN doctors
                ON users.doctor_id = doctors.id
            WHERE users.username = %s
            AND users.role = 'doctor'
            """,
            (username,)
        )

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(
            user["password"],
            password
        ):

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["doctor_id"] = user["doctor_id"]

            return redirect(url_for("doctor_dashboard"))

        return render_template(
            "doctor_login.html",
            error="Invalid username or password"
        )

    return render_template("doctor_login.html")

@app.route("/generate-token", methods=["POST"])
def generate_token():

    patient_name = request.form["patient_name"]
    department = request.form["department"]
    doctor = request.form["doctor"]

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE department = %s
        AND doctor = %s
        AND status = 'Waiting'
        """,
        (department, doctor)
    )

    result = cursor.fetchone()

    people_waiting = result["total"]

    cursor.execute(
        """
        SELECT token
        FROM patients
        WHERE department = %s
        AND doctor = %s
        ORDER BY id DESC
        LIMIT 1
        """,
        (department, doctor)
        )

    last_patient = cursor.fetchone()

    if last_patient:
        last_token = last_patient["token"]
        token_number = int(last_token[1:]) + 1
    else:
        token_number = 1

    token = f"A{token_number:03d}"

    cursor.execute(
        """
        INSERT INTO patients
        (
            name,
            department,
            doctor,
            token,
            status,
            people_ahead_at_join
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            patient_name,
            department,
            doctor,
            token,
            "Waiting",
            people_waiting
        )
    )
    
    patient_id = cursor.lastrowid

    connection.commit()

    from ai_model import predict_waiting_time

    waiting_time, prediction_type = predict_waiting_time(
        connection,
        department,
        doctor,
        people_waiting
    )

    # Save the initial prediction only once
    cursor.execute(
        """
        UPDATE patients
        SET predicted_wait_minutes = %s
        WHERE id = %s
        """,
        (waiting_time, patient_id)
    )

    connection.commit()

    cursor.close()
    connection.close()
    return redirect(
        url_for("queue_status", patient_id=patient_id)
    )

@app.route('/login')
def login():
    return render_template('login.html')
@app.route("/doctor-dashboard")

def doctor_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return "Access Denied", 403

    doctor_id = session.get("doctor_id")

    connection = get_db_connection()
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    # Get doctor's details
    cursor.execute(
        """
        SELECT *
        FROM doctors
        WHERE id = %s
        """,
        (doctor_id,)
    )

    doctor_data = cursor.fetchone()

    if not doctor_data:
        cursor.close()
        connection.close()
        return "Doctor account not properly configured", 500

    doctor_name = doctor_data["name"]

    # Current serving patient
    cursor.execute(
        """
        SELECT *
        FROM patients
        WHERE doctor = %s
        AND status = 'Serving'
        ORDER BY id ASC
        LIMIT 1
        """,
        (doctor_name,)
    )

    current_patient = cursor.fetchone()

    # Waiting patients
    cursor.execute(
        """
        SELECT *
        FROM patients
        WHERE doctor = %s
        AND status = 'Waiting'
        ORDER BY id ASC
        """,
        (doctor_name,)
    )

    waiting_patients = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "doctor_dashboard.html",
        doctor=doctor_name,
        current_patient=current_patient,
        waiting_patients=waiting_patients
    )
    
@app.route("/admin-dashboard")
def admin_dashboard():

    # User must be logged in
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Only admin can access this page
    if session.get("role") != "admin":
        return "Access Denied", 403

    connection = get_db_connection()
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    # Get all doctors
    cursor.execute(
        """
        SELECT *
        FROM doctors
        ORDER BY department, name
        """
    )

    doctors = cursor.fetchall()

    # Get all patients
    cursor.execute(
        """
        SELECT *
        FROM patients
        ORDER BY id DESC
        """
    )

    patients = cursor.fetchall()

    # Queue statistics
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        """
    )

    total_patients = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE status = 'Waiting'
        """
    )

    waiting_patients = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE status = 'Serving'
        """
    )

    serving_patients = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE status = 'Completed'
        """
    )

    completed_patients = cursor.fetchone()["total"]

    # Average waiting time
    cursor.execute("""
        SELECT AVG(actual_wait_minutes) AS avg_wait
        FROM patients
        WHERE actual_wait_minutes IS NOT NULL
        AND actual_wait_minutes >= 0
        AND actual_wait_minutes <= 180
    """)

    result = cursor.fetchone()

    average_wait_time = round(
        float(result["avg_wait"]), 1
    ) if result["avg_wait"] is not None else 0


    # Average consultation time
    cursor.execute("""
        SELECT AVG(consultation_minutes) AS avg_consultation
        FROM patients
        WHERE consultation_minutes IS NOT NULL
        AND consultation_minutes > 0
        AND consultation_minutes <= 30
    """)

    result = cursor.fetchone()

    average_consultation_time = round(
        float(result["avg_consultation"]), 1
    ) if result["avg_consultation"] is not None else 0

    cursor.execute("""
        SELECT department, COUNT(*) AS total
        FROM patients
        GROUP BY department
        ORDER BY total DESC
    """)

    department_stats = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template(
        "admin_dashboard.html",
        doctors=doctors,
        patients=patients,
        total_patients=total_patients,
        waiting_patients=waiting_patients,
        serving_patients=serving_patients,
        completed_patients=completed_patients,
        average_wait_time=average_wait_time,
        average_consultation_time=average_consultation_time,
        department_stats=department_stats
    )
    
@app.route("/call-next", methods=["POST"])
def call_next():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return "Access Denied", 403

    doctor_id = session.get("doctor_id")

    connection = get_db_connection()
    cursor = connection.cursor()

    # Get logged-in doctor's name
    cursor.execute(
        """
        SELECT name
        FROM doctors
        WHERE id = %s
        """,
        (doctor_id,)
    )

    doctor_data = cursor.fetchone()

    if not doctor_data:
        cursor.close()
        connection.close()
        return "Doctor not found", 404

    doctor_name = doctor_data["name"]

    # Check if doctor is already serving someone
    cursor.execute(
        """
        SELECT id
        FROM patients
        WHERE doctor = %s
        AND status = 'Serving'
        LIMIT 1
        """,
        (doctor_name,)
    )

    current_patient = cursor.fetchone()

    if not current_patient:

        # Get next waiting patient
        cursor.execute(
            """
            SELECT id
            FROM patients
            WHERE doctor = %s
            AND status = 'Waiting'
            ORDER BY id ASC
            LIMIT 1
            """,
            (doctor_name,)
        )

        next_patient = cursor.fetchone()

        if next_patient:
            cursor.execute(
                """
                UPDATE patients
                SET status = 'Serving',
                    serving_started_at = NOW(),
                    actual_wait_minutes =
                        TIMESTAMPDIFF(
                            SECOND,
                            created_at,
                            NOW()
                        ) / 60.0
                WHERE id = %s
                """,
                (next_patient["id"],)
            )

            connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("doctor_dashboard"))

@app.route("/api/doctors")
def get_doctors():

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT name, department
        FROM doctors
        ORDER BY department, name
        """
    )

    doctors = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(doctors)
@app.route("/complete-patient", methods=["POST"])
def complete_patient():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return "Access Denied", 403

    patient_id = request.form["patient_id"]
    doctor_id = session.get("doctor_id")

    connection = get_db_connection()
    cursor = connection.cursor()

    # Get logged-in doctor's name
    cursor.execute(
        """
        SELECT name
        FROM doctors
        WHERE id = %s
        """,
        (doctor_id,)
    )

    doctor_data = cursor.fetchone()

    if not doctor_data:
        cursor.close()
        connection.close()
        return "Doctor not found", 404

    doctor_name = doctor_data["name"]

    # Complete only a patient belonging to this doctor
    cursor.execute(
        """
        UPDATE patients
        SET status = 'Completed',
            completed_at = NOW(),
            consultation_minutes =
                TIMESTAMPDIFF(
                    SECOND,
                    serving_started_at,
                    NOW()
                ) / 60.0
        WHERE id = %s
        AND doctor = %s
        AND status = 'Serving'
        """,
        (patient_id, doctor_name)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("doctor_dashboard"))

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))

@app.route("/doctor-logout")
def doctor_logout():

    session.clear()

    return redirect(url_for("doctor_login"))

@app.route("/queue-status/<int:patient_id>")
def queue_status(patient_id):

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM patients
        WHERE id = %s
        """,
        (patient_id,)
    )

    patient = cursor.fetchone()

    if not patient:
        cursor.close()
        connection.close()
        return "Patient not found"

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE doctor = %s
        AND status = 'Waiting'
        AND id < %s
        """,
        (
            patient["doctor"],
            patient_id
        )
    )

    result = cursor.fetchone()

    people_ahead = result["total"]

    # AI estimated waiting time
    # AI estimated waiting time
    if patient["status"] == "Waiting":

        from ai_model import predict_waiting_time

        waiting_time, prediction_type = predict_waiting_time(
            connection,
            patient["department"],
            patient["doctor"],
            people_ahead
        )

    else:

        waiting_time = 0
        prediction_type = None

    cursor.close()
    connection.close()

    return render_template(
        "queue_status.html",
        patient=patient,
        people_ahead=people_ahead,
        waiting_time=waiting_time,
        prediction_type=prediction_type
    )

@app.route("/api/queue-status/<int:patient_id>")
def api_queue_status(patient_id):

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM patients
        WHERE id = %s
        """,
        (patient_id,)
    )

    patient = cursor.fetchone()

    if not patient:
        cursor.close()
        connection.close()

        return jsonify({
            "error": "Patient not found"
        }), 404

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE doctor = %s
        AND status = 'Waiting'
        AND id < %s
        """,
        (
            patient["doctor"],
            patient_id
        )
    )

    result = cursor.fetchone()

    people_ahead = result["total"]

    # Calculate AI waiting time
    if patient["status"] == "Waiting":

        from ai_model import predict_waiting_time

        waiting_time, prediction_type = predict_waiting_time(
            connection,
            patient["department"],
            patient["doctor"],
            people_ahead
        )

    else:

        waiting_time = 0
        prediction_type = None

    cursor.close()
    connection.close()

    return jsonify({
        "status": patient["status"],
        "people_ahead": people_ahead,
        "waiting_time": waiting_time,
        "prediction_type": prediction_type
    })

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor()

        # Find admin by username only
        cursor.execute(
            """
            SELECT *
            FROM admins
            WHERE username = %s
            """,
            (username,)
        )

        admin = cursor.fetchone()

        cursor.close()
        connection.close()

        # Check the entered password against the stored hash
        if admin and check_password_hash(
            admin["password"],
            password
        ):

            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["name"]

            # Set common login session variables
            session["user_id"] = admin["id"]
            session["username"] = admin["username"]
            session["role"] = "admin"
            session["doctor_id"] = None

            return redirect(url_for("admin_dashboard"))

        return render_template(
            "admin_login.html",
            error="Invalid username or password"
        )

    return render_template("admin_login.html")

@app.route("/add-doctor", methods=["POST"])
def add_doctor():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access Denied", 403

    name = request.form["name"]
    department = request.form["department"]

    connection = get_db_connection()
    cursor = connection.cursor()

    # Add doctor
    cursor.execute(
        """
        INSERT INTO doctors (name, department)
        VALUES (%s, %s)
        """,
        (name, department)
    )

    # Get the newly created doctor's ID
    doctor_id = cursor.lastrowid

    # Create username
    clean_name = name.lower().replace(" ", "")

    if clean_name.startswith("dr."):
        clean_name = clean_name[3:]

    username = "dr." + clean_name

    # Default password
    default_password = "Doctor@123"

    # Hash the password
    hashed_password = generate_password_hash(default_password)

    # Create doctor login account
    cursor.execute(
        """
        INSERT INTO users
        (username, password, role, doctor_id)
        VALUES (%s, %s, %s, %s)
        """,
        (
            username,
            hashed_password,
            "doctor",
            doctor_id
        )
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/add-department", methods=["POST"])
def add_department():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    name = request.form["name"].strip()

    if not name:
        return redirect(url_for("admin_dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO departments (name)
        VALUES (%s)
        """,
        (name,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/remove-doctor", methods=["POST"])
def remove_doctor():

    # Only admin can remove doctors
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    doctor_id = request.form["doctor_id"]

    connection = get_db_connection()
    cursor = connection.cursor()

    # Check whether the doctor has patients
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM patients
        WHERE doctor = (
            SELECT name
            FROM doctors
            WHERE id = %s
        )
        """,
        (doctor_id,)
    )

    result = cursor.fetchone()

    if result["total"] > 0:

        cursor.close()
        connection.close()

        return redirect(url_for("admin_dashboard"))

    # Remove doctor if there are no patient records
    cursor.execute(
        """
        DELETE FROM doctors
        WHERE id = %s
        """,
        (doctor_id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/edit-doctor/<int:doctor_id>", methods=["GET", "POST"])
def edit_doctor(doctor_id):

    # Only admin can edit doctors
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        name = request.form["name"]
        department = request.form["department"]
        username = request.form["username"]

        cursor.execute(
            """
            UPDATE doctors
            SET name = %s,
                department = %s,
                username = %s
            WHERE id = %s
            """,
            (name, department, username, doctor_id)
        )

        # Change password only if admin entered a new one
        password = request.form["password"]

        if password:

            hashed_password = generate_password_hash(password)

            cursor.execute(
                """
                UPDATE doctors
                SET password = %s
                WHERE id = %s
                """,
                (hashed_password, doctor_id)
            )

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("admin_dashboard"))


    # GET request — load doctor details

    cursor.execute(
        """
        SELECT *
        FROM doctors
        WHERE id = %s
        """,
        (doctor_id,)
    )

    doctor = cursor.fetchone()

    cursor.close()
    connection.close()

    if not doctor:
        return redirect(url_for("admin_dashboard"))

    return render_template(
        "edit_doctor.html",
        doctor=doctor
    )

@app.route("/api/departments")
def get_departments():

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, name
        FROM departments
        ORDER BY name
        """
    )

    departments = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(departments)

@app.route("/login", methods=["POST"])
def login_user():

    username = request.form["username"]
    password = request.form["password"]

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM users
        WHERE username = %s
        """,
        (username,)
    )

    user = cursor.fetchone()

    cursor.close()
    connection.close()

    if user and check_password_hash(user["password"], password):

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["doctor_id"] = user["doctor_id"]

        if user["role"] == "doctor":
            return redirect(url_for("doctor_dashboard"))

        elif user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))

    return render_template(
        "login.html",
        error="Invalid username or password"
    )

@app.route("/api/department-stats")
def department_stats_api():

    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    if session.get("role") != "admin":
        return jsonify({"error": "Access Denied"}), 403

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            department,
            COUNT(*) AS total
        FROM patients
        GROUP BY department
        ORDER BY total DESC
    """)

    stats = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(stats)

if __name__ == "__main__":
    app.run(debug=True)