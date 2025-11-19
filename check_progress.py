#!/usr/bin/env python3
"""
Quick script to check scraping progress
"""

import json
import os

def check_progress():
    # Check if output files exist
    if os.path.exists('companies_with_emails.json'):
        with open('companies_with_emails.json', 'r', encoding='utf-8') as f:
            results = json.load(f)
        
        total = len(results)
        with_emails = sum(1 for r in results if r.get('emails'))
        with_job_portals = sum(1 for r in results if r.get('job_portals'))
        total_emails = sum(len(r.get('emails', [])) for r in results)
        
        print("="*60)
        print("SCRAPING PROGRESS")
        print("="*60)
        print(f"Companies processed: {total}/254")
        print(f"Companies with emails: {with_emails}")
        print(f"Companies with job portals: {with_job_portals}")
        print(f"Total emails found: {total_emails}")
        print(f"Progress: {(total/254)*100:.1f}%")
        print("="*60)
        
        # Show last few companies processed
        if results:
            print("\nLast 5 companies processed:")
            for r in results[-5:]:
                email_count = len(r.get('emails', []))
                print(f"  - {r['company_name']}: {email_count} email(s)")
    else:
        print("Scraping has not started yet or output file not created.")
    
    # Check if process is still running
    import subprocess
    result = subprocess.run(['pgrep', '-f', 'scrape_jobs_and_emails.py'], 
                          capture_output=True, text=True)
    if result.returncode == 0:
        print("\n✓ Scraping process is still running...")
    else:
        print("\n✗ Scraping process is not running (may have completed or stopped)")

if __name__ == "__main__":
    check_progress()

