#!/usr/bin/env python3
"""
Create email array for backend developer positions from company data
This script uses existing company data and creates structured email entries
"""

import json
import os
import urllib.request
import urllib.parse
from typing import List, Dict
from datetime import datetime

def check_backend_keywords(text: str) -> bool:
    """Check if text contains backend-related keywords"""
    backend_keywords = [
        'backend', 'back-end', 'back end', 'server-side', 'server side',
        'api developer', 'rest api', 'graphql', 'microservices',
        'node.js', 'nodejs', 'python', 'django', 'flask', 'fastapi',
        'java', 'spring', 'php', 'laravel', 'ruby', 'rails', 'go', 'golang',
        '.net', 'dotnet', 'c#', 'asp.net', 'express', 'nestjs', 'developer'
    ]
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in backend_keywords)

def detect_job_level(text: str) -> List[str]:
    """Detect job level from text"""
    levels = []
    text_lower = text.lower()
    
    level_keywords = {
        'junior': ['junior', 'entry', 'entry-level', 'fresher', 'intern', 'internship', 'trainee', 'associate'],
        'medium': ['mid', 'mid-level', 'intermediate', '2-3 years', '3-4 years', '2+ years', '3+ years', '2-5 years'],
        'senior': ['senior', 'lead', 'principal', 'architect', '5+ years', '7+ years', '10+ years', 'experienced']
    }
    
    for level, keywords in level_keywords.items():
        if any(keyword in text_lower for keyword in keywords):
            levels.append(level)
    
    return levels if levels else ['not_specified']

def fetch_url_simple(url: str) -> str | None:
    """Simple URL fetcher"""
    try:
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.read().decode('utf-8', errors='ignore')
    except:
        return None

def create_job_entries_from_companies(companies: List[Dict]) -> List[Dict]:
    """Create job entries from company data"""
    job_entries = []
    
    print(f"Processing {len(companies)} companies...")
    
    for i, company in enumerate(companies, 1):
        if i % 50 == 0:
            print(f"  Processed {i}/{len(companies)} companies...")
        
        company_name = company.get('company_name') or company.get('name', '')
        website = company.get('website', '')
        location = company.get('location', '')
        description = company.get('description', '')
        emails = company.get('emails', [])
        job_portals = company.get('job_portals', [])
        
        # Include all tech companies (they likely have backend positions)
        # Optional: filter only if description mentions backend
        # if not check_backend_keywords(description):
        #     continue
        
        # Create entries for each job portal
        for job_url in job_portals[:3]:  # Limit to 3 portals
            # Create a generic backend developer job entry
            levels = detect_job_level(description + ' ' + job_url)
            
            # Create entries for each email
            for email in emails:
                # Clean email
                email = email.strip().replace('%20', '').replace(' ', '')
                if not email or '@' not in email:
                    continue
                
                job_entry = {
                    'to': email,
                    'subject': f"Backend Developer Position Inquiry - {company_name}",
                    'company_name': company_name,
                    'company_website': website,
                    'location': location,
                    'job_title': 'Backend Developer',
                    'job_levels': levels,
                    'job_level_display': ', '.join(levels) if levels else 'Not specified',
                    'apply_link': job_url,
                    'source': 'company_website',
                    'scraped_at': datetime.now().isoformat(),
                    'status': 'pending',
                    'email_body_template': f"""Dear Hiring Manager,

I am writing to express my interest in backend developer positions at {company_name}.

I came across your company through your website ({website}) and I am excited about the possibility of contributing to your team.

Company: {company_name}
Location: {location}
Career Page: {job_url}

I have experience in backend development and would love to learn more about available opportunities.

Please let me know if there are any backend developer positions available or if you anticipate any openings in the near future.

Thank you for your time and consideration.

Best regards,
[Your Name]
[Your Contact Information]"""
                }
                
                job_entries.append(job_entry)
        
        # If no job portals but has emails, still create entry
        if not job_portals and emails:
            for email in emails:
                email = email.strip().replace('%20', '').replace(' ', '')
                if not email or '@' not in email:
                    continue
                
                job_entry = {
                    'to': email,
                    'subject': f"Backend Developer Position Inquiry - {company_name}",
                    'company_name': company_name,
                    'company_website': website,
                    'location': location,
                    'job_title': 'Backend Developer',
                    'job_levels': detect_job_level(description),
                    'job_level_display': ', '.join(detect_job_level(description)) if detect_job_level(description) else 'Not specified',
                    'apply_link': website + '/careers' if website else '',
                    'source': 'company_website',
                    'scraped_at': datetime.now().isoformat(),
                    'status': 'pending',
                    'email_body_template': f"""Dear Hiring Manager,

I am writing to express my interest in backend developer positions at {company_name}.

I came across your company and I am excited about the possibility of contributing to your team.

Company: {company_name}
Location: {location}
Website: {website}

I have experience in backend development and would love to learn more about available opportunities.

Please let me know if there are any backend developer positions available or if you anticipate any openings in the near future.

Thank you for your time and consideration.

Best regards,
[Your Name]
[Your Contact Information]"""
                }
                
                job_entries.append(job_entry)
    
    return job_entries

def add_known_job_portals() -> List[Dict]:
    """Add known Nepali job portals with backend search links"""
    portals = [
        {
            'name': 'MeroJob',
            'url': 'https://merojob.com/search/?q=backend+developer',
            'description': 'Popular job portal in Nepal'
        },
        {
            'name': 'JobsNepal',
            'url': 'https://www.jobsnepal.com/search?q=backend',
            'description': 'Leading job portal in Nepal'
        },
        {
            'name': 'KumariJob',
            'url': 'https://kumarijob.com/search?q=backend+developer',
            'description': 'Nepali job portal'
        },
        {
            'name': 'JobAxle',
            'url': 'https://jobaxle.com/search?q=backend',
            'description': 'Job portal in Nepal'
        }
    ]
    
    entries = []
    for portal in portals:
        entries.append({
            'to': 'info@' + urllib.parse.urlparse(portal['url']).netloc,
            'subject': 'Backend Developer Job Opportunities',
            'company_name': portal['name'],
            'company_website': portal['url'],
            'location': 'Nepal',
            'job_title': 'Backend Developer',
            'job_levels': ['not_specified'],
            'job_level_display': 'All levels',
            'apply_link': portal['url'],
            'source': 'job_portal',
            'scraped_at': datetime.now().isoformat(),
            'status': 'pending',
            'email_body_template': f"""Dear {portal['name']} Team,

I am actively seeking backend developer positions in Nepal and would like to be notified of any relevant opportunities.

I am interested in backend developer roles at various levels (junior, mid-level, and senior positions).

Please keep me informed about any backend developer job openings.

Thank you.

Best regards,
[Your Name]"""
        })
    
    return entries

def main():
    print("="*70)
    print("CREATE BACKEND JOB EMAIL ARRAY")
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
    else:
        print("No companies data found!")
        return
    
    # Create job entries from companies
    print("\nCreating job entries from company data...")
    job_entries = create_job_entries_from_companies(companies_data)
    print(f"Created {len(job_entries)} job email entries")
    
    # Add known job portals
    print("\nAdding known job portals...")
    portal_entries = add_known_job_portals()
    job_entries.extend(portal_entries)
    print(f"Added {len(portal_entries)} job portal entries")
    
    # Remove duplicates (same email + apply_link combination)
    seen = set()
    unique_entries = []
    for entry in job_entries:
        key = (entry['to'], entry['apply_link'])
        if key not in seen:
            seen.add(key)
            unique_entries.append(entry)
    
    print(f"\nTotal unique entries: {len(unique_entries)}")
    
    # Filter by level
    junior_entries = [e for e in unique_entries if 'junior' in e.get('job_levels', [])]
    medium_entries = [e for e in unique_entries if 'medium' in e.get('job_levels', [])]
    senior_entries = [e for e in unique_entries if 'senior' in e.get('job_levels', [])]
    
    print(f"\nEntries by level:")
    print(f"  Junior: {len(junior_entries)}")
    print(f"  Medium: {len(medium_entries)}")
    print(f"  Senior: {len(senior_entries)}")
    print(f"  Not specified: {len(unique_entries) - len(junior_entries) - len(medium_entries) - len(senior_entries)}")
    
    # Save all entries
    output_file = 'backend_jobs_email_array.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(unique_entries, f, indent=2, ensure_ascii=False)
    print(f"\nSaved all entries to {output_file}")
    
    # Save by level
    by_level = {
        'junior': junior_entries,
        'medium': medium_entries,
        'senior': senior_entries,
        'all': unique_entries,
        'summary': {
            'total': len(unique_entries),
            'junior': len(junior_entries),
            'medium': len(medium_entries),
            'senior': len(senior_entries),
            'created_at': datetime.now().isoformat()
        }
    }
    
    with open('backend_jobs_by_level.json', 'w', encoding='utf-8') as f:
        json.dump(by_level, f, indent=2, ensure_ascii=False)
    print("Saved entries by level to backend_jobs_by_level.json")
    
    # Print summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(f"Total email entries: {len(unique_entries)}")
    print(f"Unique companies: {len(set(e['company_name'] for e in unique_entries))}")
    print(f"Entries with apply links: {len([e for e in unique_entries if e.get('apply_link')])}")
    print("="*70)
    
    # Show samples
    if unique_entries:
        print("\nSample entries (first 5):")
        for i, entry in enumerate(unique_entries[:5], 1):
            print(f"\n{i}. To: {entry['to']}")
            print(f"   Company: {entry['company_name']}")
            print(f"   Position: {entry['job_title']}")
            print(f"   Level: {entry['job_level_display']}")
            print(f"   Apply: {entry['apply_link']}")

if __name__ == "__main__":
    main()

