# Library Management System (Django)

A full-featured library management system built with Django.

## Features
- **Book & Member management** — full CRUD via web UI and Django admin
- **Issue / Return books** — issuing reduces available copies, returning restores them
- **Automatic fine calculation** — ₹5/day after a 14-day loan period, capped at ₹500 per book
- **Admin dashboard** — total books/members, active & overdue loans, fines collected/pending, most-issued books, recent activity
- **Django admin** — customized with badges, bulk "mark as returned" and "mark fine paid" actions
- **Search & filters** — search books by title/author/ISBN, filter transactions by status

## Requirements
- Python 3.10+
- pip

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. (Optional) Load demo data — creates 8 books, 4 members, sample transactions,
#    and a superuser (username: admin, password: admin123)
python manage.py seed_data

# 5. Or create your own superuser
python manage.py createsuperuser

# 6. Run the development server
python manage.py runserver
```

Visit:
- `http://127.0.0.1:8000/` — main site (home, books, members, issue/return, transactions)
- `http://127.0.0.1:8000/dashboard/` — admin dashboard (requires staff login)
- `http://127.0.0.1:8000/admin/` — Django admin panel

## Project structure

```
librarysystem/       Django project settings & root URLs
library/              Main app
  models.py            Category, Book, Member, Transaction (+ fine logic)
  views.py             Home, CRUD, issue/return, dashboard
  forms.py             ModelForms + issue/return forms
  admin.py             Customized admin with badges & bulk actions
  urls.py              App routes
  templates/library/   Bootstrap 5 templates
  management/commands/seed_data.py   Demo data seeder
```

## Fine rules
- Loan period: 14 days from issue date
- Fine: ₹5 per day overdue
- Cap: ₹500 per transaction
- Configurable in `library/models.py` (`LOAN_PERIOD_DAYS`, `FINE_PER_DAY`, `MAX_FINE_CAP`)

## Notes
- SQLite is used by default (`db.sqlite3` is created on first `migrate`); swap the `DATABASES` setting in `librarysystem/settings.py` for Postgres/MySQL in production.
- `DEBUG = True` and `SECRET_KEY` in `settings.py` are for local development only — change both before deploying.
