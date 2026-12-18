"""Commands you run once, from the terminal or the host's start command.

  flask seed-tips      adds the starter tips (safe to run again)
  flask seed-demo      adds pretend swimmers so you can try matching (local only!)
"""
import click

from . import db
from .models import Tip, User

STARTER_TIPS = [
    ("Breathe out underwater",
     "Out of breath after one lap? Hum gently while your face is in the water so the air leaves slowly, "
     "then take a quick breath in when you turn your head.", 1, 3),
    ("Goggles that don't leak",
     "Press your goggles onto your eyes without the strap. If they stay on for a second by suction, they fit. "
     "If not, try another size.", 1, 5),
    ("Start with the wall",
     "New to the deep end? Practise floating and kicking while holding the wall in the shallow end first.", 1, 2),
    ("Kick from the hips",
     "Most of your kick should come from your hips, not your knees. Keep legs fairly straight and ankles loose.", 2, 4),
    ("Count your strokes",
     "Count strokes per length. Trying to take one fewer each time makes your stroke longer and smoother.", 3, 5),
    ("Bilateral breathing",
     "Breathing every 3 strokes, alternating sides, builds a more even stroke and helps you swim straight.", 3, 5),
    ("Rest is training too",
     "Short rests between lengths are normal. Try 4 lengths with 20 seconds rest rather than forcing 8 in a row.", 1, 4),
    ("Never swim alone where there's no lifeguard",
     "Choose pools with a trained lifeguard on duty, especially when trying something new.", 1, 5),
]

DEMO_SWIMMERS = [
    ("Aisha", "Chennai", "IN", 2, ["we_morning"], "social"),
    ("Karthik", "Chennai", "IN", 3, ["we_morning", "wd_evening"], "fitness"),
    ("Mei Lin", "Kuala Lumpur", "MY", 2, ["wd_morning"], "fitness"),
    ("Lucia", "Madrid", "ES", 3, ["we_evening"], "fitness"),
    ("Tom", "London", "GB", 4, ["wd_morning"], "distance"),
    ("Yuki", "Tokyo", "JP", 2, ["we_morning"], "social"),
]


def register_commands(app):
    @app.cli.command("seed-tips")
    def seed_tips():
        added = 0
        for title, body, lo, hi in STARTER_TIPS:
            if not db.session.query(Tip).filter_by(title=title).first():
                db.session.add(Tip(title=title, body=body, level_min=lo, level_max=hi))
                added += 1
        db.session.commit()
        click.echo(f"Added {added} tips.")

    @app.cli.command("seed-demo")
    def seed_demo():
        for name, city, country, level, times, goal in DEMO_SWIMMERS:
            email = f"{name.lower().replace(' ', '')}@demo.local"
            if db.session.query(User).filter_by(email=email).first():
                continue
            u = User(name=name, email=email, city=city, country=country, level=level,
                     free_times=times, goal=goal, contact=f"@{name.lower().replace(' ', '')}_swims",
                     bio="Demo swimmer")
            u.set_password("demo-password")
            db.session.add(u)
        db.session.commit()
        click.echo("Demo swimmers added. Their password is demo-password.")
