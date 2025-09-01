from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
import speedtest
from datetime import datetime
import os
from dotenv import load_dotenv   # <-- add this

# Load .env file
load_dotenv()

# Load production config
from config import ProductionConfig

app = Flask(__name__)
app.config.from_object(ProductionConfig)

# Debug check
print("✅ Using DB:", app.config.get("SQLALCHEMY_DATABASE_URI"))

db = SQLAlchemy(app)


# ---- Models ----
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class SpeedHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    download = db.Column(db.Float)
    upload = db.Column(db.Float)
    ping = db.Column(db.Float)
    time = db.Column(db.String(100))

# ---- Context processor ----
@app.context_processor
def inject_datetime():
    return {"datetime": datetime}

# ---- Routes ----
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if User.query.filter_by(username=username).first():
            return "Username already exists!"

        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        user = User.query.filter_by(username=username, password=password).first()
        if user:
            session["user_id"] = user.id
            return redirect(url_for("dashboard"))
        return "Invalid credentials!"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html")

@app.route("/speedtest")
def run_speedtest():
    if "user_id" not in session:
        return redirect(url_for("login"))

    st = speedtest.Speedtest()
    st.get_best_server()
    download_speed = round(st.download() / 1_000_000, 2)
    upload_speed = round(st.upload() / 1_000_000, 2)
    ping = st.results.ping
    time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    record = SpeedHistory(
        user_id=session["user_id"],
        download=download_speed,
        upload=upload_speed,
        ping=ping,
        time=time_now,
    )
    db.session.add(record)
    db.session.commit()

    return render_template(
        "speedtest.html",
        download=download_speed,
        upload=upload_speed,
        ping=ping,
        time=time_now
    )

@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    records = SpeedHistory.query.filter_by(user_id=session["user_id"]).all()
    return render_template("history.html", records=records)

# ---- Run ----
if __name__ == "__main__":
    with app.app_context():
        db.create_all()   # ensures tables exist in Railway DB
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
