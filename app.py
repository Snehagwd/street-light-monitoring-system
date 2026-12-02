from flask import Flask, jsonify, request, session, render_template
from flask_cors import CORS

import mysql.connector
from mysql.connector import Error

from werkzeug.security import generate_password_hash, check_password_hash

from datetime import datetime
import threading
import time
import random
import smtplib

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# ==========================================================
# FLASK APPLICATION
# ==========================================================

app = Flask(
    __name__,
    template_folder="templates"
)

app.secret_key = "street_light_monitoring_secret_2026"

CORS(
    app,
    supports_credentials=True
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# ==========================================================
# DATABASE CONFIGURATION
# ==========================================================

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "street_light_monitoring"
}


# ==========================================================
# EMAIL CONFIGURATION
# ==========================================================

SENDER_EMAIL = "snehagwd29@gmail.com"

# IMPORTANT:
# Replace this with your 16-character Gmail App Password.
# Do NOT use your normal Gmail password.
SENDER_APP_PASSWORD = ""

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587


# ==========================================================
# DATABASE CONNECTION
# ==========================================================

def get_db_connection():

    try:

        connection = mysql.connector.connect(
            **DB_CONFIG
        )

        if connection.is_connected():
            return connection

    except Error as e:

        print("Database connection error:", e)

    return None


# ==========================================================
# LOGIN CHECK
# ==========================================================

def login_required():

    return "user_id" in session


# ==========================================================
# GENERIC DATABASE HELPERS
# ==========================================================

def table_exists(table_name):

    connection = get_db_connection()

    if not connection:
        return False

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = %s
            AND table_name = %s
            """,
            (
                DB_CONFIG["database"],
                table_name
            )
        )

        result = cursor.fetchone()

        return result[0] > 0

    except Error as e:

        print("Table check error:", e)

        return False

    finally:

        if cursor:
            cursor.close()

        connection.close()


def get_table_columns(table_name):

    connection = get_db_connection()

    if not connection:
        return []

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COLUMN_NAME
            FROM information_schema.columns
            WHERE table_schema = %s
            AND table_name = %s
            """,
            (
                DB_CONFIG["database"],
                table_name
            )
        )

        return [
            row[0]
            for row in cursor.fetchall()
        ]

    except Error as e:

        print("Column check error:", e)

        return []

    finally:

        if cursor:
            cursor.close()

        connection.close()


def ensure_column(
    cursor,
    table_name,
    column_name,
    definition
):

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.columns
        WHERE table_schema = %s
        AND table_name = %s
        AND column_name = %s
        """,
        (
            DB_CONFIG["database"],
            table_name,
            column_name
        )
    )

    exists = cursor.fetchone()[0] > 0

    if not exists:

        cursor.execute(
            f"""
            ALTER TABLE `{table_name}`
            ADD COLUMN `{column_name}` {definition}
            """
        )

        print(
            f"Added missing column: "
            f"{table_name}.{column_name}"
        )

    return not exists


# ==========================================================
# CREATE USERS TABLE
# ==========================================================

def create_users_table():

    connection = get_db_connection()

    if not connection:
        print("Could not create users table.")
        return

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (

                user_id INT AUTO_INCREMENT PRIMARY KEY,

                name VARCHAR(100) NOT NULL,

                email VARCHAR(150)
                    UNIQUE NOT NULL,

                password_hash VARCHAR(255)
                    NOT NULL,

                role VARCHAR(50)
                    DEFAULT 'user',

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP

            )
            """
        )

        connection.commit()

        print("Users table ready.")

    except Error as e:

        print("Users table error:", e)

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CREATE TECHNICIANS TABLE
# ==========================================================

def create_technicians_table():

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS technicians (

                technician_id INT
                    AUTO_INCREMENT PRIMARY KEY,

                name VARCHAR(100)
                    NOT NULL,

                phone VARCHAR(30),

                email VARCHAR(150),

                specialization VARCHAR(150),

                availability VARCHAR(50)
                    DEFAULT 'Available',

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP

            )
            """
        )

        connection.commit()

        print("Technicians table ready.")

    except Error as e:

        print("Technicians table error:", e)

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CREATE MAINTENANCE TICKETS TABLE
# ==========================================================

def create_maintenance_tickets_table():

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS maintenance_tickets (

                ticket_id INT
                    AUTO_INCREMENT PRIMARY KEY,

                ticket_code VARCHAR(100)
                    UNIQUE,

                light_id INT NOT NULL,

                technician_id INT NULL,

                title VARCHAR(200),

                description TEXT,

                priority VARCHAR(30)
                    DEFAULT 'Medium',

                status VARCHAR(50)
                    DEFAULT 'Open',

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP,

                assigned_at DATETIME NULL,

                started_at DATETIME NULL,

                resolved_at DATETIME NULL

            )
            """
        )

        connection.commit()

        print(
            "Maintenance tickets table ready."
        )

    except Error as e:

        print(
            "Maintenance ticket table error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CREATE SENSOR TABLE
# ==========================================================

def create_sensor_table():

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sensor_readings (

                reading_id INT
                    AUTO_INCREMENT PRIMARY KEY,

                light_id INT NOT NULL,

                voltage FLOAT NULL,

                current FLOAT NULL,

                power_consumption FLOAT NULL,

                light_intensity FLOAT NULL,

                temperature FLOAT NULL,

                reading_time DATETIME
                    DEFAULT CURRENT_TIMESTAMP

            )
            """
        )

        connection.commit()

        print("Sensor readings table ready.")

    except Error as e:

        print(
            "Sensor table error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# DATABASE SCHEMA COMPATIBILITY
# ==========================================================

def ensure_table_schema():

    connection = get_db_connection()

    if not connection:

        print(
            "Schema migration skipped: "
            "database unavailable."
        )

        return

    cursor = None

    try:

        cursor = connection.cursor()

        # --------------------------------------------------
        # TECHNICIANS
        # --------------------------------------------------

        if table_exists("technicians"):

            ensure_column(
                cursor,
                "technicians",
                "name",
                "VARCHAR(100) NULL"
            )

            ensure_column(
                cursor,
                "technicians",
                "phone",
                "VARCHAR(30) NULL"
            )

            ensure_column(
                cursor,
                "technicians",
                "email",
                "VARCHAR(150) NULL"
            )

            ensure_column(
                cursor,
                "technicians",
                "specialization",
                "VARCHAR(150) NULL"
            )

            ensure_column(
                cursor,
                "technicians",
                "availability",
                "VARCHAR(50) DEFAULT 'Available'"
            )

            ensure_column(
                cursor,
                "technicians",
                "created_at",
                "TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP"
            )

            # Older schema compatibility
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM information_schema.columns
                WHERE table_schema = %s
                AND table_name = 'technicians'
                AND column_name = 'technician_name'
                """,
                (DB_CONFIG["database"],)
            )

            if cursor.fetchone()[0] > 0:

                cursor.execute(
                    """
                    UPDATE technicians

                    SET name = technician_name

                    WHERE
                        (name IS NULL OR name = '')
                        AND technician_name IS NOT NULL
                    """
                )

        # --------------------------------------------------
        # MAINTENANCE TICKETS
        # --------------------------------------------------

        if table_exists(
            "maintenance_tickets"
        ):

            ensure_column(
                cursor,
                "maintenance_tickets",
                "ticket_code",
                "VARCHAR(100) NULL"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "technician_id",
                "INT NULL"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "title",
                "VARCHAR(200) NULL"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "description",
                "TEXT NULL"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "priority",
                "VARCHAR(30) DEFAULT 'Medium'"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "status",
                "VARCHAR(50) DEFAULT 'Open'"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "created_at",
                "TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "assigned_at",
                "DATETIME NULL"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "started_at",
                "DATETIME NULL"
            )

            ensure_column(
                cursor,
                "maintenance_tickets",
                "resolved_at",
                "DATETIME NULL"
            )

            cursor.execute(
                """
                UPDATE maintenance_tickets
                SET priority = 'Medium'
                WHERE priority IS NULL
                OR priority = ''
                """
            )

            cursor.execute(
                """
                UPDATE maintenance_tickets
                SET status = 'Open'
                WHERE status IS NULL
                OR status = ''
                """
            )

            cursor.execute(
                """
                UPDATE maintenance_tickets
                SET title = 'Street Light Maintenance'
                WHERE title IS NULL
                OR title = ''
                """
            )

            # Generate codes for older tickets
            cursor.execute(
                """
                SELECT ticket_id
                FROM maintenance_tickets
                WHERE ticket_code IS NULL
                OR ticket_code = ''
                """
            )

            old_tickets = cursor.fetchall()

            for row in old_tickets:

                ticket_id = row[0]

                code = (
                    f"OLD-{datetime.now().strftime('%Y%m%d')}-"
                    f"{ticket_id}-{random.randint(1000,9999)}"
                )

                cursor.execute(
                    """
                    UPDATE maintenance_tickets
                    SET ticket_code = %s
                    WHERE ticket_id = %s
                    """,
                    (
                        code,
                        ticket_id
                    )
                )

        # --------------------------------------------------
        # SENSOR READINGS
        # --------------------------------------------------

        if table_exists(
            "sensor_readings"
        ):

            ensure_column(
                cursor,
                "sensor_readings",
                "light_intensity",
                "FLOAT NULL"
            )

            ensure_column(
                cursor,
                "sensor_readings",
                "temperature",
                "FLOAT NULL"
            )

        # --------------------------------------------------
        # NOTIFICATIONS
        # --------------------------------------------------

        if table_exists(
            "notifications"
        ):

            ensure_column(
                cursor,
                "notifications",
                "title",
                "VARCHAR(200) NULL"
            )

            ensure_column(
                cursor,
                "notifications",
                "message",
                "TEXT NULL"
            )

            ensure_column(
                cursor,
                "notifications",
                "event_time",
                "DATETIME NULL DEFAULT CURRENT_TIMESTAMP"
            )

        # --------------------------------------------------
        # FAULT EVENTS
        # --------------------------------------------------

        if (
            not table_exists("fault_events")
            and table_exists("street_lights")
        ):

            cursor.execute(
                """
                CREATE TABLE fault_events (

                    event_id INT
                        AUTO_INCREMENT PRIMARY KEY,

                    light_id INT NOT NULL,

                    previous_status VARCHAR(50),

                    new_status VARCHAR(50),

                    event_time DATETIME
                        DEFAULT CURRENT_TIMESTAMP

                )
                """
            )

            print(
                "Created missing table: fault_events"
            )

        connection.commit()

        print(
            "Database schema compatibility "
            "check completed."
        )

    except Error as e:

        connection.rollback()

        print(
            "Schema migration error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# EMAIL
# ==========================================================

def send_email(
    recipient,
    subject,
    body
):

    if (
        not SENDER_EMAIL
        or not SENDER_APP_PASSWORD
        or "PASTE_YOUR_16_CHARACTER"
        in SENDER_APP_PASSWORD
    ):

        print(
            "Email skipped: Gmail is not configured."
        )

        return False

    try:

        message = MIMEMultipart()

        message["From"] = SENDER_EMAIL

        message["To"] = recipient

        message["Subject"] = subject

        message.attach(
            MIMEText(
                body,
                "plain"
            )
        )

        server = smtplib.SMTP(
            SMTP_SERVER,
            SMTP_PORT
        )

        server.starttls()

        server.login(
            SENDER_EMAIL,
            SENDER_APP_PASSWORD
        )

        server.sendmail(
            SENDER_EMAIL,
            recipient,
            message.as_string()
        )

        server.quit()

        print(
            "Email sent to:",
            recipient
        )

        return True

    except Exception as e:

        print(
            "Email error:",
            e
        )

        return False


# ==========================================================
# SEND EMAIL TO CURRENTLY LOGGED-IN USER ONLY
# ==========================================================

def send_notification_to_current_user(
    subject,
    body
):

    # IMPORTANT:
    # Automatic background threads do not reliably share
    # Flask request sessions.
    #
    # Therefore the recipient is captured when an event
    # occurs through a logged-in request.
    #
    # For automatic monitor events, use the current
    # active_user_email variable below.

    recipient = get_active_user_email()

    if not recipient:

        print(
            "No logged-in user. "
            "Email notification not sent."
        )

        return False

    threading.Thread(
        target=send_email,
        args=(
            recipient,
            subject,
            body
        ),
        daemon=True
    ).start()

    print(
        "Email notification queued for:",
        recipient
    )

    return True


# ==========================================================
# ACTIVE USER
# ==========================================================

active_user_lock = threading.Lock()

active_user_email = None


def set_active_user(email):

    global active_user_email

    with active_user_lock:

        active_user_email = email


def clear_active_user(email=None):

    global active_user_email

    with active_user_lock:

        if (
            email is None
            or active_user_email == email
        ):

            active_user_email = None


def get_active_user_email():

    with active_user_lock:

        return active_user_email


# ==========================================================
# NOTIFICATION DATABASE RECORD
# ==========================================================

def save_notification(
    light_id,
    title,
    message,
    previous_status=None,
    new_status=None
):

    if not table_exists(
        "notifications"
    ):

        return

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor()

        columns = get_table_columns(
            "notifications"
        )

        available = set(columns)

        insert_columns = []
        values = []

        if "light_id" in available:

            insert_columns.append(
                "light_id"
            )

            values.append(light_id)

        if "title" in available:

            insert_columns.append(
                "title"
            )

            values.append(title)

        if "message" in available:

            insert_columns.append(
                "message"
            )

            values.append(message)

        elif (
            "notification_message"
            in available
        ):

            insert_columns.append(
                "notification_message"
            )

            values.append(message)

        if (
            "previous_status"
            in available
        ):

            insert_columns.append(
                "previous_status"
            )

            values.append(
                previous_status
            )

        if (
            "new_status"
            in available
        ):

            insert_columns.append(
                "new_status"
            )

            values.append(
                new_status
            )

        if "event_time" in available:

            insert_columns.append(
                "event_time"
            )

            values.append(
                datetime.now()
            )

        if not insert_columns:
            return

        placeholders = ", ".join(
            ["%s"] * len(values)
        )

        query = f"""
            INSERT INTO notifications
            ({", ".join(insert_columns)})
            VALUES ({placeholders})
        """

        cursor.execute(
            query,
            values
        )

        connection.commit()

    except Error as e:

        print(
            "Notification database error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# FAULT RECORD
# ==========================================================

def create_fault_record(
    light_id,
    fault_type="Automatic Detection",
    severity="Medium"
):

    if not table_exists("faults"):
        return None

    connection = get_db_connection()

    if not connection:
        return None

    cursor = None

    try:

        cursor = connection.cursor()

        columns = get_table_columns(
            "faults"
        )

        available = set(columns)

        insert_columns = []
        values = []

        if "light_id" in available:

            insert_columns.append(
                "light_id"
            )

            values.append(
                light_id
            )

        if "fault_type" in available:

            insert_columns.append(
                "fault_type"
            )

            values.append(
                fault_type
            )

        if "fault_severity" in available:

            insert_columns.append(
                "fault_severity"
            )

            values.append(
                severity
            )

        if "detected_time" in available:

            insert_columns.append(
                "detected_time"
            )

            values.append(
                datetime.now()
            )

        if not insert_columns:
            return None

        placeholders = ", ".join(
            ["%s"] * len(values)
        )

        query = f"""
            INSERT INTO faults
            ({", ".join(insert_columns)})
            VALUES ({placeholders})
        """

        cursor.execute(
            query,
            values
        )

        connection.commit()

        return cursor.lastrowid

    except Error as e:

        print(
            "Fault creation error:",
            e
        )

        return None

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# RESOLVE LATEST FAULT
# ==========================================================

def resolve_latest_fault(
    light_id
):

    if not table_exists("faults"):
        return

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor()

        columns = get_table_columns(
            "faults"
        )

        if "resolved_time" in columns:

            cursor.execute(
                """
                SELECT fault_id

                FROM faults

                WHERE light_id = %s

                AND resolved_time IS NULL

                ORDER BY fault_id DESC

                LIMIT 1
                """,
                (light_id,)
            )

            row = cursor.fetchone()

            if row:

                cursor.execute(
                    """
                    UPDATE faults

                    SET resolved_time = %s

                    WHERE fault_id = %s
                    """,
                    (
                        datetime.now(),
                        row[0]
                    )
                )

        elif "status" in columns:

            cursor.execute(
                """
                SELECT fault_id

                FROM faults

                WHERE light_id = %s

                AND (
                    status IS NULL
                    OR status != 'Resolved'
                )

                ORDER BY fault_id DESC

                LIMIT 1
                """,
                (light_id,)
            )

            row = cursor.fetchone()

            if row:

                cursor.execute(
                    """
                    UPDATE faults

                    SET status = 'Resolved'

                    WHERE fault_id = %s
                    """,
                    (row[0],)
                )

        connection.commit()

    except Error as e:

        print(
            "Fault resolution error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# SET LIGHT STATUS
# ==========================================================

def set_light_status(light_id, status):
    connection = get_db_connection()

    if not connection:
        return False

    # Convert application status names to valid database values
    status_map = {
        "Working": "ON",
        "ON": "ON",
        "Off": "OFF",
        "OFF": "OFF",
        "Faulty": "FAULT",
        "FAULT": "FAULT",
        "Maintenance": "MAINTENANCE",
        "MAINTENANCE": "MAINTENANCE"
    }

    db_status = status_map.get(status, status)

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE street_lights
            SET status = %s
            WHERE light_id = %s
            """,
            (db_status, light_id)
        )

        connection.commit()
        return cursor.rowcount > 0

    except Error as e:
        print("Status update error:", e)
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()



# ==========================================================
# GET LATEST SENSOR READING
# ==========================================================

def get_latest_sensor_reading(
    light_id
):

    if not table_exists(
        "sensor_readings"
    ):

        return None

    connection = get_db_connection()

    if not connection:
        return None

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *

            FROM sensor_readings

            WHERE light_id = %s

            ORDER BY reading_time DESC

            LIMIT 1
            """,
            (light_id,)
        )

        return cursor.fetchone()

    except Error as e:

        print(
            "Sensor reading error:",
            e
        )

        return None

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# SENSOR ANALYSIS
# ==========================================================

def analyse_sensor_reading(
    reading
):

    if not reading:

        return {
            "fault": False,
            "severity": "Low",
            "reason": "No sensor reading available"
        }

    voltage = reading.get(
        "voltage"
    )

    current = reading.get(
        "current"
    )

    power = reading.get(
    "power",
    reading.get("power_consumption")

    )

    voltage = (
        float(voltage)
        if voltage is not None
        else 0
    )

    current = (
        float(current)
        if current is not None
        else 0
    )

    power = (
        float(power)
        if power is not None
        else 0
    )

    reasons = []

    severity = "Low"

    # Complete power/lamp failure
    if (
        voltage < 50
        and current < 0.05
        and power < 5
    ):

        reasons.append(
            f"Power/lamp failure: "
            f"{voltage:.1f} V, "
            f"{current:.2f} A, "
            f"{power:.1f} W"
        )

        severity = "High"

    # High voltage
    elif voltage > 280:

        reasons.append(
            f"High voltage: {voltage:.1f} V"
        )

        severity = "High"

    # Low but non-zero voltage
    elif (
        voltage > 0
        and voltage < 160
    ):

        reasons.append(
            f"Abnormal voltage: "
            f"{voltage:.1f} V"
        )

        severity = "High"

    # Low current
    if (
        current < 0.05
        and voltage > 160
    ):

        reasons.append(
            f"Low current: "
            f"{current:.2f} A"
        )

        if severity != "High":
            severity = "Medium"

    # Low power
    if (
        power < 1
        and voltage > 160
    ):

        reasons.append(
            f"Low power: "
            f"{power:.1f} W"
        )

        if severity != "High":
            severity = "Medium"

    return {
        "fault": len(reasons) > 0,
        "severity": severity,
        "reason": "; ".join(reasons)
    }


# ==========================================================
# CREATE TICKET CODE
# ==========================================================

def generate_ticket_code(
    prefix="TKT"
):

    return (
        f"{prefix}-"
        f"{datetime.now().strftime('%Y%m%d%H%M%S')}-"
        f"{random.randint(100000,999999)}"
    )


# ==========================================================
# GET LIGHT INFORMATION
# ==========================================================

def get_light_info(
    light_id
):

    connection = get_db_connection()

    if not connection:
        return None

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                sl.light_id,
                sl.light_code,
                sl.status,
                sl.light_type,
                sl.wattage,
                l.area_name,
                l.street_name,
                l.latitude,
                l.longitude

            FROM street_lights sl

            LEFT JOIN locations l
                ON sl.location_id =
                   l.location_id

            WHERE sl.light_id = %s
            """,
            (light_id,)
        )

        return cursor.fetchone()

    except Error as e:

        print(
            "Light lookup error:",
            e
        )

        return None

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CHECK OPEN TICKET
# ==========================================================

def get_open_ticket(
    light_id
):

    if not table_exists(
        "maintenance_tickets"
    ):

        return None

    connection = get_db_connection()

    if not connection:
        return None

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *

            FROM maintenance_tickets

            WHERE light_id = %s

            AND status NOT IN
                ('Resolved', 'Closed')

            ORDER BY ticket_id DESC

            LIMIT 1
            """,
            (light_id,)
        )

        return cursor.fetchone()

    except Error as e:

        print(
            "Open ticket lookup error:",
            e
        )

        return None

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CREATE AUTOMATIC MAINTENANCE TICKET
# ==========================================================

def create_automatic_ticket(
    light_id,
    severity,
    reason
):

    connection = get_db_connection()

    if not connection:
        return None

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        light = get_light_info(
            light_id
        )

        if not light:
            return None

        # Avoid duplicate open tickets
        existing = get_open_ticket(
            light_id
        )

        if existing:

            return existing.get(
                "ticket_id"
            )

        if severity == "High":

            priority = "High"

        elif severity == "Medium":

            priority = "Medium"

        else:

            priority = "Low"

        title = (
            "Automatic Predictive "
            "Maintenance Alert"
        )

        description = (
            f"Automatic sensor analysis detected "
            f"a potential street light problem. "
            f"Reason: {reason}"
        )

        ticket_code = generate_ticket_code(
            "AUTO"
        )

        cursor.execute(
            """
            INSERT INTO maintenance_tickets
            (
                ticket_code,
                light_id,
                title,
                description,
                priority,
                status
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                'Open'
            )
            """,
            (
                ticket_code,
                light_id,
                title,
                description,
                priority
            )
        )

        connection.commit()

        ticket_id = cursor.lastrowid

        print(
            f"Automatic ticket created: "
            f"{ticket_code}"
        )

        # Try automatic technician assignment
        technician_id = assign_first_available_technician(
            ticket_id
        )

        return ticket_id

    except Error as e:

        connection.rollback()

        print(
            "Automatic ticket error:",
            e
        )

        return None

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# ASSIGN FIRST AVAILABLE TECHNICIAN
# ==========================================================

def assign_first_available_technician(
    ticket_id
):

    connection = get_db_connection()

    if not connection:
        return None

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                technician_id,
                name,
                email,
                specialization,
                availability

            FROM technicians

            WHERE LOWER(
                COALESCE(
                    availability,
                    'Available'
                )
            ) IN
                (
                    'available',
                    'free',
                    'active'
                )

            ORDER BY technician_id

            LIMIT 1
            """
        )

        technician = cursor.fetchone()

        if not technician:

            print(
                "No available technician "
                "for automatic assignment."
            )

            return None

        cursor.execute(
            """
            UPDATE maintenance_tickets

            SET
                technician_id = %s,
                status = 'Assigned',
                assigned_at = %s

            WHERE ticket_id = %s
            """,
            (
                technician["technician_id"],
                datetime.now(),
                ticket_id
            )
        )

        cursor.execute(
            """
            UPDATE technicians

            SET availability = 'Busy'

            WHERE technician_id = %s
            """,
            (
                technician["technician_id"],
            )
        )

        connection.commit()

        print(
            f"Technician "
            f"{technician['name']} "
            f"assigned to ticket "
            f"#{ticket_id}"
        )

        return technician[
            "technician_id"
        ]

    except Error as e:

        connection.rollback()

        print(
            "Automatic technician assignment error:",
            e
        )

        return None

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# FREE TECHNICIAN AFTER RESOLUTION
# ==========================================================

def free_ticket_technician(
    ticket_id
):

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT technician_id

            FROM maintenance_tickets

            WHERE ticket_id = %s
            """,
            (ticket_id,)
        )

        ticket = cursor.fetchone()

        if (
            ticket
            and ticket.get("technician_id")
        ):

            cursor.execute(
                """
                UPDATE technicians

                SET availability = 'Available'

                WHERE technician_id = %s
                """,
                (
                    ticket[
                        "technician_id"
                    ],
                )
            )

            connection.commit()

    except Error as e:

        print(
            "Technician release error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# HOME PAGE
# ==========================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.route("/health")
def health():

    connection = get_db_connection()

    if connection:

        connection.close()

        return jsonify({
            "status": "running",
            "database": "connected",
            "message":
                "Street Light Monitoring System API is running successfully"
        })

    return jsonify({
        "status": "running",
        "database": "disconnected",
        "message":
            "Flask is running but database connection failed"
    }), 500


# ==========================================================
# REGISTER
# ==========================================================


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not name or not email or not password:
        return jsonify({
            "success": False,
            "message": "Name, email and password are required."
        }), 400

    connection = get_db_connection()
    if not connection:
        return jsonify({
            "success": False,
            "message": "Cannot connect to database."
        }), 500

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT user_id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "An account with this email already exists."
            }), 409

        password_hash = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users
                (username, full_name, email, password_hash, role)
            VALUES
                (%s, %s, %s, %s, 'TECHNICIAN')
            """,
            (email, name, email, password_hash)
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Registration successful. You can now login."
        })

    except Error as e:
        connection.rollback()
        print("Registration error:", e)

        return jsonify({
            "success": False,
            "message": "Registration failed.",
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()

# ==========================================================
# LOGIN
# ==========================================================


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email and password are required."
        }), 400

    connection = get_db_connection()
    if not connection:
        return jsonify({
            "success": False,
            "message": "Cannot connect to database."
        }), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                user_id,
                full_name,
                email,
                password_hash,
                role
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "success": False,
                "message": "Invalid email or password."
            }), 401

        if not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "success": False,
                "message": "Invalid email or password."
            }), 401

        session["user_id"] = user["user_id"]
        session["name"] = user["full_name"] or user["email"]
        session["email"] = user["email"]

        set_active_user(user["email"])

        return jsonify({
            "success": True,
            "message": "Login successful.",
            "user": {
                "id": user["user_id"],
                "name": user["full_name"] or user["email"],
                "email": user["email"]
            }
        })

    except Error as e:
        print("Login error:", e)
        return jsonify({
            "success": False,
            "message": "Login failed."
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()
# ==========================================================
# CHECK LOGIN
# ==========================================================

@app.route(
    "/check-login",
    methods=["GET"]
)
def check_login():

    if "user_id" not in session:

        return jsonify({
            "logged_in": False
        })

    set_active_user(
        session.get("email")
    )

    return jsonify({
        "logged_in": True,
        "user": {
            "id":
                session.get(
                    "user_id"
                ),
            "name":
                session.get(
                    "name"
                ),
            "email":
                session.get(
                    "email"
                )
        }
    })


# ==========================================================
# LOGOUT
# ==========================================================

@app.route(
    "/logout",
    methods=["POST"]
)
def logout():

    email = session.get(
        "email"
    )

    clear_active_user(
        email
    )

    session.clear()

    return jsonify({
        "success": True,
        "message":
            "Logged out successfully."
    })


# ==========================================================
# GET STREET LIGHTS
# ==========================================================


@app.route(
    "/streetlights",
    methods=["GET"]
)
def get_streetlights():

    connection = get_db_connection()

    if not connection:
        return jsonify({
            "success": False,
            "message": "Database connection failed."
        }), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                sl.light_id,
                sl.light_code,
                l.area_name,
                l.street_name,
                l.latitude,
                l.longitude,
                sl.light_type,
                sl.wattage,
                sl.status,

                (
                    SELECT COUNT(*)
                    FROM faults f
                    WHERE f.light_id = sl.light_id
                ) AS fault_count,

                sr.voltage AS voltage,
                sr.current AS current,
                sr.power_consumption AS power_consumption,
                sr.light_intensity AS light_intensity,
                sr.temperature AS temperature,
                sr.reading_time AS last_reading_time

            FROM street_lights sl

            LEFT JOIN locations l
                ON sl.location_id = l.location_id

            LEFT JOIN sensor_readings sr
                ON sr.reading_id = (
                    SELECT sr2.reading_id
                    FROM sensor_readings sr2
                    WHERE sr2.light_id = sl.light_id
                    ORDER BY sr2.reading_id DESC
                    LIMIT 1
                )

            ORDER BY sl.light_id
        """)

        lights = cursor.fetchall()

        for light in lights:
            risk = calculate_light_risk(light)

            light["risk_score"] = risk["risk_score"]
            light["risk_level"] = risk["risk_level"]
            light["prediction"] = risk["prediction"]

        return jsonify({
            "success": True,
            "streetlights": lights
        })

    except Exception as e:
        print("Street light error:", e)

        return jsonify({
            "success": False,
            "message": "Could not load street lights.",
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        connection.close()

# ==========================================================
# UPDATE STATUS
# Supports POST and PUT
# ==========================================================

@app.route(
    "/update-status/<int:light_id>",
    methods=["POST", "PUT"]
)
def update_status(
    light_id
):

    if not login_required():

        return jsonify({
            "success": False,
            "message":
                "Please login before updating a street light."
        }), 401

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )

    status = data.get(
        "status"
    )

    allowed_statuses = [
        "Working",
        "Faulty",
        "Under Maintenance"
    ]

    if status not in allowed_statuses:

        return jsonify({
            "success": False,
            "message":
                "Invalid status."
        }), 400

    light = get_light_info(
        light_id
    )

    if not light:

        return jsonify({
            "success": False,
            "message":
                "Street light not found."
        }), 404

    previous_status = (
        light["status"]
    )

    if previous_status == status:

        return jsonify({
            "success": True,
            "message":
                f'{light["light_code"]} is already {status}.',
            "light_code":
                light["light_code"],
            "new_status":
                status
        })

    set_light_status(
        light_id,
        status
    )

    # Save status event
    if table_exists(
        "fault_events"
    ):

        connection = get_db_connection()

        if connection:

            cursor = None

            try:

                cursor = connection.cursor()

                cursor.execute(
                    """
                    INSERT INTO fault_events
                    (
                        light_id,
                        previous_status,
                        new_status,
                        event_time
                    )

                    VALUES
                    (
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        light_id,
                        previous_status,
                        status,
                        datetime.now()
                    )
                )

                connection.commit()

            except Error as e:

                print(
                    "Fault event error:",
                    e
                )

            finally:

                if cursor:
                    cursor.close()

                connection.close()

    fault_id = None

    # ------------------------------------------------------
    # FAULTY
    # ------------------------------------------------------

    if status == "Faulty":

        fault_id = create_fault_record(
            light_id,
            "Manual Fault Detection",
            "High"
        )

        subject = (
            f"🚨 Street Light Fault Alert - "
            f"{light['light_code']}"
        )

        body = f"""
STREET LIGHT FAULT ALERT
========================================

Street Light Code: {light['light_code']}
Area: {light['area_name']}
Street: {light['street_name']}

Previous Status: {previous_status}
Current Status: Faulty

GPS Location:
{light['latitude']}, {light['longitude']}

Fault ID: {fault_id or "N/A"}

Action required:
Please inspect and repair the street light.

Centralized Street Light Monitoring System
"""

        save_notification(
            light_id,
            "Street Light Fault",
            body,
            previous_status,
            "Faulty"
        )

        send_notification_to_current_user(
            subject,
            body
        )

        # Create maintenance ticket
        ticket_id = create_automatic_ticket(
            light_id,
            "High",
            "Manual fault marked by user."
        )

    # ------------------------------------------------------
    # WORKING
    # ------------------------------------------------------

    elif status == "Working":

        resolve_latest_fault(
            light_id
        )

        # Resolve open tickets
        resolve_open_tickets_for_light(
            light_id
        )

        subject = (
            f"✅ Street Light Restored - "
            f"{light['light_code']}"
        )

        body = f"""
STREET LIGHT RESTORED
========================================

Street Light Code: {light['light_code']}
Area: {light['area_name']}
Street: {light['street_name']}

Current Status: Working

GPS Location:
{light['latitude']}, {light['longitude']}

The street light has been restored
to working status.

Centralized Street Light Monitoring System
"""

        save_notification(
            light_id,
            "Street Light Restored",
            body,
            previous_status,
            "Working"
        )

        send_notification_to_current_user(
            subject,
            body
        )

    # ------------------------------------------------------
    # MAINTENANCE
    # ------------------------------------------------------

    elif status == "Under Maintenance":

        subject = (
            f"🔧 Street Light Under Maintenance - "
            f"{light['light_code']}"
        )

        body = f"""
STREET LIGHT UNDER MAINTENANCE
========================================

Street Light Code: {light['light_code']}
Area: {light['area_name']}
Street: {light['street_name']}

Current Status: Under Maintenance

GPS Location:
{light['latitude']}, {light['longitude']}

Maintenance is required for this
street light.

Centralized Street Light Monitoring System
"""

        save_notification(
            light_id,
            "Street Light Maintenance",
            body,
            previous_status,
            "Under Maintenance"
        )

        send_notification_to_current_user(
            subject,
            body
        )

    return jsonify({
        "success": True,
        "message":
            f'{light["light_code"]} status updated to {status}.',
        "light_code":
            light["light_code"],
        "previous_status":
            previous_status,
        "new_status":
            status,
        "fault_id":
            fault_id
    })


# ==========================================================
# ADD SENSOR READING
# ==========================================================

# ==========================================================
# ADD SENSOR READING API
# ==========================================================

@app.route("/add-sensor-reading", methods=["POST"])
def add_sensor_reading():

    data = request.get_json(silent=True) or {}

    light_id = data.get("light_id")
    voltage = data.get("voltage")
    current = data.get("current")

    # Accept both ESP32 and database field names
    power = data.get(
        "power",
        data.get("power_consumption")
    )

    light_intensity = data.get("light_intensity")
    temperature = data.get("temperature")

    # Validate required fields
    if light_id is None:
        return jsonify({
            "success": False,
            "message": "light_id is required."
        }), 400

    try:
        light_id = int(light_id)
        voltage = float(voltage) if voltage is not None else 0.0
        current = float(current) if current is not None else 0.0
        power = float(power) if power is not None else 0.0

        if light_intensity is not None:
            light_intensity = float(light_intensity)

        if temperature is not None:
            temperature = float(temperature)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Sensor values must be valid numbers."
        }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({
            "success": False,
            "message": "Database connection failed."
        }), 500

    cursor = None

    try:
        cursor = connection.cursor()

        columns = get_table_columns("sensor_readings")

        insert_columns = [
            "light_id",
            "voltage",
            "current",
            "power_consumption"
        ]

        values = [
            light_id,
            voltage,
            current,
            power
        ]

        if "light_intensity" in columns:
            insert_columns.append("light_intensity")
            values.append(light_intensity)

        if "temperature" in columns:
            insert_columns.append("temperature")
            values.append(temperature)

        placeholders = ", ".join(["%s"] * len(values))

        sql = f"""
            INSERT INTO sensor_readings
            ({", ".join(insert_columns)})
            VALUES ({placeholders})
        """

        cursor.execute(sql, values)
        connection.commit()

        # Analyze the values received in this request
        analysis = analyse_sensor_reading({
            "voltage": voltage,
            "current": current,
            "power_consumption": power
        })

        if analysis["fault"]:

            # Database enum value must be FAULT
            set_light_status(light_id, "FAULT")

            create_fault_record(
                light_id,
                "Sensor Anomaly",
                analysis["severity"]
            )

            create_automatic_ticket(
                light_id,
                analysis["severity"],
                analysis["reason"]
            )

        print(
            f"Sensor reading received: "
            f"light_id={light_id}, "
            f"voltage={voltage:.2f} V, "
            f"current={current:.3f} A, "
            f"power={power:.2f} W"
        )

        return jsonify({
            "success": True,
            "message": "Sensor reading added.",
            "received": {
                "light_id": light_id,
                "voltage": voltage,
                "current": current,
                "power": power
            },
            "analysis": analysis
        }), 200

    except Exception as e:
        connection.rollback()

        print("Sensor insert/analysis error:", e)

        return jsonify({
            "success": False,
            "message": "Could not process sensor reading.",
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        connection.close()





# ==========================================================
# SENSOR STATUS
# ==========================================================

@app.route(
    "/sensor-status",
    methods=["GET"]
)
def sensor_status():

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "sensors": []
        }), 500

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                sl.light_id,

                sl.light_code,

                sl.status,

                sr.voltage,

                sr.current,

                sr.power_consumption,

                sr.light_intensity,

                sr.temperature,

                sr.reading_time

            FROM street_lights sl

            LEFT JOIN sensor_readings sr

                ON sr.reading_id = (

                    SELECT MAX(sr2.reading_id)

                    FROM sensor_readings sr2

                    WHERE sr2.light_id =
                          sl.light_id

                )

            ORDER BY sl.light_id
            """
        )

        rows = cursor.fetchall()

        return jsonify({
            "success": True,
            "sensors": rows
        })

    except Error as e:

        print(
            "Sensor status error:",
            e
        )

        return jsonify({
            "success": False,
            "sensors": []
        })

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# SIMULATE FAULT
# ==========================================================

@app.route(
    "/simulate-fault/<int:light_id>",
    methods=["POST"]
)
def simulate_fault(
    light_id
):

    light = get_light_info(
        light_id
    )

    if not light:

        return jsonify({
            "success": False,
            "message":
                "Street light not found."
        }), 404

    set_light_status(
        light_id,
        "Faulty"
    )

    fault_id = create_fault_record(
        light_id,
        "Simulated Fault",
        "High"
    )

    ticket_id = create_automatic_ticket(
        light_id,
        "High",
        "Simulated street light fault."
    )

    message = (
        f"Street light "
        f"{light['light_code']} "
        f"has been marked as Faulty."
    )

    save_notification(
        light_id,
        "Simulated Fault",
        message,
        light["status"],
        "Faulty"
    )

    send_notification_to_current_user(
        "🚨 Street Light Fault Alert",
        message
    )

    return jsonify({
        "success": True,
        "message": message,
        "fault_id": fault_id,
        "ticket_id": ticket_id
    })


# ==========================================================
# DASHBOARD SUMMARY
# ==========================================================

@app.route(
    "/dashboard-summary",
    methods=["GET"]
)
def dashboard_summary():

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "message":
                "Database connection failed."
        }), 500

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM street_lights
            """
        )

        total = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT COUNT(*)

            FROM street_lights

            WHERE status = 'Working'
            """
        )

        working = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT COUNT(*)

            FROM street_lights

            WHERE status = 'Faulty'
            """
        )

        faulty = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT COUNT(*)

            FROM street_lights

            WHERE status =
                'Under Maintenance'
            """
        )

        maintenance = (
            cursor.fetchone()[0]
        )

        return jsonify({
            "success": True,
            "totalLights": total,
            "workingLights": working,
            "faultyLights": faulty,
            "maintenanceLights":
                maintenance
        })

    except Error as e:

        print(
            "Dashboard summary error:",
            e
        )

        return jsonify({
            "success": False,
            "message":
                "Could not load dashboard summary."
        }), 500

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# LIVE LOCATIONS
# ==========================================================

@app.route(
    "/live-locations",
    methods=["GET"]
)
def live_locations():

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "locations": []
        }), 500

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                sl.light_id,

                sl.light_code,

                l.area_name,

                l.street_name,

                l.latitude,

                l.longitude,

                sl.status

            FROM street_lights sl

            LEFT JOIN locations l
                ON sl.location_id =
                   l.location_id

            ORDER BY sl.light_id
            """
        )

        locations = cursor.fetchall()

        return jsonify({
            "success": True,
            "locations":
                locations
        })

    except Error as e:

        print(
            "Live location error:",
            e
        )

        return jsonify({
            "success": False,
            "locations": []
        })

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CREATE MAINTENANCE TICKET
# ==========================================================

@app.route(
    "/create-ticket",
    methods=["POST"]
)
def create_ticket():

    if not login_required():

        return jsonify({
            "success": False,
            "message":
                "Please login before creating a ticket."
        }), 401

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )

    light_id = data.get(
        "light_id"
    )

    title = str(
        data.get(
            "title",
            "Street Light Maintenance"
        )
    ).strip()

    description = str(
        data.get(
            "description",
            ""
        )
    ).strip()

    priority = str(
        data.get(
            "priority",
            "Medium"
        )
    ).strip()

    if not light_id:

        return jsonify({
            "success": False,
            "message":
                "Please select a street light."
        }), 400

    if not description:

        return jsonify({
            "success": False,
            "message":
                "Please enter a description."
        }), 400

    if priority not in [
        "Low",
        "Medium",
        "High",
        "Critical"
    ]:

        priority = "Medium"

    light = get_light_info(
        light_id
    )

    if not light:

        return jsonify({
            "success": False,
            "message":
                "Selected street light does not exist."
        }), 404

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "message":
                "Database connection failed."
        }), 500

    cursor = None

    try:

        cursor = connection.cursor()

        ticket_code = (
            generate_ticket_code(
                "TKT"
            )
        )

        columns = get_table_columns(
            "maintenance_tickets"
        )

        if "ticket_code" in columns:

            cursor.execute(
                """
                INSERT INTO maintenance_tickets

                (
                    ticket_code,
                    light_id,
                    title,
                    description,
                    priority,
                    status
                )

                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    'Open'
                )
                """,
                (
                    ticket_code,
                    light_id,
                    title,
                    description,
                    priority
                )
            )

        else:

            cursor.execute(
                """
                INSERT INTO maintenance_tickets

                (
                    light_id,
                    title,
                    description,
                    priority,
                    status
                )

                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    'Open'
                )
                """,
                (
                    light_id,
                    title,
                    description,
                    priority
                )
            )

        connection.commit()

        ticket_id = (
            cursor.lastrowid
        )

        subject = (
            f"🎫 New Maintenance Ticket - "
            f"{light['light_code']}"
        )

        body = f"""
NEW MAINTENANCE TICKET
========================================

Ticket ID: #{ticket_id}

Ticket Code:
{ticket_code}

Street Light:
{light['light_code']}

Area:
{light['area_name']}

Street:
{light['street_name']}

Priority:
{priority}

Description:
{description}

Current Light Status:
{light['status']}

Created By:
{session.get('email')}

Centralized Street Light Monitoring System
"""

        save_notification(
            light_id,
            "New Maintenance Ticket",
            body
        )

        send_notification_to_current_user(
            subject,
            body
        )

        return jsonify({
            "success": True,
            "message":
                f"Ticket {ticket_code} created successfully.",
            "ticket_id":
                ticket_id,
            "ticket_code":
                ticket_code
        })

    except Error as e:

        connection.rollback()

        print(
            "Ticket creation MySQL error:",
            e
        )

        return jsonify({
            "success": False,
            "message":
                "Could not create ticket.",
            "error":
                str(e)
        }), 500

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# GET TICKETS
# ==========================================================

@app.route(
    "/tickets",
    methods=["GET"]
)
def get_tickets():

    connection = get_db_connection()

    if not connection:
        return jsonify([])

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        columns = get_table_columns(
            "maintenance_tickets"
        )

        ticket_code_sql = (
            "mt.ticket_code"
            if "ticket_code" in columns
            else "NULL AS ticket_code"
        )

        started_sql = (
            "mt.started_at"
            if "started_at" in columns
            else "NULL AS started_at"
        )

        cursor.execute(
            f"""
            SELECT

                mt.ticket_id,

                {ticket_code_sql},

                mt.light_id,

                sl.light_code,

                l.area_name,

                l.street_name,

                mt.technician_id,

                COALESCE(
                    t.name,
                    'Not Assigned'
                ) AS technician_name,

                mt.title,

                mt.description,

                mt.priority,

                mt.status,

                mt.created_at
                    AS created_time,

                mt.assigned_at,

                {started_sql},

                mt.resolved_at

            FROM maintenance_tickets mt

            LEFT JOIN street_lights sl
                ON mt.light_id =
                   sl.light_id

            LEFT JOIN locations l
                ON sl.location_id =
                   l.location_id

            LEFT JOIN technicians t
                ON mt.technician_id =
                   t.technician_id

            ORDER BY
                mt.ticket_id DESC
            """
        )

        return jsonify(
            cursor.fetchall()
        )

    except Error as e:

        print(
            "Ticket loading error:",
            e
        )

        return jsonify([])

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# GET TECHNICIANS
# ==========================================================

@app.route(
    "/technicians",
    methods=["GET"]
)
def get_technicians():

    connection = get_db_connection()

    if not connection:
        return jsonify([])

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                t.technician_id,

                t.name,

                t.phone,

                t.email,

                t.specialization,

                t.availability,

                mt.ticket_id,

                mt.priority,

                mt.status
                    AS ticket_status,

                sl.light_code,

                l.area_name

            FROM technicians t

            LEFT JOIN maintenance_tickets mt

                ON mt.ticket_id = (

                    SELECT MAX(mt2.ticket_id)

                    FROM maintenance_tickets mt2

                    WHERE mt2.technician_id =
                          t.technician_id

                )

            LEFT JOIN street_lights sl
                ON mt.light_id =
                   sl.light_id

            LEFT JOIN locations l
                ON sl.location_id =
                   l.location_id

            ORDER BY
                t.technician_id
            """
        )

        return jsonify(
            cursor.fetchall()
        )

    except Error as e:

        print(
            "Technician loading error:",
            e
        )

        return jsonify([])

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# ADD TECHNICIAN
# ==========================================================

@app.route(
    "/add-technician",
    methods=["POST"]
)
def add_technician():

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )

    name = str(
        data.get(
            "name",
            ""
        )
    ).strip()

    phone = data.get(
        "phone"
    )

    email = data.get(
        "email"
    )

    specialization = data.get(
        "specialization"
    )

    if not name:

        return jsonify({
            "success": False,
            "message":
                "Technician name is required."
        }), 400

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "message":
                "Database connection failed."
        }), 500

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO technicians

            (
                name,
                phone,
                email,
                specialization,
                availability
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                'Available'
            )
            """,
            (
                name,
                phone,
                email,
                specialization
            )
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message":
                "Technician added successfully.",
            "technician_id":
                cursor.lastrowid
        })

    except Error as e:

        connection.rollback()

        print(
            "Technician error:",
            e
        )

        return jsonify({
            "success": False,
            "message":
                "Could not add technician.",
            "error":
                str(e)
        }), 500

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# ASSIGN TECHNICIAN
# ==========================================================

@app.route(
    "/assign-technician",
    methods=["POST"]
)
def assign_technician():

    if not login_required():

        return jsonify({
            "success": False,
            "message":
                "Please login before assigning a technician."
        }), 401

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )

    ticket_id = data.get(
        "ticket_id"
    )

    technician_id = data.get(
        "technician_id"
    )

    if not ticket_id:

        return jsonify({
            "success": False,
            "message":
                "Please select a maintenance ticket."
        }), 400

    if not technician_id:

        return jsonify({
            "success": False,
            "message":
                "Please select a technician."
        }), 400

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "message":
                "Database connection failed."
        }), 500

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                mt.ticket_id,

                mt.light_id,

                mt.status AS ticket_status,

                sl.light_code,

                l.area_name

            FROM maintenance_tickets mt

            LEFT JOIN street_lights sl
                ON mt.light_id =
                   sl.light_id

            LEFT JOIN locations l
                ON sl.location_id =
                   l.location_id

            WHERE mt.ticket_id = %s
            """,
            (ticket_id,)
        )

        ticket = cursor.fetchone()

        if not ticket:

            return jsonify({
                "success": False,
                "message":
                    "Maintenance ticket not found."
            }), 404

        if ticket["ticket_status"] in [
            "Resolved",
            "Closed"
        ]:

            return jsonify({
                "success": False,
                "message":
                    "This ticket is already resolved or closed."
            }), 400

        cursor.execute(
            """
            SELECT

                technician_id,
                name,
                email,
                specialization,
                availability

            FROM technicians

            WHERE technician_id = %s
            """,
            (technician_id,)
        )

        technician = cursor.fetchone()

        if not technician:

            return jsonify({
                "success": False,
                "message":
                    "Technician not found."
            }), 404

        availability = str(
            technician.get(
                "availability"
            )
            or "Available"
        ).lower()

        if availability not in [
            "available",
            "free",
            "active"
        ]:

            return jsonify({
                "success": False,
                "message":
                    f"Technician "
                    f"{technician['name']} "
                    f"is currently "
                    f"{technician['availability']}."
            }), 400

        cursor.execute(
            """
            UPDATE maintenance_tickets

            SET

                technician_id = %s,

                status = 'Assigned',

                assigned_at = %s

            WHERE ticket_id = %s
            """,
            (
                technician_id,
                datetime.now(),
                ticket_id
            )
        )

        cursor.execute(
            """
            UPDATE technicians

            SET availability = 'Busy'

            WHERE technician_id = %s
            """,
            (technician_id,)
        )

        connection.commit()

        subject = (
            f"👨‍🔧 Technician Assigned - "
            f"Ticket #{ticket_id}"
        )

        body = f"""
TECHNICIAN ASSIGNMENT
========================================

Ticket ID:
#{ticket_id}

Street Light:
{ticket['light_code']}

Area:
{ticket['area_name']}

Technician:
{technician['name']}

Technician Email:
{technician['email'] or 'Not available'}

Specialization:
{technician['specialization'] or 'General Maintenance'}

Ticket Status:
Assigned

Assigned By:
{session.get('email')}

Centralized Street Light Monitoring System
"""

        save_notification(
            ticket["light_id"],
            "Technician Assigned",
            body
        )

        send_notification_to_current_user(
            subject,
            body
        )

        return jsonify({
            "success": True,
            "message":
                f"Ticket #{ticket_id} "
                f"assigned to "
                f"{technician['name']}."
        })

    except Error as e:

        connection.rollback()

        print(
            "Technician assignment error:",
            e
        )

        return jsonify({
            "success": False,
            "message":
                "Could not assign technician.",
            "error":
                str(e)
        }), 500

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# UPDATE TICKET
# ==========================================================

@app.route(
    "/update-ticket/<int:ticket_id>",
    methods=["POST", "PUT"]
)
def update_ticket(
    ticket_id
):

    if not login_required():

        return jsonify({
            "success": False,
            "message":
                "Please login before updating a ticket."
        }), 401

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )

    status = data.get(
        "status"
    )

    allowed_statuses = [
        "Open",
        "Assigned",
        "In Progress",
        "Resolved",
        "Closed"
    ]

    if status not in allowed_statuses:

        return jsonify({
            "success": False,
            "message":
                "Invalid ticket status."
        }), 400

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "message":
                "Database connection failed."
        }), 500

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                mt.ticket_id,
                mt.light_id,
                mt.status AS old_status,
                mt.technician_id,
                sl.light_code,
                l.area_name

            FROM maintenance_tickets mt

            LEFT JOIN street_lights sl
                ON mt.light_id =
                   sl.light_id

            LEFT JOIN locations l
                ON sl.location_id =
                   l.location_id

            WHERE mt.ticket_id = %s
            """,
            (ticket_id,)
        )

        ticket = cursor.fetchone()

        if not ticket:

            return jsonify({
                "success": False,
                "message":
                    "Ticket not found."
            }), 404

        old_status = (
            ticket["old_status"]
        )

        # --------------------------------------------------
        # START / IN PROGRESS
        # --------------------------------------------------

        if status == "In Progress":

            columns = get_table_columns(
                "maintenance_tickets"
            )

            if "started_at" in columns:

                cursor.execute(
                    """
                    UPDATE maintenance_tickets

                    SET
                        status = %s,
                        started_at =
                            COALESCE(
                                started_at,
                                %s
                            )

                    WHERE ticket_id = %s
                    """,
                    (
                        status,
                        datetime.now(),
                        ticket_id
                    )
                )

            else:

                cursor.execute(
                    """
                    UPDATE maintenance_tickets

                    SET status = %s

                    WHERE ticket_id = %s
                    """,
                    (
                        status,
                        ticket_id
                    )
                )

        # --------------------------------------------------
        # RESOLVE / CLOSE
        # --------------------------------------------------

        elif status in [
            "Resolved",
            "Closed"
        ]:

            cursor.execute(
                """
                UPDATE maintenance_tickets

                SET

                    status = %s,

                    resolved_at = %s

                WHERE ticket_id = %s
                """,
                (
                    status,
                    datetime.now(),
                    ticket_id
                )
            )

        # --------------------------------------------------
        # OTHER
        # --------------------------------------------------

        else:

            cursor.execute(
                """
                UPDATE maintenance_tickets

                SET status = %s

                WHERE ticket_id = %s
                """,
                (
                    status,
                    ticket_id
                )
            )

        # Free technician after resolution
        if status in [
            "Resolved",
            "Closed"
        ]:

            if ticket[
                "technician_id"
            ]:

                cursor.execute(
                    """
                    UPDATE technicians

                    SET availability =
                        'Available'

                    WHERE technician_id = %s
                    """,
                    (
                        ticket[
                            "technician_id"
                        ],
                    )
                )

        connection.commit()

        # Notification
        message = (
            f"Ticket #{ticket_id} "
            f"for {ticket['light_code']} "
            f"changed from "
            f"{old_status} to {status}."
        )

        save_notification(
            ticket["light_id"],
            "Maintenance Ticket Updated",
            message
        )

        send_notification_to_current_user(
            f"🎫 Ticket #{ticket_id} Updated",
            message
        )

        return jsonify({
            "success": True,
            "message":
                f"Ticket status updated to {status}."
        })

    except Error as e:

        connection.rollback()

        print(
            "Ticket update error:",
            e
        )

        return jsonify({
            "success": False,
            "message":
                "Could not update ticket.",
            "error":
                str(e)
        }), 500

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# RESOLVE OPEN TICKETS FOR LIGHT
# ==========================================================

def resolve_open_tickets_for_light(
    light_id
):

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                ticket_id,
                technician_id

            FROM maintenance_tickets

            WHERE light_id = %s

            AND status NOT IN
                ('Resolved', 'Closed')
            """,
            (light_id,)
        )

        tickets = cursor.fetchall()

        for ticket in tickets:

            cursor.execute(
                """
                UPDATE maintenance_tickets

                SET

                    status = 'Resolved',

                    resolved_at = %s

                WHERE ticket_id = %s
                """,
                (
                    datetime.now(),
                    ticket["ticket_id"]
                )
            )

            if ticket[
                "technician_id"
            ]:

                cursor.execute(
                    """
                    UPDATE technicians

                    SET availability =
                        'Available'

                    WHERE technician_id = %s
                    """,
                    (
                        ticket[
                            "technician_id"
                        ],
                    )
                )

        connection.commit()

    except Error as e:

        print(
            "Open ticket resolution error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# RESPONSE TIME ANALYTICS
# ==========================================================

@app.route(
    "/response-analytics",
    methods=["GET"]
)
def response_analytics():

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "analytics": [],
            "average_response":
                "--"
        })

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        rows = []

        if table_exists(
            "faults"
        ):

            cursor.execute(
                """
                SELECT

                    f.light_id,

                    sl.light_code,

                    f.detected_time,

                    mt.created_at
                        AS response_started,

                    mt.resolved_at
                        AS resolved_time

                FROM faults f

                LEFT JOIN street_lights sl
                    ON f.light_id =
                       sl.light_id

                LEFT JOIN maintenance_tickets mt

                    ON mt.ticket_id = (

                        SELECT MIN(mt2.ticket_id)

                        FROM maintenance_tickets mt2

                        WHERE mt2.light_id =
                              f.light_id

                        AND mt2.created_at >=
                            f.detected_time

                    )

                ORDER BY f.fault_id DESC

                LIMIT 50
                """
            )

            raw = cursor.fetchall()

            for row in raw:

                row[
                    "response_time"
                ] = "--"

                row[
                    "resolution_time"
                ] = "Pending"

                if (
                    row.get(
                        "response_started"
                    )
                    and row.get(
                        "detected_time"
                    )
                ):

                    cursor2 = (
                        connection.cursor()
                    )

                    cursor2.execute(
                        """
                        SELECT
                            TIMESTAMPDIFF(
                                MINUTE,
                                %s,
                                %s
                            )
                        """,
                        (
                            row[
                                "detected_time"
                            ],
                            row[
                                "response_started"
                            ]
                        )
                    )

                    value = (
                        cursor2.fetchone()[0]
                    )

                    row[
                        "response_time"
                    ] = f"{value} min"

                    cursor2.close()

                if (
                    row.get(
                        "resolved_time"
                    )
                    and row.get(
                        "response_started"
                    )
                ):

                    cursor2 = (
                        connection.cursor()
                    )

                    cursor2.execute(
                        """
                        SELECT
                            TIMESTAMPDIFF(
                                MINUTE,
                                %s,
                                %s
                            )
                        """,
                        (
                            row[
                                "response_started"
                            ],
                            row[
                                "resolved_time"
                            ]
                        )
                    )

                    value = (
                        cursor2.fetchone()[0]
                    )

                    row[
                        "resolution_time"
                    ] = f"{value} min"

                    cursor2.close()

                rows.append(row)

        numeric = []

        for row in rows:

            value = row.get(
                "response_time"
            )

            if (
                isinstance(
                    value,
                    str
                )
                and value.endswith(
                    " min"
                )
            ):

                try:

                    numeric.append(
                        float(
                            value[:-4]
                        )
                    )

                except:
                    pass

        if numeric:

            average = (
                f"{sum(numeric) / len(numeric):.1f} min"
            )

        else:

            average = "--"

        return jsonify({
            "analytics": rows,
            "average_response":
                average
        })

    except Error as e:

        print(
            "Analytics error:",
            e
        )

        return jsonify({
            "analytics": [],
            "average_response":
                "--"
        })

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# CALCULATE PREDICTIVE RISK
# ==========================================================

def calculate_light_risk(
    light
):

    light_id = light.get(
        "light_id"
    )

    status = str(
        light.get(
            "status",
            "Working"
        )
    )

    fault_count = int(
        light.get(
            "fault_count",
            0
        )
        or 0
    )

    score = 0

    factors = []

    # ------------------------------------------------------
    # CURRENT STATUS
    # ------------------------------------------------------

    if status == "Faulty":

        score += 55

        factors.append(
            "Current fault detected"
        )

    elif status == "Under Maintenance":

        score += 30

        factors.append(
            "Under maintenance"
        )

    # ------------------------------------------------------
    # FAULT HISTORY
    # ------------------------------------------------------

    if fault_count >= 5:

        score += 25

        factors.append(
            "Very high fault frequency"
        )

    elif fault_count >= 3:

        score += 18

        factors.append(
            "Recurring fault history"
        )

    elif fault_count >= 1:

        score += 8

        factors.append(
            "Previous fault recorded"
        )

    # ------------------------------------------------------
    # SENSOR DATA
    # ------------------------------------------------------

    sensor = get_latest_sensor_reading(
        light_id
    )

    if sensor:

        voltage = float(
            sensor.get(
                "voltage"
            )
            or 0
        )

        current = float(
            sensor.get(
                "current"
            )
            or 0
        )

        power = float(
            sensor.get(
                "power_consumption"
            )
            or 0
        )

        intensity = float(
            sensor.get(
                "light_intensity"
            )
            or 0
        )

        temperature = float(
            sensor.get(
                "temperature"
            )
            or 0
        )

        # Voltage
        if (
            voltage > 280
            or (
                voltage > 0
                and voltage < 160
            )
        ):

            score += 12

            factors.append(
                "Voltage instability"
            )

        # Current
        if (
            current < 0.05
            and voltage > 100
        ):

            score += 10

            factors.append(
                "Low current"
            )

        # Power
        wattage = float(
            light.get(
                "wattage"
            )
            or 0
        )

        if (
            wattage > 0
            and power > 0
            and power < wattage * 0.65
        ):

            score += 10

            factors.append(
                "Abnormal power consumption"
            )

        # LDR
        if (
            intensity > 0
            and intensity < 200
        ):

            score += 8

            factors.append(
                "Low light intensity"
            )

        # Temperature
        if temperature >= 70:

            score += 10

            factors.append(
                "High temperature"
            )

    # ------------------------------------------------------
    # LIMIT
    # ------------------------------------------------------

    score = min(
        score,
        100
    )

    if score >= 70:

        risk_level = "High"

        prediction = (
            "Preventive maintenance "
            "recommended immediately"
        )

    elif score >= 40:

        risk_level = "Medium"

        prediction = (
            "Monitor sensor trends "
            "and schedule inspection"
        )

    else:

        risk_level = "Low"

        prediction = (
            "Normal operation; "
            "continue routine monitoring"
        )

    return {
        "risk_score":
            score,
        "risk_level":
            risk_level,
        "prediction":
            prediction,
        "factors":
            factors
    }


# ==========================================================
# PREDICTIVE MAINTENANCE
# ==========================================================

@app.route(
    "/predictive-maintenance",
    methods=["GET"]
)
def predictive_maintenance():

    connection = get_db_connection()

    if not connection:

        return jsonify({
            "success": False,
            "predictions": []
        }), 500

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                sl.light_id,

                sl.light_code,

                sl.status,

                sl.wattage,

                l.area_name,

                l.street_name,

                l.latitude,

                l.longitude,

                (
                    SELECT COUNT(*)

                    FROM faults f

                    WHERE f.light_id =
                          sl.light_id

                ) AS fault_count

            FROM street_lights sl

            LEFT JOIN locations l

                ON sl.location_id =
                   l.location_id

            ORDER BY sl.light_id
            """
        )

        lights = cursor.fetchall()

        predictions = []

        for light in lights:

            risk = calculate_light_risk(
                light
            )

            row = {
                **light,
                **risk
            }

            predictions.append(
                row
            )

        predictions.sort(
            key=lambda x: (
                -int(
                    x.get(
                        "risk_score",
                        0
                    )
                    or 0
                ),
                x.get(
                    "light_code",
                    ""
                )
            )
        )

        high = sum(
            1
            for p in predictions
            if p["risk_level"] == "High"
        )

        medium = sum(
            1
            for p in predictions
            if p["risk_level"] == "Medium"
        )

        low = sum(
            1
            for p in predictions
            if p["risk_level"] == "Low"
        )

        return jsonify({
            "success": True,
            "model": {
                "name":
                    "Predictive Maintenance Risk Engine",
                "type":
                    "Sensor + Fault History Risk Analysis",
                "status":
                    "Active"
            },
            "summary": {
                "high_risk":
                    high,
                "medium_risk":
                    medium,
                "low_risk":
                    low,
                "total":
                    len(predictions)
            },
            "predictions":
                predictions
        })

    except Error as e:

        print(
            "Predictive maintenance error:",
            e
        )

        return jsonify({
            "success": False,
            "predictions": [],
            "message":
                str(e)
        }), 500

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# MAINTENANCE PRIORITY
# ==========================================================

@app.route(
    "/maintenance-priority",
    methods=["GET"]
)
def maintenance_priority():

    connection = get_db_connection()

    if not connection:
        return jsonify([])

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT

                sl.light_id,

                sl.light_code,

                l.area_name,

                l.street_name,

                sl.status,

                COUNT(f.fault_id)
                    AS fault_count

            FROM street_lights sl

            LEFT JOIN locations l

                ON sl.location_id =
                   l.location_id

            LEFT JOIN faults f

                ON sl.light_id =
                   f.light_id

            GROUP BY

                sl.light_id,

                sl.light_code,

                l.area_name,

                l.street_name,

                sl.status

            ORDER BY

                CASE
                    WHEN sl.status = 'Faulty'
                    THEN 1

                    WHEN COUNT(f.fault_id) >= 3
                    THEN 2

                    ELSE 3
                END,

                COUNT(f.fault_id) DESC,

                sl.light_code
            """
        )

        rows = cursor.fetchall()

        for index, row in enumerate(
            rows,
            1
        ):

            risk = calculate_light_risk(
                row
            )

            row["rank"] = index

            row["priority_level"] = (
                "Critical"
                if risk["risk_level"]
                == "High"
                and row["status"]
                == "Faulty"
                else risk["risk_level"]
            )

            row["risk_score"] = (
                risk["risk_score"]
            )

            row["prediction"] = (
                risk["prediction"]
            )

        return jsonify(rows)

    except Error as e:

        print(
            "Priority error:",
            e
        )

        return jsonify([])

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# NOTIFICATIONS
# ==========================================================

@app.route(
    "/notifications",
    methods=["GET"]
)
def notifications():

    connection = get_db_connection()

    if not connection:
        return jsonify([])

    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        rows = []

        if table_exists(
            "notifications"
        ):

            columns = set(
                get_table_columns(
                    "notifications"
                )
            )

            message_column = (
                "n.notification_message"
                if "notification_message"
                in columns
                else (
                    "n.message"
                    if "message"
                    in columns
                    else "NULL"
                )
            )

            time_column = (
                "n.event_time"
                if "event_time"
                in columns
                else "NULL"
            )

            previous_column = (
                "n.previous_status"
                if "previous_status"
                in columns
                else "NULL"
            )

            new_column = (
                "n.new_status"
                if "new_status"
                in columns
                else "NULL"
            )

            cursor.execute(
                f"""
                SELECT

                    sl.light_code,

                    l.area_name,

                    {previous_column}
                        AS previous_status,

                    {new_column}
                        AS new_status,

                    {time_column}
                        AS event_time,

                    {message_column}
                        AS message

                FROM notifications n

                LEFT JOIN street_lights sl

                    ON n.light_id =
                       sl.light_id

                LEFT JOIN locations l

                    ON sl.location_id =
                       l.location_id

                ORDER BY
                    n.notification_id DESC

                LIMIT 50
                """
            )

            rows = cursor.fetchall()

        # Fallback to fault history
        if (
            not rows
            and table_exists("faults")
        ):

            cursor.execute(
                """
                SELECT

                    sl.light_code,

                    l.area_name,

                    NULL AS previous_status,

                    'Faulty'
                        AS new_status,

                    f.detected_time
                        AS event_time,

                    CONCAT(
                        COALESCE(
                            f.fault_type,
                            'Fault'
                        ),
                        ' detected'
                    ) AS message

                FROM faults f

                LEFT JOIN street_lights sl

                    ON f.light_id =
                       sl.light_id

                LEFT JOIN locations l

                    ON sl.location_id =
                       l.location_id

                ORDER BY
                    f.fault_id DESC

                LIMIT 50
                """
            )

            rows = cursor.fetchall()

        return jsonify(rows)

    except Error as e:

        print(
            "Notifications error:",
            e
        )

        return jsonify([])

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# AUTOMATIC SENSOR READING GENERATOR
# ==========================================================

simulated_fault_lights = set()

monitor_running = True

monitor_lock = threading.Lock()


def generate_simulated_sensor_reading(
    light,
    is_fault=False
):

    wattage = float(
        light.get(
            "wattage"
        )
        or 100
    )

    if is_fault:

        return {
            "voltage": 0.0,
            "current": 0.0,
            "power_consumption":
                0.0,
            "light_intensity":
                random.uniform(
                    2,
                    25
                ),
            "temperature":
                random.uniform(
                    25,
                    35
                )
        }

    voltage = random.uniform(
        220,
        240
    )

    current = (
        wattage / voltage
    )

    power = random.uniform(
        wattage * 0.90,
        wattage * 1.05
    )

    return {
        "voltage":
            round(
                voltage,
                2
            ),

        "current":
            round(
                current,
                3
            ),

        "power_consumption":
            round(
                power,
                2
            ),

        "light_intensity":
            round(
                random.uniform(
                    650,
                    950
                ),
                2
            ),

        "temperature":
            round(
                random.uniform(
                    28,
                    48
                ),
                2
            )
    }


# ==========================================================
# INSERT SIMULATED SENSOR READING
# ==========================================================

def insert_simulated_sensor_reading(
    light_id,
    reading
):

    connection = get_db_connection()

    if not connection:
        return

    cursor = None

    try:

        cursor = connection.cursor()

        columns = get_table_columns(
            "sensor_readings"
        )

        insert_columns = [
            "light_id",
            "voltage",
            "current",
            "power_consumption"
        ]

        values = [
            light_id,
            reading["voltage"],
            reading["current"],
            reading[
                "power_consumption"
            ]
        ]

        if (
            "light_intensity"
            in columns
        ):

            insert_columns.append(
                "light_intensity"
            )

            values.append(
                reading[
                    "light_intensity"
                ]
            )

        if (
            "temperature"
            in columns
        ):

            insert_columns.append(
                "temperature"
            )

            values.append(
                reading[
                    "temperature"
                ]
            )

        placeholders = ", ".join(
            ["%s"] * len(values)
        )

        cursor.execute(
            f"""
            INSERT INTO sensor_readings
            (
                {", ".join(insert_columns)}
            )

            VALUES
            (
                {placeholders}
            )
            """,
            values
        )

        connection.commit()

    except Error as e:

        print(
            "Simulation sensor error:",
            e
        )

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==========================================================
# AUTOMATIC FAULT MONITOR
# ==========================================================

def automatic_fault_monitor():

    print(
        "Automatic sensor monitor started."
    )

    cycle = 0

    while monitor_running:

        try:

            if not table_exists(
                "sensor_readings"
            ):

                time.sleep(5)

                continue

            connection = get_db_connection()

            if not connection:

                time.sleep(5)

                continue

            cursor = connection.cursor(
                dictionary=True
            )

            cursor.execute(
                """
                SELECT

                    sl.light_id,

                    sl.light_code,

                    sl.status,

                    sl.wattage

                FROM street_lights sl

                ORDER BY sl.light_id
                """
            )

            lights = cursor.fetchall()

            cursor.close()

            connection.close()

            if not lights:

                time.sleep(5)

                continue

            # --------------------------------------------------
            # Choose one light for demonstration simulation
            # --------------------------------------------------

            selected_index = (
                cycle
                % len(lights)
            )

            fault_light_id = (
                lights[
                    selected_index
                ]["light_id"]
            )

            # Every cycle has:
            # 1 cycle fault
            # 1 cycle recovery
            is_fault_cycle = (
                cycle % 2 == 0
            )

            for light in lights:

                light_id = (
                    light["light_id"]
                )

                # Never simulate automatic faults
                # on lights under maintenance.
                if (
                    light["status"]
                    == "Under Maintenance"
                ):

                    continue

                should_fault = (
                    is_fault_cycle
                    and light_id
                    == fault_light_id
                )

                reading = (
                    generate_simulated_sensor_reading(
                        light,
                        should_fault
                    )
                )

                insert_simulated_sensor_reading(
                    light_id,
                    reading
                )

                analysis = (
                    analyse_sensor_reading(
                        reading
                    )
                )

                # --------------------------------------------------
                # NEW FAULT
                # --------------------------------------------------

                if analysis["fault"]:

                    if (
                        light["status"]
                        != "Faulty"
                    ):

                        set_light_status(
                            light_id,
                            "Faulty"
                        )

                        fault_id = (
                            create_fault_record(
                                light_id,
                                analysis[
                                    "reason"
                                ],
                                analysis[
                                    "severity"
                                ]
                            )
                        )

                        with monitor_lock:

                            simulated_fault_lights.add(
                                light_id
                            )

                        # Automatic ticket
                        ticket_id = (
                            create_automatic_ticket(
                                light_id,
                                analysis[
                                    "severity"
                                ],
                                analysis[
                                    "reason"
                                ]
                            )
                        )

                        message = (
                            "Automatic fault detected.\n\n"
                            f"Light: {light['light_code']}\n"
                            f"Severity: {analysis['severity']}\n"
                            f"Reason: {analysis['reason']}\n"
                            f"Fault ID: {fault_id or 'N/A'}\n"
                            f"Ticket ID: {ticket_id or 'N/A'}"
                        )

                        print(
                            f"Automatic fault detected "
                            f"for {light['light_code']}. "
                            f"Reason: "
                            f"{analysis['reason']}. "
                            f"Severity: "
                            f"{analysis['severity']}. "
                            f"Fault ID: "
                            f"{fault_id}."
                        )

                        save_notification(
                            light_id,
                            "Automatic Street Light Fault",
                            message,
                            light["status"],
                            "Faulty"
                        )

                        send_notification_to_current_user(
                            "🚨 Automatic Street Light Fault",
                            message
                        )

                # --------------------------------------------------
                # AUTOMATIC RECOVERY
                # --------------------------------------------------

                else:

                    with monitor_lock:

                        was_simulated_fault = (
                            light_id
                            in simulated_fault_lights
                        )

                    if (
                        was_simulated_fault
                        and light["status"]
                        == "Faulty"
                    ):

                        set_light_status(
                            light_id,
                            "Working"
                        )

                        resolve_latest_fault(
                            light_id
                        )

                        resolve_open_tickets_for_light(
                            light_id
                        )

                        with monitor_lock:

                            simulated_fault_lights.discard(
                                light_id
                            )

                        message = (
                            "Automatic recovery detected.\n\n"
                            f"Light: "
                            f"{light['light_code']}\n"
                            "Status: Working\n\n"
                            "The simulated sensor values "
                            "have returned to normal."
                        )

                        print(
                            f"Automatic recovery detected "
                            f"for {light['light_code']}"
                        )

                        save_notification(
                            light_id,
                            "Street Light Recovered",
                            message,
                            "Faulty",
                            "Working"
                        )

                        send_notification_to_current_user(
                            "✅ Street Light Recovered",
                            message
                        )

                time.sleep(
                    0.1
                )

            cycle += 1

            # 5-second monitoring interval
            time.sleep(5)

        except Exception as e:

            print(
                "Automatic monitor error:",
                e
            )

            time.sleep(5)


# ==========================================================
# STARTUP
# ==========================================================

def initialize_application():

    print("")
    print("=" * 65)
    print(
        "CENTRALIZED STREET LIGHT MONITORING SYSTEM"
    )
    print("=" * 65)

    connection = get_db_connection()

    if connection:

        print(
            "MySQL connection: CONNECTED"
        )

        try:
            connection.close()
        except:
            pass

    else:

        print(
            "MySQL connection: FAILED"
        )

    # Create core tables
    create_users_table()

    create_technicians_table()

    create_maintenance_tickets_table()

    create_sensor_table()

    # Existing database compatibility
    ensure_table_schema()

    print("")
    print(
        "Application initialization completed."
    )
    print("")


# ==========================================================
# MAIN
# ==========================================================
if __name__ == "__main__":

    initialize_application()

    monitor_thread = threading.Thread(
        target=automatic_fault_monitor,
        daemon=True
    )

    monitor_thread.start()

    print("Automatic monitoring: ENABLED")
    print("Server running at:")
    print("http://127.0.0.1:5000/")
    print("Health check:")
    print("http://127.0.0.1:5000/health")
    print("")

    app.run(host="0.0.0.0", port=5000, debug=False)