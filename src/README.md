# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                          |
| ------ | ----------------------------------------------------------------- | -------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count  |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                              |
| GET    | `/announcements`                                                  | Get all currently active announcements (public, used for the banner) |
| GET    | `/announcements/all?teacher_username=...`                         | Get every announcement, active or expired (requires authentication)  |
| POST   | `/announcements?teacher_username=...`                             | Create a new announcement (requires authentication)                  |
| PUT    | `/announcements/{announcement_id}?teacher_username=...`           | Update an announcement (requires authentication)                     |
| DELETE | `/announcements/{announcement_id}?teacher_username=...`           | Delete an announcement (requires authentication)                     |

### Announcements

Announcements are stored in the database and shown to all visitors in a banner
while they are active. An announcement is **active** when its expiration date is
today or later and, if a start date is provided, that start date is today or
earlier. Each announcement requires a `message` and an `expiration_date`
(`YYYY-MM-DD`); `start_date` is optional. Creating, editing, and deleting
announcements is limited to signed-in teachers via the "Announcements" button in
the header.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:
   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
