# Chatbot Backend Setup Guide

## Prerequisites
- Python 3.8+
- OpenAI API key (get one at https://platform.openai.com/api-keys)

## Installation

1. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```

2. **Activate the virtual environment:**
   - **Windows (Command Prompt):**
     ```bash
     venv\Scripts\activate
     ```
   - **Windows (PowerShell):**
     ```bash
     venv\Scripts\Activate.ps1
     ```
   - **macOS/Linux:**
     ```bash
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   - Copy `.env.example` to `.env`
   - Add your OpenAI API key to `.env`:
     ```
     OPENAI_API_KEY=sk-...
     ```

## Running the Backend

```bash
python main.py
```

The server will start on `http://localhost:5000`

## Frontend Configuration

Make sure your frontend's `.env` or environment configuration includes:
```
VITE_API_URL=http://localhost:5000
```

## API Endpoints

### POST `/chats`
Creates a new chat session.

**Response:**
```json
{
  "id": "uuid-here"
}
```

### POST `/chats/{chat_id}`
Send a message and stream the response.

**Request Body:**
```json
{
  "message": "Your message here"
}
```

**Response:**
Server-Sent Events (SSE) stream with chunks of text.

### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "ok"
}
```

## Notes

- Chat histories are stored in memory (will be lost on server restart)
- For production, use a persistent database like PostgreSQL or MongoDB
- Consider implementing:
  - User authentication
  - Database persistence
  - Rate limiting
  - Message logging
  - Error handling improvements
