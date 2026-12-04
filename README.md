# OpsTrack — Enterprise Asset & Maintenance Management System

OpsTrack is a Django-based enterprise asset and maintenance management platform designed to help organizations manage their assets, maintenance requests, work orders, preventive maintenance schedules, spare-parts inventory, and maintenance expenses.

The platform provides role-based access for administrators, managers, employees, and technicians, helping teams organize maintenance activities and monitor operational workflows through a centralized interface.

## Key Features

- User authentication and account management
- Role-based access for Admin, Manager, Employee, and Technician
- Asset and department management
- Maintenance request submission and approval workflow
- Work order assignment and status tracking
- Preventive maintenance scheduling
- Spare-parts inventory management
- Low-stock identification
- Inventory transaction history
- Maintenance expense tracking
- User notification inbox
- Operational dashboard and reports
- CSV exports for:
  - Asset Register
  - Maintenance Requests
  - Work Orders
  - Maintenance Expenses
- REST API endpoints using Django REST Framework
- Responsive custom user interface

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python 3.12, Django 4.2 |
| Frontend | HTML, CSS, JavaScript, Bootstrap |
| Database | MySQL |
| REST API | Django REST Framework |
| Data Handling | CSV, OpenPyXL |
| Environment Management | python-dotenv |
| Version Control | Git, GitHub |

## User Roles

- **Admin:** Manages the overall system and user accounts.
- **Manager:** Handles departmental operations and maintenance workflows.
- **Employee:** Submits maintenance requests and tracks their status.
- **Technician:** Handles assigned work orders and maintenance activities.

## Installation and Setup

### Prerequisites

- Python 3.12.10
- MySQL Server 8.0+
- Git

### 1. Clone the repository

```powershell
git clone <your-github-repository-url>
cd OpsTrack
```

### 2. Create and activate a virtual environment

```powershell
py -3.12 -m venv venv
venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create your local `.env` file by copying the example:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure your local development settings:

```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=opstrack_db
DB_USER=your-database-user
DB_PASSWORD=your-database-password
DB_HOST=127.0.0.1
DB_PORT=3306
```

Replace the database credentials with your local MySQL details.

**Security:** Never upload your `.env` file or actual credentials to GitHub.

### 5. Create the MySQL database

Create a database named `opstrack_db` using the `utf8mb4` character set.

```sql
CREATE DATABASE opstrack_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

### 6. Apply database migrations

```powershell
python manage.py migrate
```

### 7. Create an administrator account

```powershell
python manage.py createsuperuser
```

### 8. Start the development server

```powershell
python manage.py runserver 8001
```

Open the application:

- Application: http://127.0.0.1:8001/
- Django Admin: http://127.0.0.1:8001/admin/

## REST API Endpoints

The application provides authenticated REST API endpoints through Django REST Framework.

| Endpoint | Description |
|---|---|
| `/api/assets/` | Asset records |
| `/api/departments/` | Department records |
| `/api/maintenance-requests/` | Maintenance requests |
| `/api/work-orders/` | Work orders |
| `/api/spare-parts/` | Spare-parts inventory |

## Core Database Models

- Department
- UserProfile
- Asset
- MaintenanceRequest
- WorkOrder
- PreventiveSchedule
- SparePart
- InventoryTransaction
- MaintenanceExpense
- Notification

## Project Structure

```text
OpsTrack/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── operations/
│   ├── management/
│   ├── migrations/
│   ├── static/
│   │   └── operations/
│   │       ├── css/
│   │       └── js/
│   ├── templates/
│   │   └── operations/
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── decorators.py
│   ├── signals.py
│   ├── api.py
│   ├── api_urls.py
│   └── admin.py
│
├── .env.example
├── .gitignore
├── .python-version
├── manage.py
├── requirements.txt
└── README.md
```

## Screenshots

Screenshots of the application interface will be added here to demonstrate the dashboard, asset management, maintenance workflows, inventory, and reports.

## Future Enhancements

- Automated test coverage
- Extended audit trail capabilities
- Additional API functionality and permissions
- Production deployment and monitoring improvements

## Security Considerations

OpsTrack is developed as a portfolio application. Before production deployment, configure secure environment variables, HTTPS, database backups, appropriate role-based permissions, and secure cookie settings.

## Author

Developed as a Full Stack Python portfolio project.