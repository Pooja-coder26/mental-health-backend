import asyncio
import json
import sqlite3
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from nlp import analyze_text  # Make sure nlp.py exists in the same folder

# ----------------------------------------------------------
# 💬 FastAPI setup
# ----------------------------------------------------------
app = FastAPI(title="MentalHealth Chat Backend")

# Enable CORS (allow frontend connection)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (safe for testing)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------------------------
# 💾 SQLite Database setup
# ----------------------------------------------------------
DB = "messages.db"

def init_db():
    """Create messages table if not exists"""
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT,
            message TEXT,
            sentiment TEXT,
            emotion TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    con.commit()
    con.close()

def save_message(user, message, sentiment, emotion):
    """Save user messages and detected emotion"""
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute(
        "INSERT INTO messages (user, message, sentiment, emotion) VALUES (?, ?, ?, ?)",
        (user, message, sentiment, emotion)
    )
    con.commit()
    con.close()

# Initialize DB when backend starts
init_db()

# ----------------------------------------------------------
# 🤖 Emotion-based feedback system
# ----------------------------------------------------------
def get_recommendation(emotion):
    """Return supportive feedback based on detected emotion"""
    recommendations = {
        "joy": "That's wonderful! Keep doing what makes you happy and spread positivity 😊",
        "sadness": "I'm here for you. It’s okay to feel sad sometimes. Try deep breathing or journaling 💙",
        "anger": "Take a short walk or listen to calming music. You deserve peace 😌",
        "fear": "It's normal to feel anxious. Ground yourself with slow breathing and self-care 🌿",
        "neutral": "Keep checking in with yourself — balance is a great place to be ⚖️",
    }
    return recommendations.get(emotion, "Stay positive and take care of yourself 💫")

# ----------------------------------------------------------
# 🌐 WebSocket Connection Manager
# ----------------------------------------------------------
class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.append(websocket)
        print("🟢 WebSocket connected:", websocket.client)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active:
            self.active.remove(websocket)
            print("🔴 WebSocket disconnected:", websocket.client)

    async def broadcast(self, data: dict):
        """Send data to all connected clients"""
        text = json.dumps(data)
        for conn in list(self.active):
            try:
                await conn.send_text(text)
            except:
                self.disconnect(conn)

manager = ConnectionManager()

# ----------------------------------------------------------
# 🧩 WebSocket endpoint for live chat
# ----------------------------------------------------------
@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            user = payload.get("user", "anonymous")
            message = payload.get("message", "")

            # Run NLP analysis
            sentiment, emotion = analyze_text(message)
            save_message(user, message, sentiment, emotion)

            # Create supportive bot reply
            bot_reply = get_recommendation(emotion)

            # Log the conversation in backend terminal
            print(f"📩 {user}: {message}")
            print(f"🧠 Detected — Sentiment: {sentiment}, Emotion: {emotion}")
            print(f"🤖 Bot Reply: {bot_reply}\n")

            # Send user message
            await manager.broadcast({
                "type": "user_message",
                "user": user,
                "message": message,
                "sentiment": sentiment,
                "emotion": emotion
            })

            await asyncio.sleep(0.1)

            # Send bot reply
            await manager.broadcast({
                "type": "bot_message",
                "user": "bot",
                "message": bot_reply,
                "sentiment": None,
                "emotion": None
            })

    except WebSocketDisconnect:
        manager.disconnect(websocket)

# ----------------------------------------------------------
# 📊 Endpoint: Get emotion history for a user
# ----------------------------------------------------------
@app.get("/history/{user}")
def get_history(user: str):
    """Return all past messages, emotions & timestamps for a given user"""
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute(
        "SELECT sentiment, emotion, timestamp FROM messages WHERE user=? ORDER BY timestamp ASC",
        (user,)
    )
    data = cur.fetchall()
    con.close()

    # Convert to structured format
    history = [{"sentiment": s, "emotion": e, "timestamp": t} for (s, e, t) in data]
    return {"user": user, "history": history}

# ----------------------------------------------------------
# 🧭 Simple root route (for test in browser)
# ----------------------------------------------------------
@app.get("/")
async def root():
    return {"message": "✅ Mental Health Chat Backend is running and ready!"}
