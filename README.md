# 🎓 StudyBuddy

> A feature-rich, collaborative study group and discussion platform built with **Django**, **Django REST Framework**, HTML, CSS, and JavaScript.

---

## 📌 Overview

**StudyBuddy** is a full-stack Django web application designed to connect learners around specific topics of interest. Users can discover study rooms, host their own rooms, engage in real-time-style discussions, track room activities, and manage user profiles. The application also provides RESTful API endpoints for seamless external integration.

---

## ✨ Essential Features

### 🔐 User Authentication & Profile Management
- **Registration & Login**: Secure account creation with username normalization and password validation.
- **User Profiles**: Custom profile pages highlighting rooms created by the user, messages posted, and topics of interest.
- **Account Customization**: Edit user details directly through dedicated profile management forms.

### 💬 Study Room Operations (CRUD)
- **Create Rooms**: Hosts can create study rooms under existing or new topics (dynamic topic generation).
- **View Rooms**: Interactive room pages with detailed descriptions, member counts, message history, and active participants.
- **Update Rooms**: Room hosts can modify room details, topics, and descriptions.
- **Delete Rooms**: Room hosts have sole permission to remove their rooms with confirmation prompts.

### 🗨️ Real-Time Discussion & Activity Tracking
- **Interactive Messaging**: Registered users can post messages within any study room.
- **Automatic Participant Tracking**: Users automatically join a room's participant list upon posting.
- **Message Moderation**: Users can delete their own messages.
- **Global Activity Feed**: View recent messages and discussion updates across all study rooms.

### 🔍 Topic Filtering & Search Capabilities
- **Global Search**: Filter study rooms and discussion feeds dynamically by keyword (`q`) matching room names, topic names, or descriptions.
- **Topic Browser**: Explore popular study topics and view associated rooms.

### ⚡ RESTful API Integration
- **Django REST Framework API**: Clean JSON API endpoints to fetch room data programmatically.
- Endpoint discovery at `/api/`.

---

## 🛠️ Technology Stack & Dependencies

| Layer | Technology |
|---|---|
| **Backend Framework** | Python 3.x, Django 5.x |
| **API Framework** | Django REST Framework (`djangorestframework`) |
| **Database** | SQLite3 (`db.sqlite3`) |
| **Frontend** | HTML5, CSS3, JavaScript (Vanilla UI Components) |
| **Authentication** | Django Auth System (`django.contrib.auth`) |

---

## 🗄️ Database Architecture & Data Models

The application relies on three primary database models defined in [`base/models.py`](file:///c:/Users/umesh/OneDrive/Desktop/clones/studybuddy-django-/base/models.py):

```
+------------------+         +--------------------+         +--------------------+
|      Topic       |         |        Room        |         |      Message       |
+------------------+         +--------------------+         +--------------------+
| id (PK)          |<-------1| topic (FK)         |         | id (PK)            |
| name             |         | host (FK to User)  |<-------1| user (FK to User)  |
+------------------+         | name               |         | room (FK)          |
                             | description        |<-------1| body               |
                             | participants (M2M) |         | updated            |
                             | updated            |         | created            |
                             | created            |         +--------------------+
                             +--------------------+
```

- **`Topic`**: Represents subject categories (e.g., Python, JavaScript, Data Science).
- **`Room`**: Study spaces hosted by a `User`, tagged with a `Topic`, containing `participants` (Many-to-Many with `User`).
- **`Message`**: Discussion posts authored by a `User` inside a specific `Room`.

---

## 📁 Project Structure

```
studybuddy-django-/
├── base/                   # Core Django Application
│   ├── api/                # REST API views, serializers, & endpoints
│   │   ├── serializers.py  # RoomSerializer definitions
│   │   ├── urls.py         # API route configurations (/api/rooms/)
│   │   └── views.py        # API endpoint controllers
│   ├── migrations/         # Database migration files
│   ├── templates/base/     # App-specific HTML templates
│   │   ├── activity.html   # Activity feed view
│   │   ├── home.html       # Dashboard / home page layout
│   │   ├── profile.html    # User profile layout
│   │   ├── room.html       # Study room discussion interface
│   │   └── ...
│   ├── admin.py            # Django Admin registration (Room, Topic, Message)
│   ├── forms.py            # Django Forms (RoomForm, UserForm)
│   ├── models.py           # Database Schema (Topic, Room, Message)
│   ├── urls.py             # Web application routes
│   └── views.py            # Views & controller logic
├── djproject/              # Project Configuration Directory
│   ├── settings.py         # App settings, installed apps, middleware
│   ├── urls.py             # Root URL routing table
│   ├── asgi.py             # ASGI interface configuration
│   └── wsgi.py             # WSGI deployment configuration
├── static/                 # Static Assets (CSS, JS, Images)
├── templates/              # Root shared templates (main.html, navbar.html)
├── db.sqlite3              # Local SQLite Database
├── manage.py               # Django CLI utility script
└── README.md               # Project Documentation
```

---

## 🚀 Getting Started & Local Setup

Follow these steps to run **StudyBuddy** locally on your machine:

### 1. Prerequisites
- Python 3.10 or higher installed on your system.
- `pip` (Python package manager).

### 2. Clone the Repository
```bash
git clone https://github.com/<your-username>/studybuddy-django-.git
cd studybuddy-django-
```

### 3. Create & Activate a Virtual Environment
- **Windows**:
  ```powershell
  python -m venv venv
  .\venv\Scripts\activate
  ```
- **macOS / Linux**:
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 4. Install Dependencies
```bash
pip install django djangorestframework
```

### 5. Apply Database Migrations
```bash
python manage.py migrate
```

### 6. Create an Admin / Superuser Account (Optional)
```bash
python manage.py createsuperuser
```

### 7. Run the Development Server
```bash
python manage.py runserver
```

Open your browser and navigate to `http://127.0.0.1:8000/`.

---

## 🌐 API Endpoints Overview

The app exposes REST API endpoints powered by **Django REST Framework**:

| HTTP Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/` | Returns list of available API routes |
| `GET` | `/api/rooms/` | Returns a JSON list of all study rooms |
| `GET` | `/api/rooms/<id>/` | Returns JSON details for a specific room |

#### Sample API Response (`GET /api/rooms/`):
```json
[
  {
    "id": 1,
    "host": 1,
    "topic": 1,
    "name": "Python Mastery & Django",
    "description": "Discussing Python backend concepts and REST APIs.",
    "participants": [1, 2],
    "updated": "2026-09-12T05:00:00Z",
    "created": "2026-09-12T04:00:00Z"
  }
]
```

---

## 🔑 Access Control & Authorization Rules

- **Unauthenticated Users**:
  - Browse study rooms, view discussion messages, view topics, explore user profiles, and query API endpoints.
  - Redirected to the login page when trying to create, edit, or delete rooms/messages.
- **Authenticated Users**:
  - Create study rooms and dynamically add topics.
  - Post discussion messages in rooms.
  - Edit their user profile.
- **Resource Owners (Hosts / Authors)**:
  - Only the host of a room can **update** or **delete** that room.
  - Only the author of a message can **delete** that message.

---

## 🤝 Contributing

Contributions are welcome! If you'd like to improve StudyBuddy:
1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

---

## 📜 License

This project is open-source and available under the [MIT License](LICENSE).
