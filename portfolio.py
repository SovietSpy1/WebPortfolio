import os
import re
from smtplib import SMTPException

from flask import Flask, jsonify, render_template, request
from flask_mail import Mail, Message


app = Flask(__name__)
app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER", "smtp.gmail.com"),
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_RECIPIENT=os.getenv("MAIL_RECIPIENT", "michaelbiggar2005@outlook.com"),
    MAX_CONTENT_LENGTH=32 * 1024,
)
mail = Mail(app)

CONTACT_FIELDS = {
    "firstName": 80,
    "lastName": 80,
    "email": 254,
    "phone": 40,
    "subject": 30,
    "message": 5000,
}
CONTACT_SUBJECTS = {"web", "backend", "graphics", "games", "other"}


@app.get("/")
def index():
    section = request.args.get("section", "home")
    if section not in {"home", "about", "projects", "contact"}:
        section = "home"
    return render_template("index.html", active_section=section)


@app.post("/contact")
def contact():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Please submit the contact form as JSON."), 400

    fields = {}
    for name, limit in CONTACT_FIELDS.items():
        value = data.get(name, "")
        if not isinstance(value, str) or len(value) > limit:
            return jsonify(error="One or more fields are invalid or too long."), 400
        fields[name] = value.strip()
        if name != "phone" and not fields[name]:
            return jsonify(error="Please fill out all required fields."), 400
        if name != "message" and any(ch in fields[name] for ch in "\r\n"):
            return jsonify(error="One or more fields contain an unexpected line break."), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", fields["email"]):
        return jsonify(error="Please enter a valid email address."), 400
    if fields["subject"] not in CONTACT_SUBJECTS:
        return jsonify(error="Please select a subject from the list."), 400
    if not app.config["MAIL_USERNAME"] or not app.config["MAIL_PASSWORD"]:
        return jsonify(error="The form is unavailable right now. Please email me directly."), 503

    message = Message(
        subject="New message from your portfolio",
        sender=app.config["MAIL_USERNAME"],
        recipients=[app.config["MAIL_RECIPIENT"]],
        body=(
            f"Name: {fields['firstName']} {fields['lastName']}\n"
            f"Email: {fields['email']}\n"
            f"Phone: {fields['phone']}\n"
            f"Subject: {fields['subject']}\n\n"
            f"{fields['message']}"
        ),
    )
    try:
        mail.send(message)
    except (SMTPException, OSError):
        app.logger.warning("Portfolio contact email delivery failed.")
        return jsonify(error="The message could not be sent. Please email me directly."), 502
    return jsonify(status="1")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
