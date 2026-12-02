# 💡 Centralized Monitoring System for Street Light Fault Detection and Location Tracking

## 📌 Project Overview

The **Centralized Monitoring System for Street Light Fault Detection and Location Tracking** is a software-based smart monitoring solution designed to monitor street light performance, identify faults, and simplify maintenance operations through a centralized web dashboard.

The system integrates ESP32-based sensor data collection with a Flask backend and MySQL database to monitor street light conditions. It identifies abnormal operating conditions, generates fault alerts, and helps administrators manage maintenance activities efficiently.

The primary goal is to improve street light reliability, reduce manual inspection efforts, and support faster fault response.

## 🎯 Objectives

- Monitor street light operating conditions in real time.
- Detect abnormal electrical and lighting conditions.
- Identify faulty street lights automatically.
- Store sensor readings for monitoring and analysis.
- Provide a centralized web-based monitoring dashboard.
- Generate email notifications for detected faults.
- Manage maintenance tickets and technician assignments.
- Analyze fault history and maintenance response time.

## 🏗️ System Architecture

The system follows a centralized client-server architecture.

**Workflow:**

1. ESP32 collects sensor readings.
2. ESP32 sends the readings to the Flask REST API through Wi-Fi.
3. Flask processes the incoming sensor data.
4. MySQL stores sensor readings and fault information.
5. The fault monitoring module identifies abnormal conditions.
6. Email notifications are generated when faults are detected.
7. The web dashboard displays street light status, fault alerts, and maintenance information.

### Architecture Diagram

```text
       ESP32 + Sensors
              |
              | Wi-Fi
              v
        Flask REST API
              |
       Data Processing
              |
       Fault Detection
              |
              v
          MySQL DB
              |
       ----------------
       |              |
       v              v
  Web Dashboard   Email Alerts
       |
       v
 Maintenance Management
       |
       v
 Technician Assignment
```

## 🛠️ Technologies Used

| Category | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | MySQL |
| Hardware Controller | ESP32 |
| Sensors | LDR, ACS712 |
| Communication | Wi-Fi |
| API | REST API |
| Notifications | Email |
| Development Tools | VS Code, Arduino IDE |
| Version Control | GitHub |

## ⚙️ Hardware Components

- ESP32 Development Board
- LDR Sensor Module (LM393)
- ACS712 Current Sensor
- LED with resistor
- Connecting wires
- Power supply

**Note:** The hardware prototype is used for collecting sensor readings. The system also supports software-based monitoring and testing through the Flask API.

## 💻 Software Modules

### 1. User Authentication

- User registration and login.
- Password hashing.
- Role-based access for administrators and technicians.
- Session-based authentication.

### 2. Real-Time Street Light Monitoring

- Displays street light information.
- Shows current operating status.
- Displays sensor readings.
- Provides periodic dashboard updates.

### 3. Automatic Fault Detection

The system evaluates incoming sensor readings to identify abnormal operating conditions.

Fault monitoring considers parameters such as:

- Voltage
- Current
- Power consumption
- Light intensity
- Temperature

Detected faults are recorded in the database and reflected on the dashboard.

### 4. Location-Based Monitoring

The system maintains street light location information, including:

- Street light ID
- Location name
- Street or area
- Street light details

This helps administrators identify the location associated with a reported fault.

### 5. Email Notifications

- Generates email alerts when faults are detected.
- Notifies administrators about abnormal street light conditions.
- Supports faster maintenance response.

### 6. Maintenance Ticket Management

- Create maintenance tickets.
- Track reported faults.
- Update ticket status.
- Maintain fault and repair records.

### 7. Technician Assignment

- Assign maintenance tasks to technicians.
- Track assigned maintenance work.
- Update maintenance progress.

### 8. Analytics and Reporting

- Monitor fault history.
- Review sensor readings.
- Track maintenance activities.
- Analyze fault response time.

## 🗄️ Database Design

The project uses **MySQL** as its relational database.

Main database tables include:

| Table | Purpose |
|---|---|
| users | Stores user login and profile information |
| technicians | Stores technician information |
| locations | Stores street light location details |
| street_lights | Stores street light information |
| sensor_readings | Stores sensor readings |
| fault_events | Stores detected fault records |
| maintenance_tickets | Stores maintenance requests |

**Database Name:** `street_light_monitoring`

## 🔌 API Integration

The Flask backend provides REST API endpoints for communication between the ESP32 and the monitoring application.

Important endpoints include:

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Checks backend availability |
| `/streetlights` | GET | Retrieves street light information |
| `/add-sensor-reading` | POST | Receives sensor readings from ESP32 |

Example sensor data:

```json
{
  "light_id": 1,
  "voltage": 227.82,
  "current": 0.287,
  "power": 65.39,
  "light_intensity": 0
}
```

## 📂 Project Structure

```text
Street-Light-Monitoring-System/
│
├── app.py
├── templates/
├── static/
├── database/
├── ESP32/
├── requirements.txt
├── README.md
└── .gitignore
```

*The structure above is illustrative. Adjust folder names to match the actual uploaded repository.*

## 🚀 Installation and Setup

### Prerequisites

Install the following:

- Python 3.11 or later
- MySQL Server
- Visual Studio Code
- Arduino IDE (for ESP32 firmware)
- Git (optional)

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

```bash
cd Street-Light-Monitoring-System
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

If a requirements file is unavailable, install the required packages:

```bash
pip install flask flask-cors mysql-connector-python
```

### Step 4: Configure MySQL

1. Start the MySQL server.
2. Create the database:

```sql
CREATE DATABASE street_light_monitoring;
```

3. Import the project's database SQL file, if provided.
4. Configure the database connection using environment variables.

### Step 5: Configure Environment Variables

Create a `.env` file locally and configure:

```text
DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=street_light_monitoring

MAIL_USERNAME=your_email
MAIL_PASSWORD=your_email_app_password
```

Never upload this file to GitHub.

### Step 6: Run the Flask Application

```bash
python app.py
```

The application will start on the configured Flask server address.

### Step 7: Open the Dashboard

Open the local application URL displayed in the terminal.

Example:

```text
http://127.0.0.1:5000
```

## 📊 Expected Results

The system provides:

- Centralized monitoring of street lights.
- Sensor reading storage and visualization.
- Automatic fault identification.
- Email-based fault notifications.
- Street light status monitoring.
- Maintenance ticket management.
- Technician assignment.
- Historical fault and maintenance analytics.

## 🌟 Key Features

- Centralized monitoring architecture.
- ESP32 and Flask API integration.
- MySQL-based data management.
- Automatic fault detection.
- Email notification support.
- Web-based monitoring dashboard.
- Maintenance workflow management.
- Historical data analysis.

## 🔮 Future Enhancements

- Integration with GPS modules for precise live location tracking.
- Machine learning-based predictive maintenance.
- Advanced fault prediction using historical sensor data.
- Mobile application integration.
- Cloud-based deployment.
- Advanced visualization and reporting.
- Energy consumption optimization.

## 🎓 Applications

- Smart city infrastructure.
- Municipal street lighting systems.
- Public road lighting management.
- Campus and university lighting.
- Industrial outdoor lighting networks.

## 👩‍💻 Project Team

- Sneha S
- NB Harshitha
- Harshith Gowda

## 📚 Conclusion

The Centralized Monitoring System for Street Light Fault Detection and Location Tracking provides an integrated approach to street light monitoring and maintenance management.

By combining ESP32-based data collection, Flask API integration, MySQL database management, and a centralized web dashboard, the system helps identify faults, notify administrators, and organize maintenance activities.

The proposed solution supports efficient monitoring, reduces dependence on manual inspections, and provides a foundation for future smart city lighting applications.

---

**Project Domain:** IoT, Web Development, Smart City Infrastructure, Monitoring Systems

**Developed using:** Python, Flask, MySQL, ESP32, HTML, CSS, and JavaScript.
