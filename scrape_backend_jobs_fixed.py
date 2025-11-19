#!/usr/bin/env python3
"""
Fixed script to scrape backend developer jobs from Nepali job portals
Uses Selenium for JavaScript-heavy sites and improved parsing
"""

import re
import json
import os
import time
import urllib.parse
from typing import List, Dict, Set, Optional
from datetime import datetime

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("Warning: Selenium not available. Install with: pip install selenium")

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    print("Warning: BeautifulSoup not available. Install with: pip install beautifulsoup4")

import urllib.request
import urllib.error

class FixedBackendJobScraper:
    def __init__(self, delay: float = 2.0, use_selenium: bool = True):
        self.delay = delay
        self.use_selenium = use_selenium and SELENIUM_AVAILABLE
        self.driver = None
        
        self.backend_keywords = [
            'backend', 'back-end', 'back end', 'server-side', 'server side',
            'api developer', 'rest api', 'graphql', 'microservices',
            'node.js', 'nodejs', 'python', 'django', 'flask', 'fastapi',
            'java', 'spring', 'php', 'laravel', 'ruby', 'rails', 'go', 'golang',
            '.net', 'dotnet', 'c#', 'asp.net', 'express', 'nestjs', 'developer'
        ]
        
        self.level_keywords = {
            'junior': ['junior', 'entry', 'entry-level', 'fresher', 'intern', 'internship', 'trainee', 'associate'],
            'medium': ['mid', 'mid-level', 'intermediate', '2-3 years', '3-4 years', '2+ years', '3+ years', '2-5 years'],
            'senior': ['senior', 'lead', 'principal', 'architect', '5+ years', '7+ years', '10+ years', 'experienced']
        }
    
    def init_selenium(self):
        """Initialize Selenium WebDriver"""
        if not self.use_selenium:
            return False
        
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            self.driver = webdriver.Chrome(options=chrome_options)
            return True
        except Exception as e:
            print(f"Warning: Could not initialize Selenium: {e}")
            print("Falling back to urllib")
            self.use_selenium = False
            return False
    
    def close_selenium(self):
        """Close Selenium WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
    
    def fetch_url(self, url: str, timeout: int = 15) -> Optional[str]:
        """Fetch URL content using Selenium or urllib"""
        if self.use_selenium and self.driver:
            try:
                self.driver.get(url)
                time.sleep(2)  # Wait for page to load
                return self.driver.page_source
            except Exception as e:
                print(f"  Selenium error fetching {url}: {str(e)[:100]}")
                return None
        
        # Fallback to urllib
        try:
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5'
                }
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.read().decode('utf-8', errors='ignore')
        except Exception as e:
            print(f"  Error fetching {url}: {str(e)[:100]}")
            return None
    
    def parse_html_with_bs4(self, html: str) -> BeautifulSoup:
        """Parse HTML with BeautifulSoup if available"""
        if BS4_AVAILABLE:
            return BeautifulSoup(html, 'html.parser')
        return None
    
    def extract_emails_from_text(self, text: str) -> Set[str]:
        """Extract valid emails from text"""
        emails = set()
        pattern = r'\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Z|a-z]{2,}\b'
        matches = re.findall(pattern, text, re.IGNORECASE)
        for email in matches:
            email = email.lower().strip()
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
        return any(keyword in text for keyword in self.backend_keywords)
    
    def scrape_merojob(self, max_pages: int = 3) -> List[Dict]:
        """Scrape jobs from MeroJob"""
        jobs = []
        print("\nScraping MeroJob...")
        
        base_url = "https://merojob.com"
        
        for page in range(1, max_pages + 1):
            # Try different search URLs
            search_urls = [
                f"{base_url}/search/?q=backend+developer&page={page}",
                f"{base_url}/search/?q=backend&page={page}",
                f"{base_url}/search/?q=developer&page={page}"
            ]
            
            for url in search_urls:
                print(f"  Trying page {page}: {url}")
                html = self.fetch_url(url)
                if not html:
                    continue
                
                soup = self.parse_html_with_bs4(html)
                
                # Try to find job links using BeautifulSoup
                job_links = set()
                
                if soup:
                    # Look for common job link patterns
                    for link in soup.find_all('a', href=True):
                        href = link.get('href', '')
                        text = link.get_text(strip=True).lower()
                        
                        # Check if it's a job link
                        if any(keyword in text for keyword in ['backend', 'developer', 'job', 'position']):
                            if '/job/' in href or '/search/' in href:
                                if href.startswith('/'):
                                    job_links.add(base_url + href)
                                elif href.startswith('http'):
                                    job_links.add(href)
                
                # Fallback to regex if BeautifulSoup didn't find links
                if not job_links:
                    job_link_patterns = [
                        r'href=["\'](/job/[^"\']+)["\']',
                        r'href=["\'](/search/[^"\']+)["\']',
                        r'href=["\'](https?://[^"\']*job[^"\']*)["\']'
                    ]
                    for pattern in job_link_patterns:
                        matches = re.findall(pattern, html, re.IGNORECASE)
                        for match in matches:
                            if match.startswith('/'):
                                job_links.add(base_url + match)
                            elif match.startswith('http'):
                                job_links.add(match)
                
                # Process job links
                for job_url in list(job_links)[:10]:  # Limit to 10 per page
                    time.sleep(self.delay)
                    job_html = self.fetch_url(job_url)
                    if job_html:
                        job = self.parse_job_page(job_url, job_html, 'merojob')
                        if job and self.is_backend_job(job.get('title', ''), job.get('description', '')):
                            jobs.append(job)
                            print(f"    Found: {job.get('title', 'Job')}")
                
                if job_links:
                    break  # Found links, move to next page
        
        return jobs
    
    def scrape_jobsnepal(self, max_pages: int = 3) -> List[Dict]:
        """Scrape jobs from JobsNepal"""
        jobs = []
        print("\nScraping JobsNepal...")
        
        base_url = "https://www.jobsnepal.com"
        
        for page in range(1, max_pages + 1):
            url = f"{base_url}/search?q=backend&page={page}"
            print(f"  Page {page}...")
            html = self.fetch_url(url)
            if not html:
                continue
            
            soup = self.parse_html_with_bs4(html)
            job_links = set()
            
            if soup:
                for link in soup.find_all('a', href=True):
                    href = link.get('href', '')
                    text = link.get_text(strip=True).lower()
                    
                    if any(keyword in text for keyword in ['backend', 'developer', 'job']):
                        if href.startswith('/'):
                            job_links.add(base_url + href)
                        elif 'jobsnepal.com' in href:
                            job_links.add(href)
            
            # Fallback to regex
            if not job_links:
                matches = re.findall(r'href=["\'](/[^"\']*backend[^"\']*)["\']', html, re.IGNORECASE)
                for match in matches:
                    job_links.add(base_url + match)
            
            for job_url in list(job_links)[:10]:
                time.sleep(self.delay)
                job_html = self.fetch_url(job_url)
                if job_html:
                    job = self.parse_job_page(job_url, job_html, 'jobsnepal')
                    if job and self.is_backend_job(job.get('title', ''), job.get('description', '')):
                        jobs.append(job)
                        print(f"    Found: {job.get('title', 'Job')}")
        
        return jobs
    
    def parse_job_page(self, url: str, html: str, source: str) -> Optional[Dict]:
        """Parse a job posting page"""
        job = {
            'url': url,
            'source': source,
            'scraped_at': datetime.now().isoformat(),
            'emails': [],
            'levels': []
        }
        
        soup = self.parse_html_with_bs4(html)
        
        # Extract title
        if soup:
            title_tag = soup.find('title')
            if title_tag:
                job['title'] = title_tag.get_text(strip=True)
            
            # Try to find job title in h1 or h2
            if not job.get('title'):
                for tag in soup.find_all(['h1', 'h2']):
                    text = tag.get_text(strip=True)
                    if len(text) > 5 and len(text) < 200:
                        job['title'] = text
                        break
            
            # Extract company name
            for tag in soup.find_all(['span', 'div', 'p'], class_=re.compile(r'company|employer', re.I)):
                company = tag.get_text(strip=True)
                if len(company) > 2 and len(company) < 100:
                    job['company'] = company
                    break
            
            # Extract location
            for tag in soup.find_all(['span', 'div', 'p'], class_=re.compile(r'location|address', re.I)):
                location = tag.get_text(strip=True)
                if len(location) > 2:
                    job['location'] = location
                    break
            
            # Extract description
            main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|description|job', re.I))
            if main_content:
                # Remove scripts and styles
                for script in main_content(["script", "style"]):
                    script.decompose()
                job['description'] = main_content.get_text(separator=' ', strip=True)[:3000]
        
        # Fallback to regex if BeautifulSoup didn't work
        if not job.get('title'):
            title_match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
            if title_match:
                job['title'] = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
        
        if not job.get('description'):
            html_clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
            html_clean = re.sub(r'<style[^>]*>.*?</style>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
            text_content = re.sub(r'<[^>]+>', ' ', html_clean)
            text_content = ' '.join(text_content.split())
            job['description'] = text_content[:3000]
        
        # Extract emails
        emails = self.extract_emails_from_text(html)
        job['emails'] = list(emails)
        
        # Detect job level
        job['levels'] = self.detect_job_level(
            job.get('title', ''),
            job.get('description', '')
        )
        
        return job if job.get('title') else None
    
    def scrape_company_websites(self, companies: List[Dict]) -> List[Dict]:
        """Scrape jobs from company career pages"""
        jobs = []
        print(f"\nScraping {len(companies)} company career pages...")
        
        for i, company in enumerate(companies, 1):
            if i % 10 == 0:
                print(f"  Processed {i}/{len(companies)} companies...")
            
            company_name = company.get('company_name') or company.get('name', '')
            website = company.get('website', '')
            location = company.get('location', '')
            
            if not website:
                continue
            
            # Check job portals
            job_portals = company.get('job_portals', [])
            if not job_portals:
                common_paths = ['/careers', '/jobs', '/hiring', '/career', '/job-openings']
                for path in common_paths:
                    job_portals.append(urllib.parse.urljoin(website, path))
            
            for job_url in job_portals[:3]:
                time.sleep(self.delay)
                html = self.fetch_url(job_url)
                if html:
                    if self.is_backend_job(html[:10000], html[:10000]):
                        job = self.parse_job_page(job_url, html, 'company_website')
                        if job:
                            job['company'] = company_name
                            job['company_website'] = website
                            job['location'] = location or job.get('location', '')
                            jobs.append(job)
                            print(f"    Found: {job.get('title', 'Job')} at {company_name}")
        
        return jobs

def create_email_array(jobs: List[Dict]) -> List[Dict]:
    """Create email array with application links"""
    email_array = []
    seen = set()
    
    for job in jobs:
        title = job.get('title', 'Backend Developer Position')
        company = job.get('company', 'Unknown Company')
        apply_link = job.get('url', '')
        levels = job.get('levels', [])
        location = job.get('location', '')
        company_website = job.get('company_website', '')
        
        emails = job.get('emails', [])
        if not emails and company_website:
            try:
                domain = urllib.parse.urlparse(company_website).netloc
                if domain:
                    emails = [f'hr@{domain}', f'careers@{domain}', f'jobs@{domain}', f'info@{domain}']
            except:
                pass
        
        if not emails:
            continue
        
        for email in emails:
            key = f"{email}_{apply_link}"
            if key in seen:
                continue
            seen.add(key)
            
            level_str = ', '.join(levels) if levels else 'Not specified'
            
            email_array.append({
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
                'status': 'pending'
            })
    
    return email_array

def main():
    print("="*70)
    print("FIXED BACKEND JOBS SCRAPER - NEPAL")
    print("="*70)
    
    # Check dependencies
    if not SELENIUM_AVAILABLE:
        print("\nWarning: Selenium not installed. Some sites may not work properly.")
        print("Install with: pip install selenium")
        print("Also install ChromeDriver: https://chromedriver.chromium.org/")
    
    if not BS4_AVAILABLE:
        print("\nWarning: BeautifulSoup4 not installed. HTML parsing may be limited.")
        print("Install with: pip install beautifulsoup4")
    
    # Load companies data
    companies_data = []
    if os.path.exists('companies_with_emails.json'):
        with open('companies_with_emails.json', 'r', encoding='utf-8') as f:
            companies_data = json.load(f)
        print(f"Loaded {len(companies_data)} companies")
    elif os.path.exists('companies.json'):
        with open('companies.json', 'r', encoding='utf-8') as f:
            companies_data = json.load(f)
        print(f"Loaded {len(companies_data)} companies")
    
    # Initialize scraper
    scraper = FixedBackendJobScraper(delay=2.0, use_selenium=SELENIUM_AVAILABLE)
    
    # Initialize Selenium if available
    if scraper.use_selenium:
        print("\nInitializing Selenium...")
        scraper.init_selenium()
    
    all_jobs = []
    
    try:
        # Scrape from job portals
        print("\n" + "="*70)
        print("PHASE 1: Scraping job portals")
        print("="*70)
        
        try:
            merojob_jobs = scraper.scrape_merojob(max_pages=3)
            all_jobs.extend(merojob_jobs)
            print(f"Found {len(merojob_jobs)} jobs from MeroJob")
        except Exception as e:
            print(f"Error scraping MeroJob: {e}")
        
        try:
            jobsnepal_jobs = scraper.scrape_jobsnepal(max_pages=3)
            all_jobs.extend(jobsnepal_jobs)
            print(f"Found {len(jobsnepal_jobs)} jobs from JobsNepal")
        except Exception as e:
            print(f"Error scraping JobsNepal: {e}")
        
        # Scrape from company websites
        if companies_data:
            print("\n" + "="*70)
            print("PHASE 2: Scraping company career pages")
            print("="*70)
            try:
                company_jobs = scraper.scrape_company_websites(companies_data[:50])
                all_jobs.extend(company_jobs)
                print(f"Found {len(company_jobs)} jobs from company websites")
            except Exception as e:
                print(f"Error scraping company websites: {e}")
    
    finally:
        scraper.close_selenium()
    
    # Remove duplicates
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
    email_array = create_email_array(all_jobs)
    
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
    print("="*70)
    
    # Show sample
    if all_jobs:
        print("\nSample jobs (first 5):")
        for i, job in enumerate(all_jobs[:5], 1):
            print(f"{i}. {job.get('title', 'N/A')} - {job.get('company', 'N/A')}")
            print(f"   URL: {job.get('url', 'N/A')}")

if __name__ == "__main__":
    main()

