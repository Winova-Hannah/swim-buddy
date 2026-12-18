"""The app's pages: home, profile, buddies, challenge, tips, safety."""
import calendar
from datetime import date, datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_required, logout_user
from sqlalchemy import func, or_

from . import db
from .countries import COUNTRIES, is_valid_country
from .matching import find_buddies, find_travel_buddies
from .models import (
    BUDDY_PREFS, CHALLENGE_GOALS, GENDERS, GOALS, LEVELS, TIME_SLOTS,
    BuddyRequest, Challenge, ChallengeEntry, Swim, Tip, User,
)

bp = Blueprint("main", __name__)


def current_challenge():
    """This month's challenge. Created automatically, so nobody has to set it up."""
    today = date.today()
    ch = (
        db.session.query(Challenge)
        .filter(Challenge.starts_on <= today, Challenge.ends_on >= today)
        .first()
    )
    if ch is None:
        last_day = calendar.monthrange(today.year, today.month)[1]
        ch = Challenge(
            name=f"{today.strftime('%B %Y')} swim challenge",
            starts_on=today.replace(day=1),
            ends_on=today.replace(day=last_day),
        )
        db.session.add(ch)
        db.session.commit()
    return ch


def swims_in(user_id, ch):
    return (
        db.session.query(func.count(Swim.id))
        .filter(Swim.user_id == user_id, Swim.swam_on >= ch.starts_on, Swim.swam_on <= ch.ends_on)
        .scalar()
    )


def buddy_status(me, other):
    req = (
        db.session.query(BuddyRequest)
        .filter(
            or_(
                (BuddyRequest.from_id == me.id) & (BuddyRequest.to_id == other.id),
                (BuddyRequest.from_id == other.id) & (BuddyRequest.to_id == me.id),
            )
        )
        .first()
    )
    return req


@bp.route("/")
def home():
    member_count = db.session.query(func.count(User.id)).scalar()
    country_count = (
        db.session.query(func.count(func.distinct(User.country))).filter(User.country != "").scalar()
    )
    if not current_user.is_authenticated:
        return render_template("landing.html", member_count=member_count, country_count=country_count)

    ch = current_challenge()
    entry = db.session.query(ChallengeEntry).filter_by(challenge_id=ch.id, user_id=current_user.id).first()
    incoming = (
        db.session.query(BuddyRequest).filter_by(to_id=current_user.id, status="pending").all()
    )
    tip = (
        db.session.query(Tip)
        .filter(Tip.level_min <= current_user.level, Tip.level_max >= current_user.level)
        .order_by(func.random())
        .first()
    )
    return render_template(
        "home.html", ch=ch, entry=entry, done=swims_in(current_user.id, ch),
        incoming=incoming, tip=tip, member_count=member_count, country_count=country_count,
    )


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    u = current_user
    if request.method == "POST":
        f = request.form
        errors = []
        name = f.get("name", "").strip()
        city = f.get("city", "").strip()
        country = f.get("country", "")
        try:
            level = int(f.get("level", "0"))
        except ValueError:
            level = 0
        free_times = [t for t in f.getlist("free_times") if t in TIME_SLOTS]

        if not name:
            errors.append(_("Please enter your name."))
        if not city:
            errors.append(_("Please enter your city."))
        if not is_valid_country(country):
            errors.append(_("Please choose your country."))
        if level not in LEVELS:
            errors.append(_("Please choose your swimming level."))
        if not free_times:
            errors.append(_("Choose at least one time you can swim."))

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            u.name = name[:80]
            u.city = city[:120]
            u.country = country
            u.level = level
            u.free_times = free_times
            u.goal = f.get("goal") if f.get("goal") in GOALS else "fitness"
            u.gender = f.get("gender") if f.get("gender") in GENDERS else ""
            u.buddy_pref = f.get("buddy_pref") if f.get("buddy_pref") in BUDDY_PREFS else "any"
            u.bio = f.get("bio", "").strip()[:280]
            u.contact = f.get("contact", "").strip()[:120]
            db.session.commit()
            flash(_("Profile saved."), "ok")
            return redirect(url_for("main.buddies"))
    return render_template(
        "profile.html", countries=COUNTRIES, levels=LEVELS, slots=TIME_SLOTS,
        goals=GOALS, genders=GENDERS, prefs=BUDDY_PREFS,
    )


@bp.route("/buddies")
@login_required
def buddies():
    if not current_user.profile_complete:
        flash(_("Finish your profile first, so we know where and when you swim."), "error")
        return redirect(url_for("main.profile"))

    mode = request.args.get("mode", "local")
    if mode not in ("local", "global", "travel"):
        mode = "local"
    others = db.session.query(User).filter(User.id != current_user.id).all()

    travel_city = request.args.get("city", "").strip()
    travel_country = request.args.get("country", "")
    if mode == "travel":
        results = (
            find_travel_buddies(current_user, others, travel_city, travel_country)
            if travel_city and is_valid_country(travel_country) else []
        )
    else:
        results = find_buddies(current_user, others, mode)

    statuses = {o.id: buddy_status(current_user, o) for o in results}
    return render_template(
        "buddies.html", mode=mode, results=results, statuses=statuses, levels=LEVELS,
        slots=TIME_SLOTS, goals=GOALS, countries=COUNTRIES,
        travel_city=travel_city, travel_country=travel_country,
    )


@bp.route("/buddies/request/<int:user_id>", methods=["POST"])
@login_required
def request_buddy(user_id):
    other = db.session.get(User, user_id)
    if other is None or other.id == current_user.id:
        abort(404)
    if buddy_status(current_user, other) is None:
        mode = request.form.get("mode", "local")
        db.session.add(BuddyRequest(from_id=current_user.id, to_id=other.id,
                                    mode=mode if mode in ("local", "global", "travel") else "local"))
        db.session.commit()
        flash(_("Request sent to %(name)s.", name=other.name), "ok")
    return redirect(request.referrer or url_for("main.buddies"))


@bp.route("/buddies/respond/<int:req_id>", methods=["POST"])
@login_required
def respond(req_id):
    req = db.session.get(BuddyRequest, req_id)
    if req is None or req.to_id != current_user.id or req.status != "pending":
        abort(404)
    req.status = "accepted" if request.form.get("answer") == "yes" else "declined"
    db.session.commit()
    if req.status == "accepted":
        flash(_("You're now buddies with %(name)s. Their contact is on My buddies.", name=req.sender.name), "ok")
    return redirect(url_for("main.my_buddies"))


@bp.route("/my-buddies")
@login_required
def my_buddies():
    accepted = (
        db.session.query(BuddyRequest)
        .filter(BuddyRequest.status == "accepted",
                or_(BuddyRequest.from_id == current_user.id, BuddyRequest.to_id == current_user.id))
        .all()
    )
    pals = [r.receiver if r.from_id == current_user.id else r.sender for r in accepted]
    incoming = db.session.query(BuddyRequest).filter_by(to_id=current_user.id, status="pending").all()
    sent = db.session.query(BuddyRequest).filter_by(from_id=current_user.id, status="pending").all()
    return render_template("my_buddies.html", pals=pals, incoming=incoming, sent=sent, levels=LEVELS)


@bp.route("/challenge", methods=["GET", "POST"])
@login_required
def challenge():
    ch = current_challenge()
    entry = db.session.query(ChallengeEntry).filter_by(challenge_id=ch.id, user_id=current_user.id).first()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "join" and entry is None:
            try:
                goal = int(request.form.get("goal", "4"))
            except ValueError:
                goal = 4
            entry = ChallengeEntry(challenge_id=ch.id, user_id=current_user.id,
                                   goal_swims=goal if goal in CHALLENGE_GOALS else 4)
            db.session.add(entry)
            db.session.commit()
            flash(_("You're in! Log every swim here."), "ok")
        elif action == "log":
            try:
                swam_on = datetime.strptime(request.form.get("swam_on", ""), "%Y-%m-%d").date()
            except ValueError:
                swam_on = date.today()
            if swam_on > date.today():
                flash(_("That date is in the future."), "error")
            else:
                def as_int(key, top):
                    try:
                        v = int(request.form.get(key) or 0)
                        return v if 0 < v <= top else None
                    except ValueError:
                        return None
                db.session.add(Swim(user_id=current_user.id, swam_on=swam_on,
                                    distance_m=as_int("distance_m", 50000), minutes=as_int("minutes", 1440)))
                db.session.commit()
                flash(_("Swim logged. Nice work!"), "ok")
        return redirect(url_for("main.challenge"))

    # Leaderboard: total swims per country this month, among challenge members.
    board = (
        db.session.query(User.country, func.count(Swim.id), func.count(func.distinct(User.id)))
        .join(ChallengeEntry, ChallengeEntry.user_id == User.id)
        .join(Swim, Swim.user_id == User.id)
        .filter(ChallengeEntry.challenge_id == ch.id,
                Swim.swam_on >= ch.starts_on, Swim.swam_on <= ch.ends_on, User.country != "")
        .group_by(User.country)
        .order_by(func.count(Swim.id).desc())
        .limit(10)
        .all()
    )
    recent = (
        db.session.query(Swim).filter_by(user_id=current_user.id)
        .order_by(Swim.swam_on.desc(), Swim.id.desc()).limit(5).all()
    )
    return render_template(
        "challenge.html", ch=ch, entry=entry, done=swims_in(current_user.id, ch),
        goals=CHALLENGE_GOALS, board=board, recent=recent, today=date.today().isoformat(),
    )


@bp.route("/tips")
def tips():
    q = db.session.query(Tip)
    level = None
    if current_user.is_authenticated:
        level = current_user.level
        q = q.filter(Tip.level_min <= level, Tip.level_max >= level)
    return render_template("tips.html", tips=q.order_by(Tip.id).all(), level=level, levels=LEVELS)


@bp.route("/safety")
def safety():
    return render_template("safety.html")


@bp.route("/account/delete", methods=["POST"])
@login_required
def delete_account():
    uid = current_user.id
    db.session.query(BuddyRequest).filter(or_(BuddyRequest.from_id == uid, BuddyRequest.to_id == uid)).delete()
    db.session.query(ChallengeEntry).filter_by(user_id=uid).delete()
    user = db.session.get(User, uid)
    logout_user()
    db.session.delete(user)
    db.session.commit()
    flash(_("Your account and data have been deleted."), "ok")
    return redirect(url_for("main.home"))
