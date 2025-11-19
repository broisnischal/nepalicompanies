# Tech Companies Email & Job Scraper - Nepal

This project scrapes tech companies data from Nepal, extracts email addresses and job portal information, and creates structured email arrays for backend developer job applications.

## Files

### Scraping Scripts
- `scrape_companies.py` - Scrapes company data from GitHub repository
- `scrape_jobs_and_emails.py` - Scrapes emails and job portals from company websites
- `scrape_backend_jobs.py` - Scrapes backend jobs from job portals (basic version)
- `scrape_backend_jobs_improved.py` - Improved backend job scraper with better parsing
- `create_backend_job_emails.py` - **RECOMMENDED** - Creates email array from existing company data
- `check_progress.py` - Monitor scraping progress

### Data Files
- `companies.json` - All companies data (254 companies)
- `companies_with_emails.json` - Companies with scraped emails and job portals
- `email_array.json` - Structured email array ready for sending emails
- `backend_jobs_email_array.json` - **Backend developer job email array with application links**
- `backend_jobs_by_level.json` - Backend jobs filtered by level (junior/medium/senior)

## Usage

### 1. Scrape Company Data (Already Done)
```bash
python3 scrape_companies.py
```
This creates `companies.json` with all company information.

### 2. Scrape Emails and Job Portals
```bash
python3 scrape_jobs_and_emails.py
```
This will:
- Visit each company website
- Extract email addresses from main page, contact pages, and job portals
- Find job portal URLs (careers, jobs, hiring pages)
- Save progress incrementally (every 10 companies)
- Create `companies_with_emails.json` and `email_array.json`

**Note:** This process takes several hours (254 companies × 1.5 seconds delay = ~6+ minutes minimum, plus actual scraping time).

### 3. Check Progress
```bash
python3 check_progress.py
```
Shows:
- Number of companies processed
- Companies with emails found
- Companies with job portals found
- Total emails collected
- Progress percentage

### 4. Resume Scraping
If the script stops or crashes, simply run it again:
```bash
python3 scrape_jobs_and_emails.py
```
It will automatically resume from where it left off.

## Output Format

### companies_with_emails.json
```json
{
  "company_name": "Company Name",
  "website": "https://example.com",
  "location": "City, Location",
  "description": "Company description",
  "emails": ["email1@example.com", "email2@example.com"],
  "job_portals": ["https://example.com/careers"],
  "scraping_status": "success"
}
```

### email_array.json
```json
{
  "to": "email@example.com",
  "company_name": "Company Name",
  "company_website": "https://example.com",
  "location": "City, Location",
  "job_portals": ["https://example.com/careers"],
  "status": "pending"
}
```

## Features

- ✅ Scrapes all 254 companies automatically
- ✅ Incremental progress saving (every 10 companies)
- ✅ Resume capability if interrupted
- ✅ Email validation and filtering
- ✅ Job portal detection
- ✅ Rate limiting to respect websites
- ✅ Error handling for failed requests

## Backend Developer Job Emails

### Quick Start (Recommended)
```bash
python3 create_backend_job_emails.py
```

This script:
- Uses existing company data from `companies_with_emails.json`
- Creates email entries for all tech companies
- Includes job portal links for each company
- Generates email templates with application links
- Filters by job level (junior/medium/senior)

### Output Files
- `backend_jobs_email_array.json` - All email entries with application links
- `backend_jobs_by_level.json` - Jobs filtered by level

### Email Array Structure
Each entry contains:
```json
{
  "to": "hr@company.com",
  "subject": "Backend Developer Position Inquiry - Company Name",
  "company_name": "Company Name",
  "company_website": "https://company.com",
  "location": "City, Location",
  "job_title": "Backend Developer",
  "job_levels": ["junior", "medium", "senior"],
  "job_level_display": "junior, medium",
  "apply_link": "https://company.com/careers",
  "source": "company_website",
  "status": "pending",
  "email_body_template": "Pre-filled email template..."
}
```

### Job Portals Included
- MeroJob (https://merojob.com)
- JobsNepal (https://www.jobsnepal.com)
- KumariJob (https://kumarijob.com)
- JobAxle (https://jobaxle.com)

## Notes

- The script includes a 1.5-2 second delay between requests to be respectful to websites
- Emails are validated and filtered (removes personal emails, invalid formats, etc.)
- Companies without emails are still included in the output with empty email arrays
- The script can take several hours to complete all 254 companies
- Backend job emails are created from existing company data (faster than scraping)

