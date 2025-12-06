import os
import json
import uuid
from flask import Flask, request, Response, jsonify
from flask_cors import CORS
import pinecone
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# Initialize Pinecone v8 + OpenAI
pc = pinecone.Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index = pc.Index(os.getenv("PINECONE_INDEX"))

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

chat_histories = {}


# ------------------------------------------------------------
#   SIMPLE INTENT DETECTOR → Should we use RAG or not?
# ------------------------------------------------------------

def needs_rag(user_message):
    keywords = [
        "food", "dish", "eat", "order", "menu", "recommend", "spicy",
        "sweet", "biryani", "tikka", "curry", "price", "available",
        "veg", "non veg", "vegetarian", "starter", "main course",
        "dessert", "drink", "beverage"
    ]

    text = user_message.lower()
    return any(kw in text for kw in keywords)


# ------------------------------------------------------------
#              VECTOR SEARCH USING PINECONE
# ------------------------------------------------------------

def vector_search(query):
    embedding = client.embeddings.create(
        model="text-embedding-3-small",
        input=query
    ).data[0].embedding

    results = index.query(
        vector=embedding,
        top_k=5,
        include_metadata=True
    )

    if not results.matches:
        return "No matching menu items found."

    context = "Top menu matches:\n"
    for match in results.matches:
        md = match.metadata
        context += (
            f"- {md['name']} (spice {md['spice_level']}/10, "
            f"category: {md['category']}) — {md['description']}\n"
        )

    return context


# ------------------------------------------------------------
#                 CREATE NEW CHAT
# ------------------------------------------------------------

@app.route("/chats", methods=["POST"])
def create_chat():
    chat_id = str(uuid.uuid4())
    chat_histories[chat_id] = []
    return jsonify({"id": chat_id}), 201


# ------------------------------------------------------------
#            HANDLE MESSAGES + STREAMING
# ------------------------------------------------------------

@app.route("/chats/<chat_id>", methods=["POST"])
def send_message(chat_id):
    data = request.get_json()
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Message is empty"}), 400

    if chat_id not in chat_histories:
        chat_histories[chat_id] = []

    # --------------------------------------------------------
    #             SMART LOGIC: Use RAG only if needed
    # --------------------------------------------------------
    if needs_rag(user_message):
        rag_context = vector_search(user_message)
        system_prompt = {
            "role": "system",
            "content": (
                "You are a restaurant AI assistant. Use ONLY the menu data "
                "below for food-related answers.\n\n"
                f"=== MENU DATA ===\n{rag_context}"
            )
        }
    else:
        system_prompt = {
            "role": "system",
            "content": (
                "You are a friendly restaurant chatbot. Respond normally to "
                "greetings or general conversation. Use menu knowledge ONLY "
                "when the user explicitly asks about food."
            )
        }

    # Build message history for OpenAI
    messages = [system_prompt] + chat_histories[chat_id] + [
        {"role": "user", "content": user_message}
    ]

    chat_histories[chat_id].append({"role": "user", "content": user_message})

    # --------------------------------------------------------
    #                  STREAM OPENAI RESPONSE (FIXED)
    # --------------------------------------------------------

    def reply_stream():
        try:
            stream = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                stream=True
            )

            full_response = ""

            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    text = chunk.choices[0].delta.content
                    full_response += text
                    yield f"data: {json.dumps({'content': text})}\n\n"

            # Save assistant response
            chat_histories[chat_id].append({
                "role": "assistant",
                "content": full_response
            })

            yield "data: [DONE]\n\n"

        except Exception as e:
            print("STREAM ERROR:", e)
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return Response(
        reply_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# ------------------------------------------------------------
#                       HEALTH CHECK
# ------------------------------------------------------------

@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ------------------------------------------------------------
#                     START SERVER
# ------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
