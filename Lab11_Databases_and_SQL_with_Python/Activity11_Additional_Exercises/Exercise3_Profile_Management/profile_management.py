
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, current_user
from werkzeug.utils import secure_filename
from PIL import Image
import os
import uuid

app = Flask(__name__)
app.config["SECRET_KEY"] = "lab11secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///profiles.db"

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# User Profile Table
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    display_name = db.Column(db.String(100))
    image_filename = db.Column(db.String(255))


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Create Database
with app.app_context():
    db.create_all()

    if not User.query.filter_by(username="student").first():
        db.session.add(User(username="student", display_name="Student"))
        db.session.commit()


# Login Route
@app.route("/login")
def login():
    user = User.query.filter_by(username="student").first()
    login_user(user)
    return redirect(url_for("dashboard"))


# Dashboard
@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html", user=current_user)


# Update Profile
@app.route("/update_profile", methods=["POST"])
@login_required
def update_profile():
    display_name = request.form.get("display_name", "").strip()
    image = request.files.get("profile_image")

    if not display_name:
        flash("Please enter a display name.")
        return redirect(url_for("dashboard"))

    current_user.display_name = display_name

    if image and image.filename:
        filename = secure_filename(image.filename)

        if "." not in filename:
            flash("Invalid image file.")
            return redirect(url_for("dashboard"))

        extension = filename.rsplit(".", 1)[1].lower()
        allowed_types = {
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png"
        }

        if extension not in allowed_types or image.mimetype != allowed_types[extension]:
            flash("Only valid JPG, JPEG, and PNG images are allowed.")
            return redirect(url_for("dashboard"))

        try:
            picture = Image.open(image.stream)
            picture.verify()
            image.stream.seek(0)
        except Exception:
            flash("Invalid image file.")
            return redirect(url_for("dashboard"))

        new_filename = str(uuid.uuid4()) + "." + extension
        image.save(os.path.join(UPLOAD_FOLDER, new_filename))
        current_user.image_filename = new_filename

    db.session.commit()
    flash("Profile updated successfully!")

    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
