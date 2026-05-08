# Backend — Trivia API

## Setting up the Backend

### Install Dependencies

1. **Python 3.7+** — [python docs](https://docs.python.org/3/using/unix.html#getting-and-installing-the-latest-version-of-python)

2. **Virtual Environment** — recommended to isolate project dependencies:

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

3. **PIP Dependencies** — from the `/backend` directory:

```bash
pip install -r requirements.txt
```

Key dependencies: Flask, SQLAlchemy, Flask-CORS, psycopg2-binary.

### Environment Variables

Sensitive configuration is read from environment variables. Create a `.env` file or export before running:

```bash
export DB_USER=postgres
export DB_PASSWORD=password
export DB_HOST=localhost:5432
export DB_NAME=trivia
```

### Set up the Database

```bash
createdb trivia
psql trivia < trivia.psql
```

### Run the Server

From the `backend/` directory with the virtual environment active:

```bash
flask run --reload
```

The server starts on `http://127.0.0.1:5000`.

---

## API Reference

### Base URL

`http://127.0.0.1:5000`

All responses are JSON. Successful responses include `"success": true`; error responses include `"success": false`, `"error"` (HTTP status code), and `"message"`.

---

### GET `/categories`

Fetches all question categories.

- **Request parameters:** none
- **Response:**

```json
{
  "success": true,
  "categories": {
    "1": "Science",
    "2": "Art",
    "3": "Geography",
    "4": "History",
    "5": "Entertainment",
    "6": "Sports"
  }
}
```

---

### GET `/questions?page=<int>`

Returns a paginated list of questions (10 per page) along with all categories.

- **Query parameters:** `page` (integer, default 1)
- **Response:**

```json
{
  "success": true,
  "questions": [
    {
      "id": 1,
      "question": "What is the largest planet?",
      "answer": "Jupiter",
      "category": "1",
      "difficulty": 2
    }
  ],
  "total_questions": 23,
  "categories": { "1": "Science", "2": "Art" },
  "current_category": null
}
```

- **Errors:** `404` if page is out of range.

---

### DELETE `/questions/<int:id>`

Deletes the question with the given ID.

- **URL parameters:** `id` — question ID
- **Response:**

```json
{
  "success": true,
  "deleted": 12
}
```

- **Errors:** `404` if question not found.

---

### POST `/questions`

**Create a new question** — when body contains `question`, `answer`, `category`, `difficulty`:

- **Request body:**

```json
{
  "question": "What is the speed of light?",
  "answer": "299,792,458 m/s",
  "category": "1",
  "difficulty": 4
}
```

- **Response:**

```json
{
  "success": true,
  "created": 24
}
```

- **Errors:** `422` if any required field is missing; `400` if body is absent.

---

**Search questions** — when body contains `searchTerm`:

- **Request body:**

```json
{ "searchTerm": "title" }
```

- **Response:**

```json
{
  "success": true,
  "questions": [ { "id": 5, "question": "...", "answer": "...", "category": "4", "difficulty": 1 } ],
  "total_questions": 3,
  "current_category": null
}
```

The search is case-insensitive and matches any substring.

---

### GET `/categories/<int:id>/questions`

Returns all questions belonging to a specific category.

- **URL parameters:** `id` — category ID
- **Response:**

```json
{
  "success": true,
  "questions": [ { "id": 1, "question": "...", "answer": "...", "category": "1", "difficulty": 2 } ],
  "total_questions": 4,
  "current_category": "Science"
}
```

- **Errors:** `404` if category not found.

---

### POST `/quizzes`

Returns a random question from the chosen category that has not already been asked.

- **Request body:**

```json
{
  "previous_questions": [1, 4, 20],
  "quiz_category": { "type": "Science", "id": "1" }
}
```

Use `"id": 0` (or `"id": "0"`) to play across all categories.

- **Response:**

```json
{
  "success": true,
  "question": {
    "id": 22,
    "question": "Hematology is a branch of medicine involving the study of what?",
    "answer": "Blood",
    "category": "1",
    "difficulty": 4
  }
}
```

Returns `"question": null` when no unused questions remain (signals game over).

- **Errors:** `400` if body or `quiz_category` is missing.

---

### Error Responses

| Status | Message |
|--------|---------|
| 400 | bad request |
| 404 | resource not found |
| 422 | unprocessable |
| 500 | internal server error |

Example:

```json
{
  "success": false,
  "error": 404,
  "message": "resource not found"
}
```

---

## Testing

Create a test database and run the suite:

```bash
dropdb trivia_test
createdb trivia_test
python test_flaskr.py
```

The test suite seeds its own data in `setUp` and tears it down after each test — no need to load `trivia.psql` separately.
