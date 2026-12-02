# StudyBuddy

A collaborative study room and discussion web application built with **Django**, **SQLite**, **HTML/CSS**, and **JavaScript**. StudyBuddy connects learners around shared topics of interest—allowing users to create study rooms, join topic-based discussions, track recent activity, and customize their profiles.

---

## Overview

Finding focused study partners and topic-specific discussion spaces online can be fragmented. **StudyBuddy** solves this by organizing conversations into **Topics** and **Study Rooms**:

1. **Discover & Filter**: Visitors can browse rooms on the home feed, filter by topic, or search across room names, topics, and descriptions.
2. **Authenticate**: Users register for an account (or log in) and can reset forgotten passwords via email token links.
3. **Host & Participate**: Authenticated users can create study rooms under existing or newly created topics, join conversations by posting messages, and appear in the room's participant list.
4. **Manage Profiles & Moderation**: Room hosts can edit or delete their rooms, users can delete their own messages, and users can update their account details, bio, and profile avatar.

---

## Features

### Implemented Features

- **User Authentication & Account Management**
  - Registration using Django's `UserCreationForm` with automatic lowercase username normalization and automatic `UserProfile` creation via a `post_save` signal.
  - Session-based login and logout (`django.contrib.auth`).
  - Complete **Password Reset** flow using Django's built-in class-based views (`PasswordResetView`, `PasswordResetDoneView`, `PasswordResetConfirmView`, `PasswordResetCompleteView`) with signed `uidb64`/`token` validation and console email backend for local development.
- **Study Rooms (CRUD)**
  - Create rooms with dynamic topic lookup/creation (`Topic.objects.get_or_create`).
  - View room details, host info, participant list, and chronological message threads (requires login).
  - Update and delete rooms restricted to the room's `host` (returns `403 Forbidden` otherwise).
- **Messaging & Activity Feed**
  - Post messages inside study rooms (HTTP `POST` + redirect) with automatic participant registration (`room.participants.add(request.user)`).
  - Delete own messages with confirmation prompt and ownership verification (`403 Forbidden` for non-owners).
  - Recent activity sidebar on the home feed and a dedicated paginated `/activity/` page (10 messages per page).
- **Search, Topics & Pagination**
  - Keyword search (`?q=...`) filtering rooms by topic name, room name, or description (`icontains`), plus topic-filtered activity messages on the home page.
  - Top 5 topics sidebar on the home page and a dedicated searchable `/topics/` page.
  - Paginated home room feed (5 rooms per page) preserving the active search query `q`.
- **User Profiles & Avatars**
  - Public profile pages (`/profile/<pk>/`) displaying user bio, avatar, hosted rooms, and recent messages.
  - Profile editing (`/update-user/`) supporting username, email, display name, bio, and avatar image uploads (`Pillow` + `ImageField` stored in `media/avatars/`).
- **Security Features**
  - PBKDF2 password hashing and Django's built-in `AUTH_PASSWORD_VALIDATORS` (similarity, minimum length, common passwords, numeric-only).
  - CSRF protection (`CsrfViewMiddleware` and `{% csrf_token %}` on all `POST` forms).
  - `@login_required` access control on room viewing, room creation/editing/deletion, message deletion, and profile updates.
  - Server-side ownership checks (`HttpResponseForbidden`) for room updates/deletes and message deletes.
  - Environment-based `SECRET_KEY` loading via `python-dotenv` (application raises `ImproperlyConfigured` if missing).
  - Single-use cryptographic password reset tokens and non-enumerating password reset responses.

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Backend Framework** | Python 3.12, Django 6.1.3 | Core web framework, MVT routing, ORM, auth, templates |
| **Database** | SQLite (`db.sqlite3`) | Local relational database |
| **Image Handling** | Pillow 13.0.0 | `ImageField` validation and avatar uploads |
| **Configuration** | python-dotenv 1.2.4 | Loads `SECRET_KEY` from `.env` |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Django templates, responsive styling, dropdown & scroll behavior |
| **API Package (Installed, Inactive)** | djangorestframework 3.18.3 | Listed in `requirements.txt`; currently commented out in `settings.py` with no API endpoints implemented |

---

## Project Architecture

StudyBuddy follows Django's **Model-View-Template (MVT)** architecture:

```text
Browser Request
      │
      ▼
djproject/urls.py  ──►  base/urls.py (URL Routing)
                              │
                              ▼
                        base/views.py (View Logic & Auth Checks)
                         │          │
            reads/writes │          │ passes context
                         ▼          ▼
                  base/models.py   base/templates/base/*.html
                 (Django ORM)      (+ templates/main.html & navbar.html)
                         │          │
                         ▼          ▼
                    db.sqlite3    Rendered HTML Response
```

- **Models (`base/models.py`)**: Define `UserProfile`, `Topic`, `Room`, and `Message` schemas and relationships.
- **Views (`base/views.py`)**: Handle HTTP requests, enforce `@login_required` and host/author permissions, query/mutate data via the Django ORM, and pass context dictionaries to templates.
- **Templates (`templates/`, `base/templates/base/`)**: Render dynamic HTML using Django Template Language (DTL), inheriting from `templates/main.html`.
- **URLs (`djproject/urls.py`, `base/urls.py`)**: Map URL paths to function-based views and Django's built-in password reset class-based views.

---

## Database Design

StudyBuddy uses **SQLite** (`db.sqlite3`) configured in `djproject/settings.py`. The schema consists of Django's built-in `User` model plus four custom models in `base/models.py`:

```text
+------------------+          1:1          +----------------------+
|    auth.User     |◄─────────────────────►|     UserProfile      |
+------------------+                       +----------------------+
| id (PK)          |                       | id (PK)              |
| username         |                       | user (OneToOne, FK)  |
| email            |                       | name                 |
| password (hash)  |                       | bio                  |
+--------+---------+                       | avatar (ImageField)  |
         │                                 +----------------------+
         │ 1:N (host, SET_NULL)
         │ M:N (participants)
         ▼
+------------------+          N:1          +----------------------+
|       Room       |──────────────────────►|        Topic         |
+------------------+                       +----------------------+
| id (PK)          |                       | id (PK)              |
| host (FK->User)  |                       | name                 |
| topic (FK->Topic)|                       +----------------------+
| name             |
| description      |
| participants(M2M)|
| updated, created |
+--------+---------+
         │ 1:N (CASCADE)
         ▼
+------------------+
|     Message      |
+------------------+
| id (PK)          |
| user (FK->User)  |
| room (FK->Room)  |
| body             |
| updated, created |
+------------------+
```

- **`UserProfile`**: Extends `auth.User` via a `OneToOneField` (`related_name='profile'`), storing optional `name`, `bio`, and `avatar` (`media/avatars/`). Auto-created on user creation via a `post_save` signal.
- **`Topic`**: Subject category (`name`).
- **`Room`**: Study room with a `host` (`ForeignKey` to `User`, `SET_NULL`), `topic` (`ForeignKey` to `Topic`, `SET_NULL`), `participants` (`ManyToManyField` to `User`), and timestamps. Ordered by `['-updated', '-created']`.
- **`Message`**: Discussion post linked to `User` (`CASCADE`) and `Room` (`CASCADE`). Ordered by `['-updated', '-created']` by default (chronological `order_by('created')` inside room view).

---

## Project Structure

```text
studybuddy-django-/
├── base/                           # Core Django application
│   ├── migrations/                 # Database schema migrations (0001 - 0004)
│   ├── templates/base/             # App templates (home, room, profile, forms, password reset)
│   ├── admin.py                    # Registers Room, Topic, Message, UserProfile in Django Admin
│   ├── apps.py                     # BaseConfig app configuration
│   ├── forms.py                    # RoomForm, UserForm, UserProfileForm
│   ├── models.py                   # UserProfile, Topic, Room, Message + post_save signal
│   ├── tests.py                    # Automated tests (PasswordResetFlowTests)
│   ├── urls.py                     # App URL routes & built-in password reset views
│   └── views.py                    # Function-based views for rooms, auth, profiles, search
├── djproject/                      # Django project configuration
│   ├── asgi.py                     # ASGI entry point
│   ├── settings.py                 # Settings, dotenv SECRET_KEY, SQLite, static/media, console email
│   ├── urls.py                     # Root URLs (admin/, base.urls, debug media serving)
│   └── wsgi.py                     # WSGI entry point
├── static/                         # Static assets
│   ├── images/                     # Logo, default avatar, SVG icons, favicon
│   ├── js/script.js                # Navbar dropdown toggle, image preview handler, auto-scroll
│   └── styles/style.css            # Application stylesheet
├── templates/                      # Project-wide base templates
│   ├── main.html                   # Master HTML layout, flash messages, CSS/JS includes
│   └── navbar.html                 # Navigation bar, global search input, user dropdown
├── .env.example                    # Template for required environment variables
├── .gitignore                      # Excludes venv, db.sqlite3, .env, media/, caches
├── manage.py                       # Django management CLI
└── requirements.txt                # Pinned Python dependencies
```

---

## Installation and Setup (Windows)

### Prerequisites

- **Python 3.12+** (project tested with Python 3.12.5)
- **Git**

### Setup Steps

1. **Clone the repository**

   ```powershell
   git clone https://github.com/Purv20/studybuddy-django-.git
   cd studybuddy-django-
   ```

2. **Create and activate a virtual environment**

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   *(If PowerShell blocks script execution, run `.\venv\Scripts\activate.bat` in Command Prompt or adjust your execution policy for the current process.)*

3. **Install dependencies**

   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   Copy `.env.example` to `.env` and set a valid `SECRET_KEY` (see [Environment Variables](#environment-variables) below).

5. **Run database migrations**

   ```powershell
   python manage.py migrate
   ```

6. **(Optional) Create an admin superuser**

   ```powershell
   python manage.py createsuperuser
   ```

7. **Start the development server**

   ```powershell
   python manage.py runserver
   ```

   Open `http://127.0.0.1:8000/` in your browser.

---

## Environment Variables

`djproject/settings.py` loads variables from `.env` using `python-dotenv`. Currently, one environment variable is required:

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Django cryptographic signing key. If unset, Django raises `ImproperlyConfigured`. |

Generate a new secret key and add it to `.env`:

```powershell
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Paste the generated value into `.env`:

```env
SECRET_KEY=your-generated-secret-key
```

> **Note:** Never commit `.env` or real secret keys to version control. `.env` is already listed in `.gitignore`.

---

## Testing

Run the automated test suite using Django's test runner:

```powershell
python manage.py test
```

### Current Test Coverage

`base/tests.py` contains `PasswordResetFlowTests` (4 tests), which verify:

1. The login page renders the "Forgot password?" link pointing to `password_reset`.
2. Submitting an unknown email to `password_reset` redirects to `password_reset_done` without sending an email (preventing account enumeration).
3. The full end-to-end password reset flow: email generation, `uidb64`/`token` link validation, weak-password rejection via `AUTH_PASSWORD_VALIDATORS`, password update, login with new vs. old password, and rejection of reused tokens.
4. Invalid or malformed reset tokens render the expired/invalid link state (`validlink == False`).

---

## Future Improvements (Planned / Not Yet Implemented)

The following enhancements are **not yet implemented** in the current codebase and are planned for future iterations:

- **Real-Time Messaging**: Replace full-page HTTP `POST` refreshes with **WebSockets** via **Django Channels** and **Redis** as a channel layer.
- **Production Database**: Migrate from SQLite to **PostgreSQL** for concurrent writes and production scalability.
- **REST API**: Enable and build out **Django REST Framework** endpoints (currently commented out in `settings.py`).
- **Expanded Test Suite**: Add unit and integration tests for room CRUD, message creation/deletion, profile updates, permissions, and search/pagination.
- **Production Hardening & Deployment**: Configure `DEBUG=False`, `ALLOWED_HOSTS`, SMTP email backend for password resets, `collectstatic` / WhiteNoise or object storage for media, and container/cloud deployment.

---

## Author

- **Purv20** — [GitHub](https://github.com/Purv20)
