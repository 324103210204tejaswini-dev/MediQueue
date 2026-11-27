# 🏥 MediQueue – AI-Based Hospital Queue Management System

MediQueue is a web-based hospital queue management system developed using Flask and MySQL. It helps manage patient queues, reduce manual queue handling, and provide estimated waiting times using machine learning.

## 🚀 Features

### 👨‍⚕️ Patient Module
- Select a hospital department and doctor.
- Register and generate a queue token.
- View current queue status.
- Check estimated waiting time.
- Track consultation progress.

### 🩺 Doctor Module
- Secure doctor login.
- View department-specific patient queues.
- Call the next patient.
- Complete patient consultations.
- Monitor queue status.

### 👨‍💼 Admin Module
- Secure administrator login.
- Manage doctors.
- Monitor hospital queue statistics.
- View system information.

### 🤖 AI-Based Waiting Time Prediction
- Uses historical consultation records.
- Implements Random Forest Regression.
- Predicts estimated patient waiting times.
- Provides a fallback estimate when sufficient historical data is unavailable.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| MySQL | Database management |
| HTML | Frontend structure |
| CSS | Styling |
| JavaScript | Frontend interactions |
| Pandas | Data processing |
| Scikit-learn | Machine learning |
| Git & GitHub | Version control |

## 📂 Project Structure

```text
hospital-queue-management/
│
├── static/
│   └── style.css
│
├── templates/
│   ├── admin_dashboard.html
│   ├── admin_login.html
│   ├── doctor_dashboard.html
│   ├── doctor_login.html
│   ├── edit_doctor.html
│   ├── index.html
│   ├── join_queue.html
│   ├── login.html
│   └── queue_status.html
│
├── ai_model.py
├── app.py
├── create_users.py
├── migrate_passwords.py
├── requirements.txt
├── .env.example
└── .gitignore
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/324103210204tejaswini-dev/MediQueue.git
```

### 2. Navigate to the project directory

```bash
cd MediQueue
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Create a `.env` file using `.env.example` as a template.

Add your own MySQL database credentials and Flask secret key.

### 7. Configure MySQL

- Install and start MySQL.
- Create the `hospital_queue` database.
- Configure the required database tables according to the application.
- Run the necessary database setup scripts.

### 8. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## 🔮 Future Enhancements

- Emergency patient prioritization.
- SMS and email notifications.
- Online appointment booking.
- Advanced analytics and reporting.
- Cloud deployment and scalability.

## 👩‍💻 Author

**Tejaswini**

Computer Science and Engineering Student

GitHub: [324103210204tejaswini-dev](https://github.com/324103210204tejaswini-dev)

## 📄 License

This project is developed for educational and academic purposes.
