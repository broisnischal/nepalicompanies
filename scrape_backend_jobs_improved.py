#!/usr/bin/env python3
"""
Improved script to scrape backend developer jobs from Nepali job portals
and company websites, with better parsing and filtering
"""

import re
import json
import os
import urllib.request
import urllib.parse
import urllib.error
import time
from typing import List, Dict, Set, Optional
from datetime import datetime

class ImprovedBackendJobScraper:
    def __init__(self, delay: float = 2.0):
        self.delay = delay
        self.backend_keywords = [
            'backend', 'back-end', 'back end', 'server-side', 'server side',
            'api developer', 'rest api', 'graphql', 'microservices',
            'node.js', 'nodejs', 'python', 'django', 'flask', 'fastapi',
            'java', 'spring', 'php', 'laravel', 'ruby', 'rails', 'go', 'golang',
            '.net', 'dotnet', 'c#', 'asp.net', 'express', 'nestjs'
        ]
        self.level_keywords = {
            'junior': ['junior', 'entry', 'entry-level', 'fresher', 'intern', 'internship', 'trainee', 'associate'],
            'medium': ['mid', 'mid-level', 'intermediate', '2-3 years', '3-4 years', '2+ years', '3+ years', '2-5 years'],
            'senior': ['senior', 'lead', 'principal', 'architect', '5+ years', '7+ years', '10+ years', 'experienced']
        }
    
    def fetch_url(self, url: str, timeout: int = 15) -> Optional[str]:
        """Fetch URL content with error handling"""
        try:
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'Connection': 'keep-alive'
                }
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                content = response.read()
                # Try to decode
                try:
                    return content.decode('utf-8', errors='ignore')
                except:
                    return content.decode('latin-1', errors='ignore')
        except Exception as e:
            print(f"  Error fetching {url}: {str(e)[:100]}")
            return None
    
    def extract_emails_from_text(self, text: str) -> Set[str]:
        """Extract valid emails from text"""
        emails = set()
        pattern = r'\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Z|a-z]{2,}\b'
        matches = re.findall(pattern, text, re.IGNORECASE)
        for email in matches:
            email = email.lower().strip()
            # Filter out invalid emails
            invalid = ['noreply', 'no-reply', 'privacy', 'copyright', 'example', 'test', 
                      'donotreply', 'notification', 'alert', 'mailer-daemon']
            if not any(x in email for x in invalid):
                if '@' in email and '.' in email.split('@')[1]:
                    local, domain = email.split('@')
                    if len(local) > 0 and len(domain) > 3:
                        emails.add(email)
        return emails
    
    def detect_job_level(self, title: str, description: str) -> List[str]:
        """Detect job level from title and description"""
        levels = []
        text = (title + ' ' + description).lower()
        
        for level, keywords in self.level_keywords.items():
            if any(keyword in text for keyword in keywords):
                levels.append(level)
        
        return levels if levels else ['not_specified']
    
    def is_backend_job(self, title: str, description: str) -> bool:
        """Check if job is backend-related"""
        text = (title + ' ' + description).lower()
        # Must contain at least one backend keyword
        return any(keyword in text for keyword in self.backend_keywords)
    
    def parse_job_from_html(self, url: str, html: str, source: str) -> Optional[Dict]:
        """Parse job information from HTML"""
        job = {
            'url': url,
            'source': source,
            'scraped_at': datetime.now().isoformat(),
            'emails': [],
            'levels': []
        }
        
        # Extract title
        title_patterns = [
            r'<title[^>]*>([^<]+)</title>',
            r'<h1[^>]*>([^<]+)</h1>',
            r'job[_-]?title[^:]*:?\s*([A-Z][^<\n]+)',
            r'position[^:]*:?\s*([A-Z][^<\n]+)'
        ]
        for pattern in title_patterns:
            match = re.search(pattern, html, re.IGNORECASE)
            if match:
                title = re.sub(r'<[^>]+>', '', match.group(1)).strip()
                if len(title) > 5 and len(title) < 200:
                    job['title'] = title
                    break
        
        # Extract company name
        company_patterns = [
            r'company[^:]*:?\s*([A-Z][A-Za-z0-9\s&.,\-]+)',
            r'employer[^:]*:?\s*([A-Z][A-Za-z0-9\s&.,\-]+)',
            r'<span[^>]*class=["\']company["\'][^>]*>([^<]+)</span>',
            r'<div[^>]*class=["\']company[^>]*>([^<]+)</div>'
        ]
        for pattern in company_patterns:
            match = re.search(pattern, html, re.IGNORECASE)
            if match:
                company = re.sub(r'<[^>]+>', '', match.group(1)).strip()
                if len(company) > 2 and len(company) < 100:
                    job['company'] = company
                    break
        
        # Extract location
        location_patterns = [
            r'location[^:]*:?\s*([A-Z][A-Za-z0-9\s,]+)',
            r'<span[^>]*class=["\']location["\'][^>]*>([^<]+)</span>',
            r'<div[^>]*class=["\']location[^>]*>([^<]+)</div>'
        ]
        for pattern in location_patterns:
            match = re.search(pattern, html, re.IGNORECASE)
            if match:
                location = re.sub(r'<[^>]+>', '', match.group(1)).strip()
                if len(location) > 2:
                    job['location'] = location
                    break
        
        # Clean HTML for description
        html_clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html_clean = re.sub(r'<style[^>]*>.*?</style>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
        html_clean = re.sub(r'<nav[^>]*>.*?</nav>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
        html_clean = re.sub(r'<header[^>]*>.*?</header>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
        html_clean = re.sub(r'<footer[^>]*>.*?</footer>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
        
        # Extract main content
        content_patterns = [
            r'<main[^>]*>(.*?)</main>',
            r'<article[^>]*>(.*?)</article>',
            r'<div[^>]*class=["\']content["\'][^>]*>(.*?)</div>',
            r'<div[^>]*class=["\']job[_-]?description["\'][^>]*>(.*?)</div>',
            r'<body[^>]*>(.*?)</body>'
        ]
        
        content = ''
        for pattern in content_patterns:
            match = re.search(pattern, html_clean, re.DOTALL | re.IGNORECASE)
            if match:
                content = match.group(1)
                break
        
        if not content:
            content = html_clean
        
        # Extract text from content
        text_content = re.sub(r'<[^>]+>', ' ', content)
        text_content = re.sub(r'\s+', ' ', text_content).strip()
        job['description'] = text_content[:3000]  # Limit description
        
        # Extract emails
        emails = self.extract_emails_from_text(html)
        job['emails'] = list(emails)
        
        # Detect job level
        job['levels'] = self.detect_job_level(
            job.get('title', ''),
            job.get('description', '')
        )
        
        return job if job.get('title') else None
    
    def scrape_company_careers_pages(self, companies: List[Dict]) -> List[Dict]:
        """Scrape jobs from company career pages"""
        jobs = []
        print(f"\nScraping {len(companies)} company career pages...")
        
        for i, company in enumerate(companies, 1):
            if i % 10 == 0:
                print(f"  Processed {i}/{len(companies)} companies...")
            
            company_name = company.get('name', '')
            website = company.get('website', '')
            location = company.get('location', '')
            
            if not website:
                continue
            
            # Check job portals from previous scraping
            job_portals = company.get('job_portals', [])
            if not job_portals:
                # Try common paths
                common_paths = ['/careers', '/jobs', '/hiring', '/career', '/job-openings', '/we-are-hiring']
                for path in common_paths:
                    job_portals.append(urllib.parse.urljoin(website, path))
            
            for job_url in job_portals[:3]:  # Limit to 3 URLs per company
                time.sleep(self.delay)
                html = self.fetch_url(job_url)
                if html:
                    # Quick check if it contains backend keywords
                    if self.is_backend_job(html[:10000], html[:10000]):
                        job = self.parse_job_from_html(job_url, html, 'company_website')
                        if job:
                            job['company'] = company_name
                            job['company_website'] = website
                            job['location'] = location or job.get('location', '')
                            jobs.append(job)
                            print(f"    Found: {job.get('title', 'Job')} at {company_name}")
        
        return jobs
    
    def scrape_job_portal_search(self, portal_name: str, base_url: str, search_term: str, max_pages: int = 3) -> List[Dict]:
        """Scrape jobs from a job portal search"""
        jobs = []
        print(f"\nScraping {portal_name}...")
        
        for page in range(1, max_pages + 1):
            # Construct search URL (varies by portal)
            if 'merojob' in portal_name.lower():
                url = f"{base_url}/search/?q={urllib.parse.quote(search_term)}&page={page}"
            elif 'jobsnepal' in portal_name.lower():
                url = f"{base_url}/search?q={urllib.parse.quote(search_term)}&page={page}"
            else:
                url = f"{base_url}/search?q={urllib.parse.quote(search_term)}"
            
            print(f"  Page {page}...")
            html = self.fetch_url(url)
            if not html:
                continue
            
            # Extract job listing links (simplified - would need portal-specific parsing)
            # Look for common patterns
            job_link_patterns = [
                r'href=["\'](/job/[^"\']+)["\']',
                r'href=["\'](/jobs/[^"\']+)["\']',
                r'href=["\'](/[^"\']*backend[^"\']*)["\']',
                r'href=["\'](https?://[^"\']*job[^"\']*)["\']'
            ]
            
            job_links = set()
            for pattern in job_link_patterns:
                matches = re.findall(pattern, html, re.IGNORECASE)
                job_links.update(matches)
            
            for link in list(job_links)[:15]:  # Limit per page
                if link.startswith('/'):
                    job_url = urllib.parse.urljoin(base_url, link)
                else:
                    job_url = link
                
                time.sleep(self.delay)
                job_html = self.fetch_url(job_url)
                if job_html:
                    job = self.parse_job_from_html(job_url, job_html, portal_name)
                    if job and self.is_backend_job(job.get('title', ''), job.get('description', '')):
                        jobs.append(job)
                        print(f"    Found: {job.get('title', 'Job')}")
        
        return jobs

def create_email_array_with_links(jobs: List[Dict]) -> List[Dict]:
    """Create email array with application links"""
    email_array = []
    seen_combinations = set()  # Avoid duplicates
    
    for job in jobs:
        title = job.get('title', 'Backend Developer Position')
        company = job.get('company', 'Unknown Company')
        apply_link = job.get('url', '')
        levels = job.get('levels', [])
        location = job.get('location', '')
        company_website = job.get('company_website', '')
        
        # Get emails
        emails = job.get('emails', [])
        if not emails and company_website:
            # Try to generate email from domain
            try:
                domain = urllib.parse.urlparse(company_website).netloc
                if domain:
                    emails = [f'hr@{domain}', f'careers@{domain}', f'jobs@{domain}', f'info@{domain}']
            except:
                pass
        
        # If still no emails, skip or use generic
        if not emails:
            continue
        
        for email in emails:
            # Create unique key
            key = f"{email}_{apply_link}"
            if key in seen_combinations:
                continue
            seen_combinations.add(key)
            
            # Determine level string
            level_str = ', '.join(levels) if levels else 'Not specified'
            
            email_entry = {
                'to': email,
                'subject': f"Application for {title} - {company}",
                'company_name': company,
                'company_website': company_website or apply_link,
                'job_title': title,
                'job_levels': levels,
                'job_level_display': level_str,
                'location': location,
                'apply_link': apply_link,
                'source': job.get('source', ''),
                'scraped_at': job.get('scraped_at', ''),
                'status': 'pending',
                'email_body_template': f"""Dear Hiring Manager,

I am writing to express my interest in the {title} position at {company}.

I came across this opportunity through {job.get('source', 'online job portal')} and I am excited about the possibility of contributing to your team.

Please find my application details below:
- Position: {title}
- Level: {level_str}
- Location: {location or 'Not specified'}
- Application Link: {apply_link}

I look forward to hearing from you.

Best regards,
[Your Name]"""
            }
            
            email_array.append(email_entry)
    
    return email_array

def main():
    print("="*70)
    print("BACKEND JOBS SCRAPER - NEPAL (IMPROVED)")
    print("="*70)
    
    # Load companies data
    companies_data = []
    if os.path.exists('companies_with_emails.json'):
        print("Loading companies with email data...")
        with open('companies_with_emails.json', 'r', encoding='utf-8') as f:
            companies_data = json.load(f)
        print(f"Loaded {len(companies_data)} companies")
    elif os.path.exists('companies.json'):
        print("Loading companies data...")
        with open('companies.json', 'r', encoding='utf-8') as f:
            companies_data = json.load(f)
        print(f"Loaded {len(companies_data)} companies")
    
    # Initialize scraper
    scraper = ImprovedBackendJobScraper(delay=2.0)
    
    all_jobs = []
    
    # Scrape from company websites (prioritize this as it's more reliable)
    if companies_data:
        print("\n" + "="*70)
        print("PHASE 1: Scraping company career pages")
        print("="*70)
        company_jobs = scraper.scrape_company_careers_pages(companies_data)
        all_jobs.extend(company_jobs)
        print(f"Found {len(company_jobs)} jobs from company websites")
    
    # Scrape from job portals
    print("\n" + "="*70)
    print("PHASE 2: Scraping job portals")
    print("="*70)
    
    portals = [
        ('MeroJob', 'https://merojob.com', 'backend developer'),
        ('JobsNepal', 'https://www.jobsnepal.com', 'backend'),
    ]
    
    for portal_name, base_url, search_term in portals:
        try:
            portal_jobs = scraper.scrape_job_portal_search(portal_name, base_url, search_term, max_pages=2)
            all_jobs.extend(portal_jobs)
            print(f"Found {len(portal_jobs)} jobs from {portal_name}")
        except Exception as e:
            print(f"Error scraping {portal_name}: {e}")
    
    # Remove duplicates based on URL
    seen_urls = {}
    unique_jobs = []
    for job in all_jobs:
        url = job.get('url', '')
        if url and url not in seen_urls:
            seen_urls[url] = True
            unique_jobs.append(job)
    
    all_jobs = unique_jobs
    
    print(f"\nTotal unique backend jobs found: {len(all_jobs)}")
    
    # Save all jobs
    with open('backend_jobs_all.json', 'w', encoding='utf-8') as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)
    print("Saved all jobs to backend_jobs_all.json")
    
    # Filter by level
    junior_jobs = [j for j in all_jobs if 'junior' in j.get('levels', [])]
    medium_jobs = [j for j in all_jobs if 'medium' in j.get('levels', [])]
    senior_jobs = [j for j in all_jobs if 'senior' in j.get('levels', [])]
    
    print(f"\nJobs by level:")
    print(f"  Junior: {len(junior_jobs)}")
    print(f"  Medium: {len(medium_jobs)}")
    print(f"  Senior: {len(senior_jobs)}")
    print(f"  Not specified: {len(all_jobs) - len(junior_jobs) - len(medium_jobs) - len(senior_jobs)}")
    
    # Save filtered jobs
    filtered_data = {
        'junior': junior_jobs,
        'medium': medium_jobs,
        'senior': senior_jobs,
        'all': all_jobs,
        'summary': {
            'total': len(all_jobs),
            'junior': len(junior_jobs),
            'medium': len(medium_jobs),
            'senior': len(senior_jobs),
            'scraped_at': datetime.now().isoformat()
        }
    }
    with open('backend_jobs_by_level.json', 'w', encoding='utf-8') as f:
        json.dump(filtered_data, f, indent=2, ensure_ascii=False)
    print("Saved filtered jobs to backend_jobs_by_level.json")
    
    # Create email array
    email_array = create_email_array_with_links(all_jobs)
    
    with open('backend_jobs_email_array.json', 'w', encoding='utf-8') as f:
        json.dump(email_array, f, indent=2, ensure_ascii=False)
    print("Saved email array to backend_jobs_email_array.json")
    
    # Print summary
    print("\n" + "="*70)
    print("FINAL SUMMARY")
    print("="*70)
    print(f"Total jobs found: {len(all_jobs)}")
    print(f"Total email entries: {len(email_array)}")
    print(f"Unique companies: {len(set(j.get('company', '') for j in all_jobs))}")
    print(f"Jobs with emails: {len([j for j in all_jobs if j.get('emails')])}")
    print("="*70)
    
    # Show sample
    if email_array:
        print("\nSample email entries (first 5):")
        for i, entry in enumerate(email_array[:5], 1):
            print(f"\n{i}. To: {entry['to']}")
            print(f"   Company: {entry['company_name']}")
            print(f"   Position: {entry['job_title']}")
            print(f"   Level: {entry['job_level_display']}")
            print(f"   Apply: {entry['apply_link']}")

if __name__ == "__main__":
    main()

