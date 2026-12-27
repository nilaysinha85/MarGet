# Marget

A simple marketplace for sharing **services** and **study resources**. Marget lets people publish listings, discover what others offer, and contact sellers through a private, listing-based conversation.

> Built with Django, Python, and SQLite. This repository is a personal project and is currently set up for local development.

## Contents

- [What you can do](#what-you-can-do)
- [How conversations work](#how-conversations-work)
- [Technology](#technology)
- [Run locally](#run-locally)
- [Using the app](#using-the-app)
- [Project structure](#project-structure)
- [Useful development commands](#useful-development-commands)
- [Configuration and deployment notes](#configuration-and-deployment-notes)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## What you can do

- Create an account, sign in, and sign out.
- Publish a service or study resource listing with a description, category, price, and optional image.
- Edit or delete your own listings.
- Browse active listings and search by title, description, category, or seller name.
- Filter listings by type and category.
- Contact a seller and continue the discussion in a conversation thread.
- View seller inquiries in an inbox and see unread message indicators.
- Use Django's built-in admin site to manage listings and inquiries.

## How conversations work

A signed-in user can contact the seller from a listing page. Marget creates an inquiry connecting the buyer and listing. Follow-up messages stay in the same conversation, which is available to both the buyer and the seller. Sellers can review inquiries in their inbox, and both participants can open their conversations and reply.

## Technology

- **Backend:** Python and Django 6.1.2
- **Database:** SQLite for local development
- **Image uploads:** Pillow 13.0.0
- **Frontend:** Django templates, CSS, and JavaScript

Python 3.12 or newer is recommended for Django 6.1. The project was developed using Python 3.13. Git is needed to clone the repository.

## Run locally

### 1. Install Python and Git

Install Python 3.12+ and Git. On Windows, make sure the Python launcher (`py`) or `python` command is available from PowerShell. On macOS or Linux, use the Python 3 command available on your system.

### 2. Clone the GitHub repository

Replace the example account with the GitHub username or organization that hosts this repository. If you have the repository's HTTPS or SSH clone URL, you can use that directly.

```bash
git clone https://github.com/<your-github-username>/marget.git
cd marget
```

For a private repository, configure GitHub authentication before cloning.

### 3. Create a virtual environment

A virtual environment keeps this project's Python packages separate from other projects.

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation scripts, activate from Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

**macOS or Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

When the environment is active, your terminal prompt usually shows `(.venv)`.

### 4. Install the project dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
Create a .env file next to manage.py containing SECRET_KEY=your-own-random-key.

### 5. Create the database tables

From the directory containing `manage.py`, run:

```bash
python manage.py migrate
```

This applies Django's built-in migrations and the app migrations in `core/migrations/`. SQLite is used, so no separate database server is needed.

### 6. (Optional) Create an administrator account

```bash
python manage.py createsuperuser
```

Follow the prompts. Once the server is running, sign in at [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/).

### 7. Start the development server

```bash
python manage.py runserver
```

Visit [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser. Stop the server with `Ctrl+C` in the terminal.

### 8. Sign up and explore

Register an account from the site, create a listing, and browse the home page. To try messaging, sign in with a second account in another browser or private window and contact the listing's seller.

## Using the app

1. **Create an account:** register with a username, email address, and password.
2. **Publish a listing:** choose whether it is a service or study resource, then add a title, description, category, price, and optional image.
3. **Find something:** search listings or narrow them by listing type and category.
4. **Contact a seller:** open a listing and send a message. You need to be signed in, and sellers cannot contact themselves about their own listing.
5. **Continue the conversation:** use the inbox or sent inquiries/conversations area to read and reply to messages.
6. **Manage your posts:** open your listings to edit or remove listings you created.

## Project structure

```text
marget/
├── config/                  # Django settings, root URLs, ASGI and WSGI entry points
├── core/
│   ├── migrations/          # Database schema migrations
│   ├── admin.py             # Django admin registrations
│   ├── models.py            # Listings, inquiries, and messages
│   ├── urls.py              # Marketplace routes
│   └── views.py             # Application request handling
├── media/listings/          # Listing image uploads in local development
├── static/core/             # Stylesheet and theme toggle JavaScript
├── templates/core/          # Pages rendered by Django templates
├── manage.py                # Django management command entry point
└── db.sqlite3               # Local SQLite database (created on setup)
```

## Useful development commands

Run these from the project root with the virtual environment activated:

```bash
# Check Django configuration for common issues
python manage.py check

# Apply migrations after updating the project
python manage.py migrate

# Run the project's Django tests
python manage.py test

# Open an interactive Django shell
python manage.py shell

# Collect static files for a deployment setup
python manage.py collectstatic
```

## Configuration and deployment notes

The checked-in settings in `config/settings.py` are intended for development: they use SQLite, enable debug mode, and contain a development secret key. Uploaded images are stored under `media/` and are served by Django while debug mode is enabled.

Before deploying to a public server, configure the application for production. At a minimum, use a secret key supplied through an environment variable, turn off debug mode, set `ALLOWED_HOSTS`, configure HTTPS and secure cookie settings, choose an appropriate production database, and arrange hosting and backups for static and uploaded media files. Do not reuse the development secret key in a public deployment.

## Troubleshooting

- **`py` or `python` is not recognized:** install Python and make sure its launcher or executable is on `PATH`. On macOS or Linux, try `python3` when creating the environment.
- **`No module named django` or `No module named PIL`:** activate `.venv` and install the dependencies from step 4.
- **PowerShell refuses to activate the environment:** use Command Prompt's activation command above, or open a PowerShell session where local scripts are permitted by your system policy.
- **Database or missing-table error:** run `python manage.py migrate` from the directory containing `manage.py`.
- **Uploaded images are not visible:** confirm Pillow is installed and check that the image is under the project's `media/` directory. Django serves media files this way only in development with debug mode enabled.
- **Port 8000 is already in use:** run `python manage.py runserver 8001` and visit `http://127.0.0.1:8001/`.

## License

No license file is currently included in this repository. Until a license is added, reuse and redistribution are not explicitly granted. Add a `LICENSE` file if you decide to publish the project under a particular license.
