from flask import Flask, request, jsonify, render_template
import uuid

app = Flask(__name__)

# ---------------- In-memory DB ----------------
complaints_db = {}

# ---------------- Priority Prediction ----------------
def predict_priority(text):
    text = text.lower()
    if any(word in text for word in ["urgent", "fire", "fraud", "emergency", "accident"]):
        return "High"
    elif any(word in text for word in ["delay", "problem", "not working", "issue"]):
        return "Medium"
    else:
        return "Low"

# ---------------- General FAQ ----------------
def handle_general_queries(message):
    msg = message.lower()

    if "digital identity" in msg:
        return "A digital identity is created by registering your details and verifying official documents."

    if "documents" in msg and "verification" in msg:
        return "Required documents include ID proof, address proof, and a recent photograph."

    if "how long" in msg or "verification" in msg:
        return "Document verification usually takes 24 to 48 hours."

    if "file a complaint" in msg or "register a complaint" in msg:
        return "To file a complaint, type: register complaint"

    return None

# ---------------- Document Verification ----------------
def document_guidance():
    return (
        "Document Upload Guidance:\n"
        "- Upload clear scanned copies in PDF or image format.\n\n"
        "Verification Status:\n"
        "- Uploaded: Documents received\n"
        "- Under Review: Verification in progress\n"
        "- Verified: Successfully verified\n\n"
        "Trust Score:\n"
        "Ranges from 0 to 100. Higher score means higher credibility."
    )

# ---------------- Routes ----------------
@app.route("/")
def home():
    return "Chatbot System is running successfully."

@app.route("/chat-ui")
def chat_ui():
    return render_template("chat.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    message = data.get("message", "")
    session = data.get("session", {})

    # 1. FAQ
    faq = handle_general_queries(message)
    if faq:
        return jsonify({"reply": faq, "session": session})

    # 2. Document verification
    if "document" in message.lower() or "verification" in message.lower():
        return jsonify({"reply": document_guidance(), "session": session})

    # 3. Start complaint registration
    if "register complaint" in message.lower():
        session["stage"] = "department"
        return jsonify({"reply": "Please enter the department name.", "session": session})

    # 4. Complaint flow
    if session.get("stage") == "department":
        session["department"] = message
        session["stage"] = "issue"
        return jsonify({"reply": "Please enter the issue type.", "session": session})

    if session.get("stage") == "issue":
        session["issue"] = message
        session["stage"] = "description"
        return jsonify({"reply": "Please describe the complaint.", "session": session})

    if session.get("stage") == "description":
        complaint_id = str(uuid.uuid4())[:8]
        priority = predict_priority(message)

        complaints_db[complaint_id] = {
            "department": session["department"],
            "issue": session["issue"],
            "description": message,
            "priority": priority,
            "status": "Pending"
        }

        session.clear()

        return jsonify({
            "reply": (
                f"Complaint registered successfully.\n"
                f"Complaint ID: {complaint_id}\n"
                f"Priority: {priority}\n"
                f"Status: Pending"
            ),
            "session": session
        })

    # 5. Status check
    if "status" in message.lower():
        session["stage"] = "status"
        return jsonify({"reply": "Please enter your complaint ID.", "session": session})

    if session.get("stage") == "status":
        complaint = complaints_db.get(message.strip())
        session.clear()

        if complaint:
            return jsonify({
                "reply": (
                    f"Complaint Status:\n"
                    f"Department: {complaint['department']}\n"
                    f"Issue: {complaint['issue']}\n"
                    f"Priority: {complaint['priority']}\n"
                    f"Status: {complaint['status']}"
                ),
                "session": session
            })
        else:
            return jsonify({"reply": "Invalid complaint ID.", "session": session})

    return jsonify({"reply": "Sorry, I didn't understand that.", "session": session})

# ---------------- Main ----------------
if __name__ == "__main__":
    app.run(debug=True)
