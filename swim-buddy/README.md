# Swim Buddy

A web app that connects swimmers around the world. It works on phones and computers, in any country.

- **Near me:** find swimmers in your city at a similar level who are free at the same times.
- **Around the world:** find swimmers anywhere with the same goal.
- **I'm travelling:** see who swims in a city you're visiting.
- **Buddy requests:** contact details are shared only after both people say yes.
- **Monthly challenge:** a new challenge starts automatically each month, with goals of 4, 8 or 12 swims and a leaderboard by country.
- **Tips:** matched to each swimmer's level.
- **Safety and privacy:** adults only, safety rules page, delete-my-account button.

---

## Rework map: what's finished and what isn't

### Built to last. You won't need to redo these.

| Part | Why it won't need rework |
|---|---|
| Database design | Changes are applied with **migrations**, so members' data is kept when the app grows. You never start over. |
| Countries | Stored as world-standard 2-letter codes (IN, MY, ES), which work with any language, map or flag. |
| Times | Stored in UTC, the single world clock, so time zones work everywhere. |
| Settings | Read from the host's settings (environment variables), so moving from laptop to live server needs no code changes. |
| Database type | Uses a simple file on your laptop and PostgreSQL when live. The switch is automatic. |
| Matching rules | Kept in one file (`app/matching.py`). You can make matching smarter later, for example with AI, without touching any page. |
| Languages | Every piece of text is ready for translation. Adding Tamil, French or Spanish means adding translation files, not changing pages. |
| Security basics | Passwords are scrambled (hashed), forms are protected against a common attack (CSRF), and cookies are secure when live. |
| Tests | 13 automatic checks confirm matching, sign-up, buddy requests, the challenge and account deletion work. |

### Easy to change any time, with no coding skill needed

| What | Where |
|---|---|
| App name | `APP_NAME` setting on the host, or `app/config.py` |
| Colours | The first lines of `app/static/style.css` |
| Challenge goals (4, 8, 12 swims) | `CHALLENGE_GOALS` in `app/models.py` |
| Starter tips | `STARTER_TIPS` in `app/seed.py` |

### Will grow. These are additions, not rework.

- Smarter matching, such as AI ranking: edit only `app/matching.py`.
- New languages: add translation files.
- New features, such as swim spots or events: new pages added beside the existing ones.
- A phone app later: add an "API" layer next to the current code. The database and matching logic are reused.

### Not built yet. Add these before a big public launch.

These are honest gaps, not bugs:

1. **Email verification and "forgot password".** These need an email-sending service.
2. **Report and block buttons, plus an admin page** for removing problem users.
3. **Privacy policy and terms.** Get proper legal advice, especially for users in Europe (GDPR) and India (DPDP Act).
4. **Spam protection** on sign-up, such as rate limiting or a CAPTCHA.
5. **Database backups.** Turn these on in your host's settings.
6. **Never run `flask seed-demo` on the live site.** It adds pretend swimmers for testing only.

---

## Put it on GitHub (no coding)

1. Unzip `swim-buddy.zip` on your computer.
2. On github.com, open your `swim-buddy` repository and click **Add file → Upload files**.
3. Open the unzipped folder, select **everything inside it**, and drag it onto the page.
   Hidden files that start with a dot (`.gitignore`, `.env.example`) may not show. On Mac, press Cmd + Shift + . in Finder to show them. On Windows, tick **View → Hidden items**.
4. Write a short message, such as `Add Swim Buddy app`, and click **Commit changes**.

## Put it live on the internet (no coding)

`render.yaml` tells the hosting service Render how to set everything up.

1. Sign up at render.com with your GitHub account.
2. Click **New → Blueprint** and pick your `swim-buddy` repository.
3. Check the plan and price Render shows for the web service and the database, then click **Apply**.
4. Wait a few minutes. Render gives you a link such as `swim-buddy.onrender.com`. That's your live app.

Every time you change a file on GitHub, Render updates the live app automatically.

## Run it on your own laptop (optional)

```
python -m venv .venv
.venv\Scripts\activate        (Windows)   or   source .venv/bin/activate   (Mac)
pip install -r requirements.txt
copy .env.example .env        (Windows)   or   cp .env.example .env        (Mac)
flask db upgrade
flask seed-tips
flask seed-demo               (pretend swimmers, laptop only)
flask run
```

Then open http://127.0.0.1:5000. Run the checks with `pytest`.

## What each file does

```
app/
  __init__.py     plugs all the parts together
  config.py       settings (name, database, security)
  models.py       the database tables
  matching.py     the buddy-matching rules
  auth.py         sign up, log in, log out
  main.py         all other pages
  seed.py         starter tips and demo swimmers
  countries.py    world country list
  templates/      the HTML pages users see
  static/         style.css (colours and layout)
migrations/       database history (don't edit by hand)
tests/            automatic checks
render.yaml       live-hosting setup
requirements.txt  Python packages the app needs
wsgi.py           starts the app
```

## When you want to change the database (later)

After editing `app/models.py`, run:

```
flask db migrate -m "describe the change"
flask db upgrade
```

This updates the database while keeping existing members' data. The live site applies it automatically on the next deploy.
