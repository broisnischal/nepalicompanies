#!/usr/bin/env python3
"""
Script to scrape job portals and emails from company websites
"""

import re
import json
import os
import urllib.request
import urllib.parse
import urllib.error
import time
from typing import List, Dict, Set
from urllib.robotparser import RobotFileParser

class CompanyScraper:
    def __init__(self, delay: float = 1.0):
        self.delay = delay  # Delay between requests in seconds
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
        self.job_keywords = [
            'career', 'careers', 'job', 'jobs', 'hiring', 'recruitment',
            'recruit', 'opportunities', 'vacancy', 'vacancies', 'join-us',
            'work-with-us', 'we-are-hiring', 'open-positions'
        ]
        
    def is_valid_email(self, email: str) -> bool:
        """Validate email format and filter out common non-contact emails"""
        # Basic validation - must have @ and valid domain
        if '@' not in email or email.count('@') != 1:
            return False
        
        local, domain = email.split('@')
        
        # Local part validation
        if not local or len(local) > 64:
            return False
        if local.startswith('.') or local.endswith('.'):
            return False
        if '..' in local:
            return False
        # Don't accept emails starting with numbers (likely false positives)
        if local[0].isdigit():
            return False
        
        # Domain validation
        if not domain or len(domain) > 255:
            return False
        if '.' not in domain:
            return False
        if domain.startswith('.') or domain.endswith('.'):
            return False
        
        # Check for valid TLD (at least 2 characters)
        tld = domain.split('.')[-1]
        if len(tld) < 2 or not tld.isalpha():
            return False
        
        # Filter out common non-contact emails and invalid patterns
        invalid_patterns = [
            r'example\.com',
            r'example\.org',
            r'test@',
            r'noreply@',
            r'no-reply@',
            r'donotreply@',
            r'privacy@',
            r'legal@',
            r'copyright@',
            r'\.png',
            r'\.jpg',
            r'\.jpeg',
            r'\.gif',
            r'\.svg',
            r'\.css',
            r'\.js',
            r'\.woff',
            r'\.ttf',
            r'mail\.com$',  # Generic mail.com addresses are often fake
            r'gmail\.com$',  # Personal emails, not company emails
            r'yahoo\.com$',
            r'hotmail\.com$',
            r'outlook\.com$',
        ]
        email_lower = email.lower()
        for pattern in invalid_patterns:
            if re.search(pattern, email_lower):
                return False
        
        # Must contain at least one letter in local part
        if not re.search(r'[a-zA-Z]', local):
            return False
        
        return True
    
    def fetch_url(self, url: str, timeout: int = 10) -> str | None:
        """Fetch URL content with error handling"""
        try:
            # Add headers to mimic a browser
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.read().decode('utf-8', errors='ignore')
        except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
            print(f"  Error fetching {url}: {str(e)[:100]}")
            return None
    
    def extract_emails_from_text(self, text: str) -> Set[str]:
        """Extract valid emails from text content"""
        emails = set()
        
        # Pattern for standard emails (must start with letter/digit, not in middle of word)
        standard_pattern = r'\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Z|a-z]{2,}\b'
        standard_matches = re.findall(standard_pattern, text, re.IGNORECASE)
        for email in standard_matches:
            email = email.lower().strip()
            if self.is_valid_email(email):
                emails.add(email)
        
        # Pattern for mailto: links
        mailto_pattern = r'mailto:([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,})'
        mailto_matches = re.findall(mailto_pattern, text, re.IGNORECASE)
        for email in mailto_matches:
            email = email.lower().strip()
            if self.is_valid_email(email):
                emails.add(email)
        
        return emails
    
    def find_job_portal_urls(self, base_url: str, html_content: str) -> List[str]:
        """Find potential job portal URLs from the website"""
        job_urls = []
        base_domain = urllib.parse.urlparse(base_url).netloc
        
        # Look for links containing job keywords
        link_pattern = re.compile(
            r'href=["\']([^"\']*(?:career|job|hiring|recruitment|opportunity|vacancy)[^"\']*)["\']',
            re.IGNORECASE
        )
        
        matches = link_pattern.findall(html_content)
        for match in matches:
            # Convert relative URLs to absolute
            if match.startswith('/'):
                full_url = urllib.parse.urljoin(base_url, match)
            elif match.startswith('http'):
                full_url = match
            else:
                full_url = urllib.parse.urljoin(base_url, match)
            
            # Only include URLs from the same domain
            if urllib.parse.urlparse(full_url).netloc == base_domain:
                job_urls.append(full_url)
        
        # Also check common job portal paths
        common_paths = [
            '/careers', '/career', '/jobs', '/job', '/hiring',
            '/recruitment', '/opportunities', '/vacancies', '/join-us',
            '/work-with-us', '/we-are-hiring', '/open-positions'
        ]
        
        for path in common_paths:
            job_url = urllib.parse.urljoin(base_url, path)
            if job_url not in job_urls:
                job_urls.append(job_url)
        
        return list(set(job_urls))[:5]  # Limit to 5 URLs per company
    
    def scrape_company(self, company: Dict[str, str]) -> Dict:
        """Scrape emails and job portals for a single company"""
        print(f"\nScraping: {company['name']} ({company['website']})")
        
        result = {
            "company_name": company['name'],
            "website": company['website'],
            "location": company['location'],
            "description": company['description'],
            "emails": [],
            "job_portals": [],
            "scraping_status": "success"
        }
        
        all_emails = set()
        
        # Scrape main website
        main_html = self.fetch_url(company['website'])
        if main_html:
            # Extract emails from main page
            emails = self.extract_emails_from_text(main_html)
            all_emails.update(emails)
            
            # Find job portal URLs
            job_urls = self.find_job_portal_urls(company['website'], main_html)
            result['job_portals'] = job_urls
            
            # Scrape job portals
            for job_url in job_urls[:3]:  # Limit to 3 job portals
                time.sleep(self.delay)
                print(f"  Checking job portal: {job_url}")
                job_html = self.fetch_url(job_url)
                if job_html:
                    job_emails = self.extract_emails_from_text(job_html)
                    all_emails.update(job_emails)
        
        # Also check contact page
        contact_urls = [
            urllib.parse.urljoin(company['website'], '/contact'),
            urllib.parse.urljoin(company['website'], '/contact-us'),
            urllib.parse.urljoin(company['website'], '/get-in-touch'),
        ]
        
        for contact_url in contact_urls:
            time.sleep(self.delay)
            contact_html = self.fetch_url(contact_url)
            if contact_html:
                contact_emails = self.extract_emails_from_text(contact_html)
                all_emails.update(contact_emails)
        
        result['emails'] = sorted(list(all_emails))
        
        if not result['emails']:
            result['scraping_status'] = "no_emails_found"
        elif not result['job_portals']:
            result['scraping_status'] = "no_job_portal_found"
        
        print(f"  Found {len(result['emails'])} email(s), {len(result['job_portals'])} job portal(s)")
        
        return result
    
    def scrape_all_companies(self, companies: List[Dict], limit: int = None, save_progress: bool = True) -> List[Dict]:
        """Scrape all companies with rate limiting and incremental saving"""
        # Try to load existing progress
        results = []
        progress_file = "companies_with_emails.json"
        start_index = 0
        
        if save_progress and os.path.exists(progress_file):
            try:
                with open(progress_file, 'r', encoding='utf-8') as f:
                    results = json.load(f)
                start_index = len(results)
                print(f"Resuming from company {start_index + 1}...")
            except:
                pass
        
        total = limit if limit else len(companies)
        
        if start_index == 0:
            print(f"Starting to scrape {total} companies...")
        else:
            print(f"Continuing to scrape {total - start_index} remaining companies...")
        print(f"Delay between requests: {self.delay} seconds")
        
        companies_to_process = companies[start_index:total] if limit else companies[start_index:]
        
        for i, company in enumerate(companies_to_process, start_index + 1):
            print(f"\n[{i}/{total}] Processing...")
            result = self.scrape_company(company)
            results.append(result)
            
            # Save progress every 10 companies
            if save_progress and (i - start_index) % 10 == 0:
                with open(progress_file, 'w', encoding='utf-8') as f:
                    json.dump(results, f, indent=2, ensure_ascii=False)
                print(f"  Progress saved ({len(results)}/{total} companies)")
            
            # Rate limiting
            if i < total:
                time.sleep(self.delay)
        
        # Final save
        if save_progress:
            with open(progress_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        
        return results

def create_email_array(results: List[Dict]) -> List[Dict]:
    """Create a structured array for sending emails"""
    email_array = []
    
    for result in results:
        if result['emails']:
            for email in result['emails']:
                email_array.append({
                    "to": email,
                    "company_name": result['company_name'],
                    "company_website": result['website'],
                    "location": result['location'],
                    "job_portals": result['job_portals'],
                    "status": "pending"
                })
    
    return email_array

def main():
    # Load companies data
    print("Loading companies data...")
    with open('companies.json', 'r', encoding='utf-8') as f:
        companies = json.load(f)
    
    print(f"Loaded {len(companies)} companies")
    print("Starting to scrape ALL companies...")
    
    # Initialize scraper
    scraper = CompanyScraper(delay=1.5)  # 1.5 second delay between requests
    
    # Scrape all companies (with incremental saving)
    results = scraper.scrape_all_companies(companies, limit=None, save_progress=True)
    
    # Results are already saved incrementally, but ensure final save
    output_file = "companies_with_emails.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nFinal results saved to {output_file}")
    
    # Create email array
    email_array = create_email_array(results)
    
    # Save email array
    email_file = "email_array.json"
    with open(email_file, 'w', encoding='utf-8') as f:
        json.dump(email_array, f, indent=2, ensure_ascii=False)
    print(f"Email array saved to {email_file}")
    
    # Print statistics
    total_emails = len(email_array)
    companies_with_emails = sum(1 for r in results if r['emails'])
    companies_with_job_portals = sum(1 for r in results if r['job_portals'])
    
    print("\n" + "="*50)
    print("SCRAPING SUMMARY")
    print("="*50)
    print(f"Total companies processed: {len(results)}")
    print(f"Companies with emails found: {companies_with_emails}")
    print(f"Companies with job portals found: {companies_with_job_portals}")
    print(f"Total unique emails collected: {total_emails}")
    print("="*50)
    
    # Show sample emails
    if email_array:
        print("\nSample email entries:")
        for entry in email_array[:5]:
            print(f"  - {entry['to']} ({entry['company_name']})")

if __name__ == "__main__":
    main()

