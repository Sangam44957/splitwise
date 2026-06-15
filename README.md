# SplitEase - Shared Expenses Application

A fully-featured, Splitwise-inspired application for tracking, splitting, and settling shared expenses among groups. Features equal, unequal, percentage, and share splits with high-precision rounding guarantees.

## Tech Stack
- **Backend**: Django, Django REST Framework, PostgreSQL, Redis
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui, Zustand, React Query

## Features
- **Flexible Splitting**: Equal, unequal, percentage, and share-based splits.
- **Settlement Engine**: Greedy min-transactions algorithm for suggesting optimal settlements.
- **Smart CSV Import**: AI-powered import pipeline that detects duplicates, disguised settlements, missing users, formatting errors, and negative amounts before persisting clean rows.
- **Time-Scoped Memberships**: Calculates expenses based on who was actually in the group on the expense date.
- **Full Traceability**: Explain Balance drawer shows the exact ledger entries that led to a user's current balance.

## Setup Instructions

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL (optional for local, uses SQLite by default)
- Redis (optional for local, uses LocMemCache by default)

### Backend Setup

1. **Navigate to the backend directory:**
   ```bash
   cd backend
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Run database migrations:**
   ```bash
   python manage.py migrate
   ```

4. **Seed the database:**
   This sets up 6 demo users, a test group with time-scoped memberships, and an exchange rate.
   ```bash
   python manage.py seed_data
   ```

5. **Run the development server:**
   ```bash
   python manage.py runserver
   ```
   The backend will be available at `http://localhost:8000`. You can view the API documentation at `/api/docs/`.

### Frontend Setup

1. **Navigate to the frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Set up environment variables:**
   Create a `.env` file in the `frontend/` directory:
   ```
   VITE_API_URL=http://localhost:8000/api/v1
   ```

4. **Run the development server:**
   ```bash
   npm run dev
   ```
   The frontend will be available at `http://localhost:5173`.

## Deployment

### Backend (Render)
A `render.yaml` file is included in the project root for Infrastructure-as-Code deployment on Render. It provisions the web service, a PostgreSQL database, and a Redis instance automatically.

### Frontend (Vercel)
The frontend is pre-configured for deployment on Vercel. Simply import the `frontend/` directory and ensure the `VITE_API_URL` environment variable points to your deployed Render backend API.
