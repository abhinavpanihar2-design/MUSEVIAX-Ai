# Museviax: AI fashion styling for retail stores

A customer photographs their outfit in a store. Museviax reads the colours, scores how well they coordinate (out of 100, with every rule shown), estimates the style, and recommends **real, in-stock products from that store**. Store owners manage their own inventory in a private dashboard and see what customers style and tap.

- **Frontend:** React + Vite + Tailwind CSS
- **Backend:** Python + FastAPI + SQLAlchemy
- **Database:** PostgreSQL
- **AI engine:** OpenCV colour analysis + rule-based styling engine, with a pluggable clothing-detection model (optional)

> Read **[Known limitations](#known-limitations)** before demoing. In particular, *clothing category detection is off until you install the optional model*, and Museviax says so on screen instead of guessing.

---

## 1. Software to install (Windows)

| Software | Version | Where |
|---|---|---|
| Python | 3.11 or 3.12, 64-bit | https://www.python.org/downloads/ (tick **Add python.exe to PATH**) |
| Node.js | LTS (20 or 22) | https://nodejs.org/ |
| PostgreSQL | 15 or 16 | https://www.postgresql.org/download/windows/ |
| VS Code | any | https://code.visualstudio.com/ |

When installing **PostgreSQL**, you are asked to choose a password for the `postgres` user. **Remember it**: you need it in step 4. Keep the default port `5432`. You do not need to create a database by hand.

## 2. Extract and open the project

1. Right-click `MUSEVIAX-COMPLETE.zip` → **Extract All…** (for example into `C:\Projects\museviax`). Avoid very long paths.
2. Open VS Code → **File → Open Folder…** → choose the extracted `museviax` folder.
3. Open the terminal in VS Code: **Terminal → New Terminal**.

## 3. The quick way: `start.bat`

In the VS Code terminal (or by double-clicking the file in Explorer):

```powershell
.\start.bat
```

The first run will:
1. create a `.env` file with a random secret key and open it in Notepad,
2. create a Python virtual environment and install packages (a few minutes),
3. run `npm install` for the frontend,
4. create the `museviax` database, tables and **sample data**,
5. open two server windows and your browser at **http://localhost:5173**.

### In Notepad (first run only)
Find this line and replace `YOUR_PASSWORD` with your PostgreSQL password, then save and close Notepad:

```
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/museviax
```

## 4. The manual way (if you prefer, or `start.bat` fails)

Open **two** terminals in VS Code.

**Terminal 1: backend**
```powershell
py -3 scripts\make_env.py          # creates .env (edit DATABASE_URL password!)
py -3 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python database\setup_db.py        # creates DB + tables + sample data
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

**Terminal 2: frontend**
```powershell
cd frontend
npm install
npm run dev
```

## 5. URLs

| What | URL |
|---|---|
| Customer app | http://localhost:5173 |
| Store owner login | http://localhost:5173/owner/login |
| Backend health check | http://localhost:8000/api/health |
| Interactive API docs | http://localhost:8000/docs |

### Try it with the sample data
- Customer: click **Discover your style**, choose *Museviax Sample Store (SAMPLE DATA)*, upload a photo of a person in an outfit.
- Store owner: sign in with `demo@example.com` / `DemoPass123` (sample account, created only when `SEED_SAMPLE_DATA=true`).
- Real use: click **Create an account** on the owner login page to register your own store. A new store starts **empty** and never shows sample products. Sample items are always flagged with a yellow **Sample** badge.

Each store has its own customer link, shown on the dashboard Overview (`/stylist?store=your-store-slug`). Print it as a QR code for the shop floor.

### Testing on your phone (same Wi-Fi)
Use `npm run dev -- --host`, then open `http://<your-PC-IP>:5173` on the phone. Browsers only allow the live camera on `https` or `localhost`, so on the phone tap **Upload a photo**: it offers "Take photo" using the phone camera. You may need to allow Node.js through Windows Firewall. For the owner dashboard link, replace `localhost` with the PC address.

## 6. Configuration (`.env`)

| Variable | Meaning |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `SECRET_KEY` | Signs login tokens (auto-generated). Keep it private |
| `MAX_UPLOAD_MB` | Largest accepted photo (default 8) |
| `AI_DETECTOR` | `auto` / `none` / `segformer`. See `docs/AI_ENGINE.md` |
| `SEED_SAMPLE_DATA` | `true` loads the labelled sample store; set `false` for a clean database |

No external API keys are required. There is no cloud AI dependency; nothing is "pretend connected".

## 7. Run the tests

```powershell
backend\.venv\Scripts\Activate.ps1
cd backend
python -m pytest tests -q
```
Tests use a temporary SQLite database by default. To test against PostgreSQL set `DATABASE_URL` to an **empty, throwaway** database first. The tests drop and recreate its tables.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `python` / `py` is not recognised | Reinstall Python and tick **Add python.exe to PATH**, then reopen VS Code |
| PowerShell: *running scripts is disabled* | Run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. Or use `cmd` instead of PowerShell |
| `npm` blocked in PowerShell | Same fix as above, or run `npm.cmd install` / `npm.cmd run dev` |
| `password authentication failed for user "postgres"` | The password in `DATABASE_URL` is wrong. Fix `.env` |
| `connection refused` on port 5432 | PostgreSQL is not running: Windows **Services → postgresql-x64-16 → Start** |
| Password contains `@ : / # ?` | URL-encode it in `DATABASE_URL` (`@` → `%40`, `#` → `%23`) |
| `SECRET_KEY is missing or too weak` | Delete `.env` and run `start.bat` again, or put a 32+ character random value in `SECRET_KEY` |
| `pip install` fails building a package | Use 64-bit Python 3.11/3.12 (not 3.13+/32-bit) and rerun |
| Port 8000 / 5173 already in use | Close old server windows, or restart the PC |
| "Cannot reach the Museviax server" on the page | Backend window is not running or crashed; read its error. Check http://localhost:8000/api/health |
| Camera button says it can't open the camera | Allow camera permission in the browser, use `localhost` (not an IP), or use **Upload a photo** |
| "Clothing categories … not detected" | Expected until you install the optional model (`docs/AI_ENGINE.md`) |
| Fonts look plain | The page loads Syne / Hanken Grotesk from Google Fonts; it needs internet, otherwise falls back to system fonts |
| Want to start over | Delete the database in pgAdmin (or `DROP DATABASE museviax;`), then rerun `python database\setup_db.py` |

## 9. Project structure

```
museviax/
├─ frontend/        React + Vite + Tailwind app (customer + owner dashboard)
├─ backend/         FastAPI app (app/), automated tests (tests/)
├─ ai-engine/       museviax_ai: validation, colours, scoring, style, detectors, recommender
├─ database/        setup_db.py (auto-setup), seed_sample_data.py, schema.sql (reference)
├─ uploads/         products/ (public product photos), customer/ (only with consent, never served publicly)
├─ docs/            API.md, SCORING.md, AI_ENGINE.md, TEST_REPORT.md
├─ scripts/         make_env.py
├─ .env.example · requirements.txt · start.bat · README.md
```

## 10. Security and privacy summary

- Passwords hashed with bcrypt; login tokens are signed JWTs (12 h); constant-time-ish login for unknown emails.
- Every store-owner endpoint derives the store from the signed-in user, never from a client-sent id, so one store cannot read or change another's products, stats or photos (covered by automated tests; another store's product returns 404).
- Uploads: real format checked by decoding (not by extension), 8 MB limit, 40-megapixel guard, re-encoded to JPEG (strips metadata), random file names.
- Customer photos are analysed in memory and **discarded**. They are saved only if the customer ticks the consent box, in `uploads/customer/`, and only the owning store can view them via an authenticated endpoint.
- Rate limiting on login/register/analyse. Secrets live only in `.env` (git-ignored).

## Known limitations

Please read these honestly before relying on the app:

1. **Clothing category detection is optional and untested by the author.** It needs `torch` + `transformers` and a ~100 MB model download (`docs/AI_ENGINE.md`). The code path is written against the model's published label set but could not be run in the build environment (no access to the model host). Without it the app runs colour-only and says "not detected". It never invents categories.
2. **Colour-only mode is heuristic.** It estimates the body area from a detected face (or the photo centre), removes background with GrabCut and the wearer's own skin tone, then clusters colours. Busy backgrounds, strong shadows, coloured lighting or skin-toned clothing can skew results. Frontal faces only.
3. **Style and scores are rule-based opinions on colour**, not fashion-expert judgement; they do not assess fit, fabric, silhouette, occasion or trends. No body measurements or fit are claimed.
4. **Recommendations are colour/category heuristics** over your inventory. Product colour is the owner-set colour (or auto-detected from the first photo, which can be wrong on busy images: owners can override it).
5. **No Alembic migrations.** `setup_db.py` creates missing tables. Changing the schema later would need manual SQL or adopting Alembic.
6. Rate limiting is in-memory (single process). Login token is stored in browser `localStorage`. Saved customer photos have no automatic expiry.
7. `start.bat` was written for Windows but **could not be run on Windows** by the author; the same steps were verified on Linux (see `docs/TEST_REPORT.md`).
8. Designed for local/demo use. Before real deployment: HTTPS, a real reverse proxy, production DB backups, a retention policy for consented photos, and a privacy notice.
