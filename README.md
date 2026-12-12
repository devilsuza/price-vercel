# Store Price Portal

## Deploy on Render

1. Push this repository to GitHub and create a new **Blueprint** in Render using
   the repository. Render reads `render.yaml` to configure the web service.
2. Create a Supabase project. In **Connect**, choose the **Session pooler**
   connection method and copy its connection string. Render runs a persistent
   web service, so use Supabase's session pooler for IPv4 connectivity; do not
   use the transaction pooler intended for serverless functions.
3. In the Render Blueprint prompt or web service **Environment**, set
   `DATABASE_URL` to the Supabase connection string. Keep it private and
   preserve any SSL query parameter supplied by Supabase. SQLite is
   intentionally rejected on hosted services because their local filesystem
   is not persistent.
4. Set private `MANAGER_PASSWORD` and `EMPLOYEE_PASSWORD` environment variables
   in Render before sharing the portal. Add `PRINT_BRIDGE_KEY` if using a print
   bridge; set any other secrets described below in the Render environment, not
   in source control.
5. Deploy and visit `/api/health`. A successful response should report
   `"platform": "render"`, `"database": "postgres"`, and
   `"storage": "external"`.

The Render service uses Python 3.12, installs `requirements.txt`, and runs the
Flask app with Gunicorn. Supabase usage may incur charges; select a plan that
fits your needs.

## Vercel deployment

Vercel automatically detects the Flask instance named `app` in the repository-root `app.py`. Do not add a `functions.app.py` pattern to `vercel.json`; `functions` patterns are for file-based Python functions inside `api/`.

1. Upload the contents of this folder to the GitHub repository root.
2. Remove the old `vercel.json` from GitHub if it still exists.
3. Confirm these root files exist:
   - `app.py`
   - `requirements.txt`
   - `pyproject.toml`
4. Vercel Project Settings:
   - Framework Preset: Other
   - Root Directory: `./`
   - Build Command: leave blank
   - Output Directory: leave blank
   - Install Command: leave blank/default
5. Redeploy with **Redeploy without cache**.
6. Test `/api/health` after deployment.

## Persistent database on Vercel (Supabase PostgreSQL)

Local development uses SQLite when `DATABASE_URL` is not set. Vercel requires
Supabase PostgreSQL and will refuse to start if `DATABASE_URL` is missing,
instead of silently saving imported data to disposable function storage.

1. Create a Supabase project and open **Connect** (or **Project Settings →
   Database**).
2. Copy the **Transaction pooler** connection string. Use the pooler rather
   than a direct connection for Vercel serverless functions. Keep the password
   private; do not put the URL in source code.
3. In **Vercel → Project → Settings → Environment Variables**, add
   `DATABASE_URL` with that connection string. Add it to every environment
   where the app should use PostgreSQL (Production, Preview, and/or Development).
   The URL should include SSL settings if Supabase's connection screen specifies
   them.
4. Redeploy. On startup, the app creates or updates its `products`,
   `ean_aliases`, and `print_jobs` tables and seeds the bundled master data.
   Imported products, prices, aliases, and print jobs are then saved in
   Supabase and survive Vercel cold starts and redeployments.
5. Visit `/api/health`; it should return HTTP 200 with `"database": "postgres"`
   and `"storage": "external"`. A missing or unreachable database returns an
   error instead of reporting healthy temporary storage.

When `DATABASE_URL` is set but the database connection fails, the app reports
the error rather than silently switching to temporary SQLite.

### Moving existing price data

The bundled master catalog is seeded automatically, but existing price updates
from an old SQLite database are not transferred automatically. Export those
products to Excel or CSV with columns for the article/barcode, name, EAN aliases
(if available), and prices. In the deployed portal, use the Excel import flow
in **master** mode to merge the exported catalog without clearing blank fields.
Keep a backup and verify a few articles and aliases after importing. The old
Vercel `/tmp` database may already have been discarded by a cold start or
redeploy, so export it before changing deployments if it is still available.

Without `DATABASE_URL`, local development continues to use `store_prices.db`.
The original uploaded Excel/CSV file is temporary and is deleted after a
successful import; the records imported from it are persistent in Supabase.

### System stock and manager password

The Manager Panel accepts a daily `.xlsx`, `.xls`, or `.csv` system-stock file
with `ITEM CODE`, `ITEM NAME`, and `CLOSING STOCK` columns (the stock column
also accepts the previous `Sys Qty` header). Each successful upload replaces
the previous system-stock snapshot without changing catalog articles or
prices. **Physical stock only** search returns articles with a
system quantity greater than zero; with the checkbox off, search includes the
full catalog and stock-uploaded articles. The uploaded stock quantity is also
available when the offline catalog has synced.

The manager password is checked by the server before any delete action. Set a
private `MANAGER_PASSWORD` environment variable in Vercel and local
development; if unset, the existing password `2026` remains as a compatibility
default. `EMPLOYEE_PASSWORD` can similarly override the existing employee PIN
`123`. Do not put either password in source code or commit it.

### Employee and developer accounts

Set `DEVELOPER_INITIAL_PASSWORD` as a private Vercel environment variable to
initialize developer ID `NCSA0608`. The requested initial value can be `123`;
the developer must replace it with a password of at least 8 characters at first
login. Because `123` is easy to guess, initialize the account and change that
password before sharing the portal URL with employees; a random bootstrap
password is safer. Once the developer account has been created, remove this
bootstrap environment variable. The stored password is hashed and is not
readable.

The developer role is restricted to employee account creation and password
reset; it cannot open the Manager Panel. Employee IDs can be created in
**Employee Accounts**. Generated/reset temporary passwords are shown only in
that response and must be shared privately. Employees must choose a new
password (at least 8 characters) at first login. Existing employees can migrate
by entering their employee ID and the existing shared `EMPLOYEE_PASSWORD`;
that first use creates an account and immediately requires a password change.
After employees have individual accounts, change `EMPLOYEE_PASSWORD` to a new
random value to retire the shared onboarding PIN. Sign-in requires an internet
connection.

The Manager Panel provides separate deletes for the uploaded catalog, daily
prices, Power SKU list, KVI list, Promotion list, and system stock. Each delete asks for the
manager password. Deleting the catalog restores the bundled master catalog
and clears uploaded prices/categories; deleting prices, a category, or stock
only clears that selected data.

### Print format values

The portal sends `print_format: "THERMAL"` for normal label printing,
`print_format: "NORMAL_QR"` for the Epson bridge's NORMAL_QR layout, and
`print_format: "S3"` for A4(S3) printing when it creates a print job. The local
print bridge receives the same value from `GET /api/print-jobs/next`; configure
the bridge to handle `NORMAL_QR` to print that layout. The API also accepts the
legacy values `normal` and `a4_s3` and stores them as `THERMAL` and `S3`,
respectively.

### Connecting a second printer PC

The print dialog lets you choose **EPSON** (`printer1`) or **HP LaserJet**
(`printer2`). Each PC must run its own local print bridge and have its printer
driver installed. The portal routes each queued job only to the matching
bridge.

EPSON offers `THERMAL` and `S3` for regular articles. Power SKU and KVI articles
can use `NORMAL_QR` or `NORMAL_QR_S3` (QR with the S3 layout). The included
`epson_print_bridge.py` uses the selected job UOM for all formats, printing
it as `KZ/<UOM>` (for example `KZ/CX`, `KZ/EMB`, or `KZ/UN`). Configure
`print_bridge_config.json` beside the script by copying
`print_bridge_config.example.json`, then set `portal_url`, `bridge_key`, and the
Windows `printer_name`. Do not commit the real bridge key. Install the bridge
dependencies on the printer PC with `py -m pip install Pillow pywin32
"qrcode[pil]"`, then start it with `run_epson_bridge.bat`.
For `PC/KGM` (PCE) and `BAG` (BD) price selections, print jobs remove a carton
pack prefix such as `10Px` from the article name while retaining the item size,
for example `ACUCAR BRANCO PATRIOTA 10Px1KG` prints as
`ACUCAR BRANCO PATRIOTA 1KG`.

### Power SKU, KVI, and Promotion articles

Managers can import separate Power SKU, KVI, and Promotion spreadsheets from
**1C. Power SKU / KVI / Promotion Article List Upload**. These files only replace the article category
membership; map the article code and optionally name/EAN. Prices are read from
the existing Daily Price Update values, which are not overwritten or deleted.
Uploading a replacement file removes prior membership in that same category
while preserving the products and prices. The existing Master upload also
accepts an optional article-category column containing `POWER SKU`, `KVI`,
`PROMOTION`, or `NORMAL`. Scanned products show their category in the article
popup. Power SKU/KVI show the four daily prices and can only be queued as
`NORMAL_QR` or `NORMAL_QR_S3` to EPSON; Promotion articles can use HP
Promotion print formats.
The API enforces that special items print the selected current daily price and
rejects other formats. Ordinary items continue to use Normal/S3.
Employees can browse the KVI, Power SKU, and Promotion lists from the scanner
screen. Scanned articles open in a price popup; after a print job is queued,
the popup closes automatically. Selecting an article in a category list also
opens its current daily prices and print action.
The Manager Panel includes a print queue view with pause, resume, and stop
controls for pending, claimed, and paused jobs.
Each category list also has **Bulk Print All**: choose **ALL available prices /
UOM** to queue every non-empty CX, EMB, PC/KGM (UN), and BAG price for every
article, or choose one price type. Set 1–100 copies per label and select
`NORMAL_QR` or `NORMAL_QR_S3`; bulk jobs are routed to EPSON and can be saved
for retry if the device is offline.
Clicking the same category button again closes its list, while normal price search
results appear directly beneath the search box. The category lists are also
available offline after the catalog has synced to the device.

The offline catalog is checked for a revision every minute; unchanged catalogs
return a small response instead of downloading every article and EAN again. The
camera-scanner library is loaded only when the camera button is opened.

Print jobs created while offline are saved in that browser's local IndexedDB
queue and submitted to the portal automatically after internet connectivity
returns. They are not printed while offline; direct printing to a local Epson
bridge requires a separate LAN connection/configuration. A queue badge shows
the number of saved jobs; jobs rejected by the server are marked for review.

HP LaserJet offers `DISCOUNT_A4`,
`NORMAL_A4_LANDSCAPE`, `NORMAL_A4_PORTRAIT`, `PROMOTION_A4`, and
`PROMOTION_A4_S3`. The selected ID is included as `print_format` in the
queued job. The HP bridge must implement the matching layouts; this repository
contains the portal/API, not the local bridge's page-layout or printing code.

1. Keep `PRINT_BRIDGE_KEY` configured in Vercel and configure the same key in
   both bridge installations. Do not share or commit the key publicly.
2. On the existing PC, keep the current bridge setup. If its bridge supports
   `X-Print-Bridge-Id`, set it to `printer1`; requests without this header
   continue to be treated as `printer1`.
3. On the second PC, install/configure the print bridge and its printer driver.
   Point it at the deployed portal's `/api/print-jobs/next` endpoint and set
   `X-Print-Bridge-Id: printer2` on its polling requests. Send
   `X-Print-Bridge-Key: <same configured key>` as before.
4. The bridge must send those same two headers when reporting a job to
   `/api/print-jobs/<job_id>/complete`. Start the bridge and verify the
   HP LaserJet is online before selecting it in the portal.

The bridge program itself is not part of this repository. If the bridge on the
second PC cannot set `X-Print-Bridge-Id` on both polling and completion
requests, it needs a configuration update or a compatible bridge client; merely
installing the existing unmodified bridge on both PCs will not separate their
queues.

For the supplied `hp_laserjet_promotion_bridge.py`, this repository includes
`hp_laserjet_bridge_printer2.py` and `run_hp_laserjet_printer2.bat`. Copy both
beside the original bridge and `hp_laserjet_config.json`, then start the bridge
with `run_hp_laserjet_printer2.bat`. The wrapper adds the `printer2` ID to both
polling and completion requests without changing the existing print layouts.
The supplied bridge currently handles Promotion A4 and Promotion A4 (S3);
other HP formats require print-layout code in the original bridge.
