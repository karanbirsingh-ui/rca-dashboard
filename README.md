# 🔍 Performance Marketing RCA Dashboard

A drill-down Root Cause Analysis dashboard for performance marketing data.  
Built with Streamlit — deploy for free on Streamlit Community Cloud and share with your team.

## Drill-Down Flow

```
Overall KPIs (Installs, CPI, ARPU, Conversion%, Recovery...)
  └── Platform (Android / iOS)
       └── Media Source (Facebook, Google, Organic...)
            └── Show (First Listening Show Title)
                 └── Show Deep-Dive (trends + media breakdown)
```

---

## 🚀 Deploy in 10 Minutes (Step-by-Step)

### Step 1: Create a GitHub Repo

1. Go to [github.com/new](https://github.com/new)
2. Name it `rca-dashboard` (private is fine)
3. Upload these 3 files into the repo:
   - `app.py`
   - `requirements.txt`
   - `data.csv` ← rename your CSV to `data.csv`

### Step 2: Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with your GitHub account
3. Click **"New app"**
4. Select your `rca-dashboard` repo
5. Set **Main file path** to `app.py`
6. Click **Deploy**

Your dashboard will be live at: `https://your-app-name.streamlit.app`

### Step 3: Share with Your Team

- Send the URL to anyone — no login required (or add auth if needed)
- They see the live dashboard instantly

---

## 🔄 Keep It Updated — Google Sheets as Live Source

Instead of updating the CSV in GitHub every time, connect Google Sheets:

### One-Time Setup:

1. Upload your CSV to Google Sheets
2. Click **File → Share → Publish to web → CSV**
3. Copy the published CSV URL
4. In `app.py`, uncomment the Google Sheets line and paste your URL:

```python
# Replace this:
df = pd.read_csv("data.csv")

# With this:
SHEET_URL = "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/export?format=csv"
df = pd.read_csv(SHEET_URL)
```

5. Push the change to GitHub — Streamlit auto-redeploys

### Updating Data:

Now just **paste new data into the Google Sheet** and the dashboard auto-refreshes (5-minute cache).

---

## 🏠 Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## Column Requirements

Your CSV needs these columns (matching the uploaded file):

| Column | Example |
|--------|---------|
| `Install Period Weekly` | 2026-05-25 00:00:00 |
| `First Listening Show Title` | The Duke's Masked Bride |
| `Platform` | android, ios |
| `Media Source` | Facebook Ads, googleadwords_int |
| `Installs` | 972.59 |
| `Total_Cost ($)` | 14976.63 |
| `CPI ($)` | 15.40 |
| `Activation% D7` | 0.405 |
| `Conversion% D7` | 0.029 |
| `ARPU($) D7` | 0.297 |
| `Listening % D7` | 0.769 |
| `LDAU % D7` | 0.693 |
| `Bingers% D7` | 0.022 |
| `Ads ARPU D7` | 0.011 |
| `Avg Playtime (Hours) D7` | 1.47 |
| `UID - FSW % D7` | 0.003 |

---

## Adding Campaign / Ad-Level Data

This dashboard currently drills down to **Show** level. If you add columns like:
- `Campaign Name`
- `Adset Name`  
- `Ad Name`

I can extend the drill-down to go Platform → Media Source → Campaign → Adset → Ad.
