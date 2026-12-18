import pytest

from app import create_app, db
from app.config import TestConfig
from app.models import BuddyRequest, User


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, name, email):
    return client.post("/register", data={"name": name, "email": email,
                                          "password": "longpassword", "adult": "yes"})


def fill_profile(client, city="Chennai", country="IN", name="X"):
    return client.post("/profile", data={"name": name, "city": city, "country": country, "level": "2",
                                         "free_times": ["we_morning"], "goal": "social",
                                         "buddy_pref": "any", "contact": "@me"})


def logout(client):
    client.post("/logout")


def test_landing_page(client):
    r = client.get("/")
    assert r.status_code == 200 and b"Swimming is better with a buddy" in r.data


def test_register_requires_adult(client):
    r = client.post("/register", data={"name": "A", "email": "a@x.com", "password": "longpassword"})
    assert r.status_code == 400


def test_full_buddy_flow(client, app):
    register(client, "Aisha", "aisha@x.com")
    fill_profile(client, name="Aisha")
    logout(client)
    register(client, "Ravi", "ravi@x.com")
    fill_profile(client, name="Ravi")

    r = client.get("/buddies?mode=local")
    assert b"Say hi" in r.data

    with app.app_context():
        aisha = db.session.query(User).filter_by(email="aisha@x.com").one()
        aisha_id = aisha.id
    client.post(f"/buddies/request/{aisha_id}", data={"mode": "local"})
    logout(client)

    client.post("/login", data={"email": "aisha@x.com", "password": "longpassword"})
    with app.app_context():
        req = db.session.query(BuddyRequest).one()
        req_id = req.id
    client.post(f"/buddies/respond/{req_id}", data={"answer": "yes"})
    r = client.get("/my-buddies")
    assert b"Ravi" in r.data and b"@me" in r.data


def test_contact_hidden_before_accept(client):
    register(client, "Aisha", "aisha@x.com")
    client.post("/profile", data={"name": "Aisha", "city": "Chennai", "country": "IN", "level": "2",
                                  "free_times": ["we_morning"], "goal": "social", "contact": "SECRET123"})
    logout(client)
    register(client, "Ravi", "ravi@x.com")
    fill_profile(client)
    r = client.get("/buddies?mode=local")
    assert b"Aisha" in r.data and b"SECRET123" not in r.data


def test_challenge_join_and_log(client):
    register(client, "Mei", "mei@x.com")
    fill_profile(client, city="Kuala Lumpur", country="MY")
    client.post("/challenge", data={"action": "join", "goal": "4"})
    client.post("/challenge", data={"action": "log", "distance_m": "500"})
    r = client.get("/challenge")
    assert b"1 / 4" in r.data and b"Malaysia" in r.data


def test_delete_account(client, app):
    register(client, "Del", "del@x.com")
    client.post("/account/delete")
    with app.app_context():
        assert db.session.query(User).count() == 0
