# VetSight AI 
### AI-Powered Livestock Health Monitoring and Disease Detection Platform

VetSight AI is an intelligent livestock health management platform designed to support farmers and veterinarians in monitoring animal health, detecting potential diseases, and managing livestock welfare.

The platform combines AI-based disease detection, health risk prediction, animal health records, and veterinary consultation features to promote early disease identification and better livestock care.

---

## Key Features

### 1. AI Disease Detection
- AI-powered livestock disease detection.
- Upload animal images for disease analysis.
- Displays detection results and prediction confidence.
- Helps identify potential health concerns at an early stage.

### 2. Health Risk Prediction
- Evaluates potential health risks in livestock.
- Identifies animals requiring attention.
- Provides risk-related notifications and alerts.

### 3. Animal Health Records
- Register and manage livestock records.
- Maintain animal health information.
- View previous health records and detection results.

### 4. Doctor Consultation
- Enables farmers to connect with veterinarians.
- Supports in-person consultation appointments.
- Helps coordinate veterinary visits.

### 5. Role-Based Dashboards
VetSight AI supports different user roles:

- **Farmer:** Manage livestock, monitor health, view detection results, and request consultations.
- **Veterinarian:** Review animal health information and manage consultations.
- **Admin:** Manage platform users and oversee system activities.

### 6. Authentication and Session Management
- User registration and login.
- Role-based access control.
- Session handling and protected application routes.

---

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, Vite, CSS |
| Backend | Python, FastAPI |
| Authentication Backend | FastAPI |
| Database | MongoDB / SQLite (depending on the service) |
| AI / Machine Learning | Python, Machine Learning |
| API Communication | REST APIs |
| Version Control | Git, GitHub |

---

## Project Structure

```text
VetSight-AI/
│
├── backend/
│   ├── app/
│   ├── auth_backend/
│   ├── migrations/
│   ├── uploads/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── App.jsx
│   ├── public/
│   └── package.json
│
└── README.md
```

---

## Installation and Setup

### Prerequisites

Make sure you have installed:

- Node.js and npm
- Python 3.10+
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/faiza-nazeer/VetSight-AI.git
cd VetSight-AI
```

### 2. Set Up the Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will start using the Vite development server. Open the URL displayed in your terminal.

### 3. Set Up the Main Backend

Open another terminal:

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows:**

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server using the appropriate application entry point in `backend/app/`.

### 4. Set Up the Authentication Backend

Open another terminal:

```bash
cd backend/auth_backend
pip install -r requirements.txt
```

Start the authentication service using its FastAPI application entry point.

> Configure the required environment variables and backend service URLs before running the application. Do not upload `.env` files or secret credentials to GitHub.

---

## Application Workflow

1. Users register or log in to the platform.
2. Farmers register livestock and access their dashboard.
3. Animal images can be submitted for AI-based disease detection.
4. The system provides detection results and health risk information.
5. Farmers can review health records and receive relevant alerts.
6. Farmers can arrange in-person consultations with veterinarians.
7. Veterinarians review animal information and manage consultations.

---

## Project Objective

The main objective of VetSight AI is to make livestock healthcare more accessible through artificial intelligence and digital health management.

By combining disease detection, risk prediction, and veterinary consultation, the platform aims to support early intervention, improve animal welfare, and assist farmers in making informed livestock health decisions.

---

## Future Enhancements

- Improved AI disease detection accuracy.
- Expanded livestock disease datasets.
- Advanced health analytics and reporting.
- Additional notification and monitoring capabilities.
- Enhanced veterinary collaboration features.

---
