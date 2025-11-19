#!/usr/bin/env python3
"""
Script to scrape tech companies data from GitHub README and save to JSON
"""

import re
import json
import urllib.request
from typing import List, Dict

def fetch_readme_content(url: str) -> str:
    """Fetch the README content from the GitHub raw URL"""
    with urllib.request.urlopen(url) as response:
        return response.read().decode('utf-8')

def parse_company_entry(line: str) -> Dict[str, str] | None:
    """
    Parse a company entry line in the format:
    - [Company Name](https://website) | location, city | description
    """
    # Pattern to match markdown link format: [text](url)
    pattern = r'- \[([^\]]+)\]\(([^\)]+)\) \| ([^|]+) \| (.+)'
    match = re.match(pattern, line)
    
    if match:
        return {
            "name": match.group(1).strip(),
            "website": match.group(2).strip(),
            "location": match.group(3).strip(),
            "description": match.group(4).strip()
        }
    return None

def extract_companies_from_markdown(content: str) -> List[Dict[str, str]]:
    """Extract all company entries from the markdown content"""
    companies = []
    lines = content.split('\n')
    
    # Flag to track if we're in the companies section
    in_companies_section = False
    
    for line in lines:
        # Skip header sections and table of contents
        if line.startswith('## ') and 'A - C' in line:
            in_companies_section = True
            continue
        if line.startswith('## ') and 'Additional Resources' in line:
            break
        
        if in_companies_section and line.strip().startswith('- ['):
            company = parse_company_entry(line.strip())
            if company:
                companies.append(company)
    
    return companies

def main():
    url = "https://raw.githubusercontent.com/mesaugat/tech-companies-in-nepal/refs/heads/main/README.md"
    
    print("Fetching README content...")
    content = fetch_readme_content(url)
    
    print("Parsing company data...")
    companies = extract_companies_from_markdown(content)
    
    print(f"Found {len(companies)} companies")
    
    # Save to JSON file
    output_file = "companies.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(companies, f, indent=2, ensure_ascii=False)
    
    print(f"Data saved to {output_file}")
    
    # Print first few entries as sample
    if companies:
        print("\nSample entries:")
        for i, company in enumerate(companies[:3], 1):
            print(f"{i}. {company['name']} - {company['website']}")

if __name__ == "__main__":
    main()

