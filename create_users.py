from werkzeug.security import generate_password_hash
import pymysql


def get_db_connection():

    return pymysql.connect(
        host="localhost",
        user="root",
        password="teju2007",
        database="hospital_queue",
        cursorclass=pymysql.cursors.DictCursor
    )


connection = get_db_connection()
cursor = connection.cursor()


# Get doctors from database
cursor.execute(
    """
    SELECT id, name, department
    FROM doctors
    ORDER BY id
    """
)

doctors = cursor.fetchall()


# Create Admin account
admin_password = generate_password_hash("Admin@123")

cursor.execute(
    """
    INSERT INTO users
    (username, password, role, doctor_id)
    VALUES (%s, %s, %s, %s)
    """,
    ("admin", admin_password, "admin", None)
)


# Create Doctor accounts
doctor_password = generate_password_hash("Doctor@123")

for doctor in doctors:

    username = doctor["name"].lower().replace(" ", ".")

    cursor.execute(
        """
        INSERT INTO users
        (username, password, role, doctor_id)
        VALUES (%s, %s, %s, %s)
        """,
        (
            username,
            doctor_password,
            "doctor",
            doctor["id"]
        )
    )


connection.commit()

cursor.close()
connection.close()

print("Users created successfully!")