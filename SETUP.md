# Sam Notte Instagram Agent - Setup Guide

## Quick Start (5 minutes)

### 1. Install Dependencies

```bash
cd SamNotte_Instagram_Agent
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Add Your OpenAI API Key

At minimum, you need:
```
OPENAI_API_KEY=sk-your-key-here
```

### 4. Run Test Mode

```bash
python main.py --mode test
```

### 5. Generate Example Content

```bash
python main.py --mode example
# Check output/examples/ for 7 days of sample posts
```

### 6. Run Daily Content Generation

```bash
python main.py --mode daily
# Check output/posts/ for generated content
```

---

## Detailed Setup

### OpenAI API (Required)

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Create account or sign in
3. Go to API Keys → Create new secret key
4. Copy key to `.env` as `OPENAI_API_KEY`

**Cost estimate**: ~$0.50-2.00 per post (GPT-4 + DALL-E 3)

---

### Instagram Graph API (For Direct Posting)

#### Step 1: Create Meta App

1. Go to [Meta for Developers](https://developers.facebook.com/)
2. Click "My Apps" → "Create App"
3. Select "Business" type
4. Name it (e.g., "Sam Notte Instagram Agent")

#### Step 2: Add Instagram Graph API

1. In your app dashboard, click "Add Product"
2. Find "Instagram Graph API" and click "Set Up"
3. Complete the setup wizard

#### Step 3: Connect Instagram Business Account

1. Your Instagram must be a Business or Creator account
2. It must be connected to a Facebook Page
3. In Meta app settings, connect your accounts

#### Step 4: Generate Access Token

1. Go to Graph API Explorer
2. Select your app
3. Add permissions:
   - `instagram_basic`
   - `instagram_content_publish`
   - `pages_show_list`
   - `pages_read_engagement`
4. Generate token
5. Exchange for long-lived token (60 days)

#### Step 5: Get Account ID

```bash
curl -X GET "https://graph.facebook.com/v18.0/me/accounts?access_token=YOUR_TOKEN"
# Find your Page ID

curl -X GET "https://graph.facebook.com/v18.0/PAGE_ID?fields=instagram_business_account&access_token=YOUR_TOKEN"
# Get Instagram Business Account ID
```

#### Step 6: Add to .env

```
INSTAGRAM_ACCESS_TOKEN=your-long-lived-token
INSTAGRAM_ACCOUNT_ID=your-instagram-business-account-id
FACEBOOK_APP_ID=your-app-id
FACEBOOK_APP_SECRET=your-app-secret
```

**Important**: Refresh your token every 50 days:
```bash
python main.py --mode refresh
```

---

### Google Sheets Integration (For Listing Management)

#### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project
3. Enable Google Sheets API

#### Step 2: Create Service Account

1. Go to IAM & Admin → Service Accounts
2. Create service account
3. Create JSON key → Download
4. Save as `credentials.json` in project root

#### Step 3: Create Google Sheet

Create a sheet with these columns:

| Column | Field | Example |
|--------|-------|---------|
| A | mls_number | MLS123456 |
| B | address | 123 Main St |
| C | city | Rosemary Beach |
| D | price | 2450000 |
| E | bedrooms | 4 |
| F | bathrooms | 4.5 |
| G | square_feet | 3200 |
| H | property_type | Single Family |
| I | listing_status | active |
| J | description | Beautiful home... |
| K | features | Gulf views, Pool |
| L | photos | url1, url2 |
| M | listing_date | 2026-01-15 |
| N | content_status | pending |
| O | last_content_date | |

#### Step 4: Share Sheet

1. Open your Google Sheet
2. Click Share
3. Add your service account email (from credentials.json)
4. Give Editor access

#### Step 5: Add to .env

```
GOOGLE_SHEET_ID=your-sheet-id-from-url
GOOGLE_CREDENTIALS_PATH=credentials.json
```

---

## Running the Agent

### Manual Runs

```bash
# Generate one post
python main.py --mode daily

# Generate weekly calendar
python main.py --mode calendar

# Test configuration
python main.py --mode test

# Generate 7-day examples
python main.py --mode example

# Refresh Instagram token
python main.py --mode refresh
```

### Automated Runs (Cron)

Add to crontab (`crontab -e`):

```bash
# Run daily at 9 AM EST
0 9 * * * cd /path/to/SamNotte_Instagram_Agent && /usr/bin/python3 main.py --mode daily >> output/logs/cron.log 2>&1

# Generate weekly calendar every Sunday at midnight
0 0 * * 0 cd /path/to/SamNotte_Instagram_Agent && /usr/bin/python3 main.py --mode calendar >> output/logs/cron.log 2>&1

# Refresh Instagram token on the 1st of each month
0 0 1 * * cd /path/to/SamNotte_Instagram_Agent && /usr/bin/python3 main.py --mode refresh >> output/logs/cron.log 2>&1
```

---

## Deployment Options

### Railway (Recommended)

1. Push code to GitHub
2. Connect Railway to your repo
3. Add environment variables in Railway dashboard
4. Deploy

Railway will use the included `railway.json` and `Dockerfile`.

**Cron on Railway**: Create a separate cron service with schedule `0 9 * * *`

### Render

1. Create new Web Service
2. Connect GitHub repo
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `python main.py --mode daily`
5. Add environment variables
6. Use Render Cron Jobs for scheduling

### Local Server

Use systemd service:

```ini
# /etc/systemd/system/sam-instagram.service
[Unit]
Description=Sam Notte Instagram Agent
After=network.target

[Service]
Type=oneshot
User=sam
WorkingDirectory=/home/sam/SamNotte_Instagram_Agent
ExecStart=/usr/bin/python3 main.py --mode daily
Environment=PATH=/usr/bin

[Install]
WantedBy=multi-user.target
```

```ini
# /etc/systemd/system/sam-instagram.timer
[Unit]
Description=Run Sam Notte Instagram Agent daily

[Timer]
OnCalendar=*-*-* 09:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl enable sam-instagram.timer
sudo systemctl start sam-instagram.timer
```

---

## Troubleshooting

### "Instagram credentials not configured"

- Check `.env` has `INSTAGRAM_ACCESS_TOKEN` and `INSTAGRAM_ACCOUNT_ID`
- Verify token hasn't expired (60 day limit)
- Run `python main.py --mode refresh`

### "Image generation failed"

- Check `OPENAI_API_KEY` is valid
- Verify you have DALL-E access
- Check OpenAI account has credits

### "Google Sheets error"

- Verify `credentials.json` exists
- Check service account has access to sheet
- Verify `GOOGLE_SHEET_ID` is correct

### Posts not appearing on Instagram

- Ensure `PUBLISH_MODE=immediate` in `.env`
- Check Instagram account is Business/Creator type
- Verify all permissions are granted
- Check image URLs are publicly accessible

---

## File Structure

```
SamNotte_Instagram_Agent/
├── main.py              # Entry point
├── flows.py             # CrewAI orchestration
├── agents.py            # 7 specialized agents
├── tasks.py             # Task definitions
├── requirements.txt     # Dependencies
├── .env                 # Your configuration (create from .env.example)
├── credentials.json     # Google credentials (if using Sheets)
│
├── models/
│   └── state.py         # Pydantic models
│
├── tools/
│   ├── instagram_tool.py
│   ├── image_tool.py
│   ├── market_data_tool.py
│   └── google_sheets_tool.py
│
├── data/
│   ├── hashtags_master.json    # 100+ curated hashtags
│   ├── evergreen_bank.json     # 54 evergreen posts
│   ├── listings_input.json     # Your listings (or use Google Sheets)
│   └── post_history.json       # Tracks what's been posted
│
└── output/
    ├── posts/           # Generated post packages
    ├── calendar/        # Weekly calendars
    ├── examples/        # 7-day examples
    └── logs/            # Execution logs
```

---

## Support

Questions? Issues?

- Check the logs in `output/logs/`
- Review generated content in `output/posts/`
- Contact Sam at (850) 502-7891

---

## Cost Estimates

### Per Post (approximate)
- GPT-4 (caption, planning): $0.10-0.30
- DALL-E 3 (if generating images): $0.40-1.20
- **Total per post**: $0.50-1.50

### Monthly (5 posts/week)
- ~20 posts × $1.00 = **~$20/month**

### With actual listing photos (no DALL-E)
- ~20 posts × $0.20 = **~$4/month**
