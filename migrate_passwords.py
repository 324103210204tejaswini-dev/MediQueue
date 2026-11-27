import pymysql
from werkzeug.security import generate_password_hash


def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="teju2007",
        database="hospital_queue",
        cursorclass=pymysql.cursors.DictCursor
    )


# Existing doctor passwords
doctor_passwords = {
    "dr_kumar": "kumar123",
    "dr_anitha": "anitha123",
    "dr_ravi": "ravi123",
    "dr_meena": "meena123",
    "dr_arjun": "arjun123",
    "dr_suresh": "suresh123",
    "dr_priya": "priya123",
    "dr_neha": "neha123",
    "dr_vivek": "vivek123",
    "dr_anjali": "anjali123",
    "pharmacist_raj": "raj123",
    "pharmacist_divya": "divya123"
}


connection = get_db_connection()
cursor = connection.cursor()


# Hash doctor passwords
for username, password in doctor_passwords.items():

    hashed_password = generate_password_hash(password)

    cursor.execute(
        """
        UPDATE doctors
        SET password = %s
        WHERE username = %s
        """,
        (hashed_password, username)
    )


# Hash admin password
admin_hashed_password = generate_password_hash("admin123")

cursor.execute(
    """
    UPDATE admins
    SET password = %s
    WHERE username = 'admin'
    """,
    (admin_hashed_password,)
)


connection.commit()

cursor.close()
connection.close()

print("All existing passwords have been securely hashed.")