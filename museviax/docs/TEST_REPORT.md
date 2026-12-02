# Test report

Environment used: Linux sandbox, Python 3.12, Node 22, **PostgreSQL 16.2** (real server), headless **Chromium** driven by Playwright. **Not tested on Windows or on real phones.**

## Automated API tests (`backend/tests`, 8 tests): PASS on SQLite and on PostgreSQL
- health + database connection
- registration (duplicate email 409, weak password 422), login (wrong password / unknown email 401), token auth, unique store slug
- product create / validation (negative price, bad category, duplicate sizes) / edit with size + stock changes / delete
- image upload (valid, text-file-as-image rejected, 9 MB rejected with 413), colour auto-detected from product photo
- **store isolation**: second owner gets 404 on read/edit/delete/upload of the first owner's product and sees an empty list
- search + category + status filters
- sample-data seeding is idempotent and flagged `is_sample`
- outfit analysis returns deterministic score, score breakdown sums to the score, honest "categories not detected" warning, recommendations only from in-stock/available products of the chosen store (sold-out and hidden sample products never appear, sample products never leak into another store)
- honest errors: not an image, blank image, too-small image, unknown store, oversize upload, missing fields
- customer photo stored **only** with consent; only the owning store can fetch it; `/uploads/customer/` is never public
- recommendation tap tracking (one per recommendation, wrong session rejected) feeding the dashboard statistics and activity
- login rate limiting returns 429

## Browser end-to-end (34 checks): PASS at 1366x850 and 390x844 (mobile emulation)
Landing → stylist → choose store → upload → remove → replace → analyse → results (score, colours, products, sample badges) → tap "I'm interested" → reload results → camera dialog → owner bad login error → owner login → dashboard → product search → add product with photo and sizes → edit → delete → customer activity → register a new store (starts empty). No horizontal scrolling on landing, results or dashboard at 390 px. Screenshots were reviewed by the author; two defects found this way (invisible chart bars, developer jargon in a customer warning) were fixed.

## AI engine
- Synthetic outfit (navy + beige blocks): correct colours (Navy 52% / Beige 48%).
- A real portrait photograph: face detected, plausible colours for the orange flight suit, honest warning that categories were not detected.
- Real bugs found by testing and fixed: OpenCV 5.x removed face detection (pinned to 4.x); a generic skin filter erased beige clothing (now matched to the wearer's own face tone); a solid-colour product photo was rejected as "blank".

## NOT tested
- `start.bat` and the Windows installation steps (written for Windows, run only as equivalent Linux commands)
- Clothing category detection with the SegFormer model (needs internet access to the model host)
- Live camera capture with a real camera (the permission/error dialog was exercised; capturing a frame was not)
- Real iOS / Android devices, Safari, Firefox
- Load, long-run and penetration testing
