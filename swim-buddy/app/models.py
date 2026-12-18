"""The database tables. Changes here are applied with migrations (see README),
so real members' data is never wiped when the app grows."""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db, login_manager


def utcnow():
    # All timestamps are stored in UTC, the one world clock.
    return datetime.now(timezone.utc)


LEVELS = {
    1: "Learning",
    2: "A few laps",
    3: "Comfortable",
    4: "Strong",
    5: "Competitive",
}

TIME_SLOTS = {
    "wd_morning": "Weekday mornings",
    "wd_evening": "Weekday evenings",
    "we_morning": "Weekend mornings",
    "we_evening": "Weekend evenings",
}

GOALS = {
    "fitness": "Get fitter",
    "learn": "Learn or improve technique",
    "social": "Meet people",
    "distance": "Swim further",
}

BUDDY_PREFS = {"any": "Anyone", "women": "Women only", "men": "Men only"}
GENDERS = {"": "Prefer not to say", "woman": "Woman", "man": "Man", "other": "Other"}


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    city = db.Column(db.String(120), nullable=False, default="")
    country = db.Column(db.String(2), nullable=False, default="")  # ISO code
    level = db.Column(db.Integer, nullable=False, default=2)
    free_times = db.Column(db.JSON, nullable=False, default=list)
    goal = db.Column(db.String(20), nullable=False, default="fitness")
    gender = db.Column(db.String(10), nullable=False, default="")
    buddy_pref = db.Column(db.String(10), nullable=False, default="any")
    bio = db.Column(db.String(280), nullable=False, default="")
    # Shown to a buddy only after both people agree.
    contact = db.Column(db.String(120), nullable=False, default="")
    language = db.Column(db.String(8), nullable=False, default="en")
    timezone = db.Column(db.String(64), nullable=False, default="UTC")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    swims = db.relationship("Swim", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def profile_complete(self):
        return bool(self.city and self.country and self.free_times)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Swim(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    swam_on = db.Column(db.Date, nullable=False)
    distance_m = db.Column(db.Integer)
    minutes = db.Column(db.Integer)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="swims")


class BuddyRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    from_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    to_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    mode = db.Column(db.String(10), nullable=False, default="local")  # local / global / travel
    status = db.Column(db.String(10), nullable=False, default="pending")  # pending / accepted / declined
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    sender = db.relationship("User", foreign_keys=[from_id])
    receiver = db.relationship("User", foreign_keys=[to_id])

    __table_args__ = (db.UniqueConstraint("from_id", "to_id", name="uq_buddy_pair"),)


class Challenge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    starts_on = db.Column(db.Date, nullable=False)
    ends_on = db.Column(db.Date, nullable=False)


CHALLENGE_GOALS = {4: "Splash (4 swims)", 8: "Steady (8 swims)", 12: "Strong (12 swims)"}


class ChallengeEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("challenge.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    goal_swims = db.Column(db.Integer, nullable=False, default=4)
    joined_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    challenge = db.relationship("Challenge")
    user = db.relationship("User")

    __table_args__ = (db.UniqueConstraint("challenge_id", "user_id", name="uq_challenge_user"),)


class Tip(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    level_min = db.Column(db.Integer, nullable=False, default=1)
    level_max = db.Column(db.Integer, nullable=False, default=5)
    language = db.Column(db.String(8), nullable=False, default="en")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
