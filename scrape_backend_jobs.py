#!/usr/bin/env python3
"""
Script to scrape backend developer jobs from Nepali job portals
"""

import re
import json
import os
import urllib.request
import urllib.parse
import urllib.error
import time
from typing import List, Dict, Set
from datetime import datetime

class BackendJobScraper:
    def __init__(self, delay: float = 2.0):
        self.delay = delay
        self.backend_keywords = [
            'backend', 'back-end', 'back end', 'server-side', 'server side',
            'api developer', 'rest api', 'graphql', 'microservices',
            'node.js', 'nodejs', 'python', 'django', 'flask', 'fastapi',
            'java', 'spring', 'php', 'laravel', 'ruby', 'rails', 'go', 'golang',
            '.net', 'dotnet', 'c#', 'asp.net'
        ]
        self.level_keywords = {
            'junior': ['junior', 'entry', 'entry-level', 'fresher', 'intern', 'internship', 'trainee'],
            'medium': ['mid', 'mid-level', 'intermediate', '2-3 years', '3-4 years', '2+ years', '3+ years'],
            'senior': ['senior', 'lead', 'principal', 'architect', '5+ years', '7+ years', '10+ years']
        }
        self.job_portals = {
            'merojob': {
                'base_url': 'https://merojob.com',
                'search_url': 'https://merojob.com/search',
                'search_params': {'q': 'backend developer'}
            },
            'jobsnepal': {
                'base_url': 'https://www.jobsnepal.com',
                'search_url': 'https://www.jobsnepal.com/search',
                'search_params': {'q': 'backend'}
            },
            'kumarijob': {
                'base_url': 'https://kumarijob.com',
                'search_url': 'https://kumarijob.com/search',
                'search_params': {'q': 'backend developer'}
            }
        }
    
    def fetch_url(self, url: str, timeout: int = 15) -> str | None:
        """Fetch URL content with error handling"""
        try:
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5'
                }
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.read().decode('utf-8', errors='ignore')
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
            # Filter out common non-contact emails
            if not any(x in email for x in ['noreply', 'no-reply', 'privacy', 'copyright', 'example']):
                if '@' in email and '.' in email.split('@')[1]:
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
        return any(keyword in text for keyword in self.backend_keywords)
    
    def scrape_merojob(self, max_pages: int = 5) -> List[Dict]:
        """Scrape jobs from MeroJob"""
        jobs = []
        print("\nScraping MeroJob...")
        
        for page in range(1, max_pages + 1):
            url = f"https://merojob.com/search/?q=backend+developer&page={page}"
            print(f"  Page {page}...")
            html = self.fetch_url(url)
            if not html:
                continue
            
            # Extract job links (simplified - would need proper HTML parsing in production)
            job_links = re.findall(r'href=["\'](/job/[^"\']+)["\']', html)
            
            for link in set(job_links[:10]):  # Limit to 10 per page
                job_url = urllib.parse.urljoin('https://merojob.com', link)
                time.sleep(self.delay)
                
                job_html = self.fetch_url(job_url)
                if job_html:
                    job = self.parse_job_page(job_url, job_html, 'merojob')
                    if job and self.is_backend_job(job.get('title', ''), job.get('description', '')):
                        jobs.append(job)
        
        return jobs
    
    def scrape_jobsnepal(self, max_pages: int = 5) -> List[Dict]:
        """Scrape jobs from JobsNepal"""
        jobs = []
        print("\nScraping JobsNepal...")
        
        for page in range(1, max_pages + 1):
            url = f"https://www.jobsnepal.com/search?q=backend&page={page}"
            print(f"  Page {page}...")
            html = self.fetch_url(url)
            if not html:
                continue
            
            # Extract job links
            job_links = re.findall(r'href=["\'](/[^"\']*backend[^"\']*)["\']', html, re.IGNORECASE)
            
            for link in set(job_links[:10]):
                if link.startswith('/'):
                    job_url = urllib.parse.urljoin('https://www.jobsnepal.com', link)
                else:
                    job_url = link
                
                time.sleep(self.delay)
                job_html = self.fetch_url(job_url)
                if job_html:
                    job = self.parse_job_page(job_url, job_html, 'jobsnepal')
                    if job and self.is_backend_job(job.get('title', ''), job.get('description', '')):
                        jobs.append(job)
        
        return jobs
    
    def parse_job_page(self, url: str, html: str, source: str) -> Dict | None:
        """Parse a job posting page"""
        job = {
            'url': url,
            'source': source,
            'scraped_at': datetime.now().isoformat()
        }
        
        # Extract title
        title_match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
        if title_match:
            job['title'] = title_match.group(1).strip()
        
        # Extract description (get text content, simplified)
        # Remove scripts and styles
        html_clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html_clean = re.sub(r'<style[^>]*>.*?</style>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
        
        # Try to find main content
        content_match = re.search(r'<main[^>]*>(.*?)</main>', html_clean, re.DOTALL | re.IGNORECASE)
        if not content_match:
            content_match = re.search(r'<body[^>]*>(.*?)</body>', html_clean, re.DOTALL | re.IGNORECASE)
        
        if content_match:
            content = content_match.group(1)
            # Remove HTML tags for description
            text_content = re.sub(r'<[^>]+>', ' ', content)
            text_content = ' '.join(text_content.split())
            job['description'] = text_content[:2000]  # Limit description length
        
        # Extract emails
        emails = self.extract_emails_from_text(html)
        job['emails'] = list(emails)
        
        # Extract company name
        company_patterns = [
            r'company[^:]*:?\s*([A-Z][A-Za-z0-9\s&.,]+)',
            r'<h[12][^>]*>([^<]*company[^<]*)</h[12]>',
            r'employer[^:]*:?\s*([A-Z][A-Za-z0-9\s&.,]+)'
        ]
        for pattern in company_patterns:
            match = re.search(pattern, html, re.IGNORECASE)
            if match:
                job['company'] = match.group(1).strip()
                break
        
        # Detect job level
        job['levels'] = self.detect_job_level(
            job.get('title', ''),
            job.get('description', '')
        )
        
        # Extract location
        location_match = re.search(r'location[^:]*:?\s*([A-Z][A-Za-z0-9\s,]+)', html, re.IGNORECASE)
        if location_match:
            job['location'] = location_match.group(1).strip()
        
        return job if job.get('title') else None
    
    def scrape_company_websites(self, companies_data: List[Dict]) -> List[Dict]:
        """Scrape jobs directly from company websites"""
        jobs = []
        print("\nScraping company websites for job postings...")
        
        for i, company in enumerate(companies_data, 1):
            print(f"  [{i}/{len(companies_data)}] Checking {company['name']}...")
            
            # Check job portals from previous scraping
            if 'job_portals' in company and company['job_portals']:
                for job_url in company['job_portals'][:3]:  # Limit to 3 portals per company
                    time.sleep(self.delay)
                    html = self.fetch_url(job_url)
                    if html:
                        # Check if it's a backend job
                        if self.is_backend_job(html[:5000], html):  # Check first 5000 chars
                            job = {
                                'url': job_url,
                                'source': 'company_website',
                                'company': company['name'],
                                'company_website': company['website'],
                                'location': company.get('location', ''),
                                'scraped_at': datetime.now().isoformat()
                            }
                            
                            # Extract title
                            title_match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
                            if title_match:
                                job['title'] = title_match.group(1).strip()
                            
                            # Extract description
                            html_clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
                            html_clean = re.sub(r'<style[^>]*>.*?</style>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
                            text_content = re.sub(r'<[^>]+>', ' ', html_clean)
                            text_content = ' '.join(text_content.split())
                            job['description'] = text_content[:2000]
                            
                            # Extract emails
                            emails = self.extract_emails_from_text(html)
                            job['emails'] = list(emails)
                            
                            # Detect level
                            job['levels'] = self.detect_job_level(
                                job.get('title', ''),
                                job.get('description', '')
                            )
                            
                            jobs.append(job)
            
            # Also check common job page paths
            common_paths = ['/careers', '/jobs', '/hiring', '/career', '/job-openings']
            for path in common_paths:
                job_url = urllib.parse.urljoin(company['website'], path)
                time.sleep(self.delay)
                html = self.fetch_url(job_url)
                if html and self.is_backend_job(html[:5000], html):
                    # Similar parsing as above
                    pass  # Simplified for brevity
        
        return jobs
    
    def scrape_all(self, companies_data: List[Dict] = None) -> List[Dict]:
        """Scrape jobs from all sources"""
        all_jobs = []
        
        # Scrape from job portals
        try:
            merojob_jobs = self.scrape_merojob(max_pages=3)
            all_jobs.extend(merojob_jobs)
        except Exception as e:
            print(f"Error scraping MeroJob: {e}")
        
        try:
            jobsnepal_jobs = self.scrape_jobsnepal(max_pages=3)
            all_jobs.extend(jobsnepal_jobs)
        except Exception as e:
            print(f"Error scraping JobsNepal: {e}")
        
        # Scrape from company websites if data provided
        if companies_data:
            try:
                company_jobs = self.scrape_company_websites(companies_data[:50])  # Limit for testing
                all_jobs.extend(company_jobs)
            except Exception as e:
                print(f"Error scraping company websites: {e}")
        
        return all_jobs

def filter_jobs_by_level(jobs: List[Dict], level: str) -> List[Dict]:
    """Filter jobs by level"""
    return [job for job in jobs if level in job.get('levels', [])]

def create_email_array(jobs: List[Dict]) -> List[Dict]:
    """Create email array with application links"""
    email_array = []
    
    for job in jobs:
        # Use job emails if available, otherwise use company contact
        emails = job.get('emails', [])
        if not emails:
            # Try to generate email from company domain if available
            company_website = job.get('company_website', '')
            if company_website:
                domain = urllib.parse.urlparse(company_website).netloc
                if domain:
                    emails = [f'hr@{domain}', f'careers@{domain}', f'jobs@{domain}']
        
        for email in emails:
            email_array.append({
                'to': email,
                'subject': f"Application for {job.get('title', 'Backend Developer Position')}",
                'company_name': job.get('company', 'Unknown Company'),
                'company_website': job.get('company_website', job.get('url', '')),
                'job_title': job.get('title', 'Backend Developer'),
                'job_levels': job.get('levels', []),
                'location': job.get('location', ''),
                'apply_link': job.get('url', ''),
                'source': job.get('source', ''),
                'scraped_at': job.get('scraped_at', ''),
                'status': 'pending'
            })
    
    return email_array

def main():
    print("="*60)
    print("BACKEND JOBS SCRAPER - NEPAL")
    print("="*60)
    
    # Load companies data if available
    companies_data = []
    if os.path.exists('companies.json'):
        with open('companies.json', 'r', encoding='utf-8') as f:
            companies_data = json.load(f)
        print(f"Loaded {len(companies_data)} companies")
    
    # Initialize scraper
    scraper = BackendJobScraper(delay=2.0)
    
    # Scrape jobs
    print("\nStarting job scraping...")
    all_jobs = scraper.scrape_all(companies_data)
    
    print(f"\nFound {len(all_jobs)} backend job postings")
    
    # Save all jobs
    with open('backend_jobs.json', 'w', encoding='utf-8') as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)
    print("Saved all jobs to backend_jobs.json")
    
    # Filter by level
    junior_jobs = filter_jobs_by_level(all_jobs, 'junior')
    medium_jobs = filter_jobs_by_level(all_jobs, 'medium')
    senior_jobs = filter_jobs_by_level(all_jobs, 'senior')
    
    print(f"\nJobs by level:")
    print(f"  Junior: {len(junior_jobs)}")
    print(f"  Medium: {len(medium_jobs)}")
    print(f"  Senior: {len(senior_jobs)}")
    
    # Save filtered jobs
    filtered_jobs = {
        'junior': junior_jobs,
        'medium': medium_jobs,
        'senior': senior_jobs,
        'all': all_jobs
    }
    with open('backend_jobs_by_level.json', 'w', encoding='utf-8') as f:
        json.dump(filtered_jobs, f, indent=2, ensure_ascii=False)
    print("Saved filtered jobs to backend_jobs_by_level.json")
    
    # Create email array
    email_array = create_email_array(all_jobs)
    
    with open('backend_jobs_email_array.json', 'w', encoding='utf-8') as f:
        json.dump(email_array, f, indent=2, ensure_ascii=False)
    print("Saved email array to backend_jobs_email_array.json")
    
    # Print summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Total jobs found: {len(all_jobs)}")
    print(f"Total email entries: {len(email_array)}")
    print(f"Companies with jobs: {len(set(j.get('company', '') for j in all_jobs))}")
    print("="*60)
    
    # Show sample
    if email_array:
        print("\nSample email entries:")
        for entry in email_array[:5]:
            print(f"  - {entry['to']} | {entry['job_title']} | {entry['company_name']}")
            print(f"    Apply: {entry['apply_link']}")

if __name__ == "__main__":
    main()

