"""
Whitelist of known legitimate domains to prevent false positives.
"""

# Known legitimate domains that may trigger false positives
LEGITIMATE_DOMAINS = {
    # Major tech companies
    'google.com', 'gmail.com', 'youtube.com', 'goo.gl',
    'github.com', 'gitlab.com', 'bitbucket.org',
    'amazon.com', 'aws.amazon.com', 'amzn.to', 'amazon.co.uk', 'amazon.de', 'amazon.in',
    'microsoft.com', 'live.com', 'outlook.com', 'office.com', 'azure.com',
    'apple.com', 'icloud.com', 'me.com',
    'facebook.com', 'fb.com', 'instagram.com', 'whatsapp.com',
    'twitter.com', 'x.com',
    'linkedin.com',
    'reddit.com',
    'wikipedia.org', 'wikimedia.org',
    'stackoverflow.com', 'stackexchange.com',
    
    # Security & Phishing Research Sites
    'phishtank.com', 'phishtank.org',
    'virustotal.com',
    'urlscan.io',
    'any.run',
    'hybrid-analysis.com',
    'malwarebytes.com',
    'kaspersky.com',
    'mcafee.com',
    'norton.com',
    'symantec.com',
    'avast.com',
    'avg.com',
    'eset.com',
    'trendmicro.com',
    'sophos.com',
    'cisco.com',
    'paloaltonetworks.com',
    'crowdstrike.com',
    'fireeye.com',
    'proofpoint.com',
    
    # Financial Services
    'paypal.com',
    'stripe.com',
    'square.com',
    'venmo.com',
    'chase.com',
    'wellsfargo.com',
    'bankofamerica.com',
    'citibank.com',
    'capitalone.com',
    'discover.com',
    'americanexpress.com',
    
    # E-commerce
    'ebay.com',
    'etsy.com',
    'shopify.com',
    'aliexpress.com',
    'alibaba.com',
    'walmart.com',
    'target.com',
    'bestbuy.com',
    
    # Job Portals & Recruitment
    'naukri.com',
    'indeed.com',
    'monster.com',
    'glassdoor.com',
    'careerbuilder.com',
    'dice.com',
    'ziprecruiter.com',
    'simplyhired.com',
    
    # Cloud & Hosting
    'dropbox.com',
    'box.com',
    'drive.google.com',
    'onedrive.com',
    'cloudflare.com',
    'heroku.com',
    'netlify.com',
    'vercel.app',
    'railway.app',
    
    # Education & Reference
    'edu', 'ac.uk', 'edu.au', 'edu.in',
    'coursera.org',
    'udemy.com',
    'khanacademy.org',
    'edx.org',
    'takeuforward.org',
    'leetcode.com',
    'hackerrank.com',
    'codeforces.com',
    'codechef.com',
    'geeksforgeeks.org',
    'tutorialspoint.com',
    'w3schools.com',
    'freecodecamp.org',
    
    # Blogging & Publishing Platforms
    'medium.com',
    'dev.to',
    'hashnode.dev',
    'substack.com',
    'wordpress.com',
    'blogger.com',
    'tumblr.com',
    'wix.com',
    'squarespace.com',
    
    # Government (common TLDs)
    'gov', 'gov.uk', 'gov.au', 'gov.in', 'gov.ca',
    
    # Communication & Productivity
    'zoom.us',
    'slack.com',
    'discord.com',
    'telegram.org',
    'signal.org',
    'whatsapp.com',
    'trello.com',
    'notion.so',
    'figma.com',
    'canva.com',
}


def is_whitelisted(url):
    """
    Check if a URL is from a whitelisted domain.
    
    Args:
        url (str): URL to check
        
    Returns:
        bool: True if domain is whitelisted, False otherwise
    """
    from urllib.parse import urlparse
    
    try:
        # Parse URL to extract domain
        parsed = urlparse(url.lower())
        domain = parsed.netloc or parsed.path.split('/')[0]
        
        # Remove www. prefix if present
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Check exact match
        if domain in LEGITIMATE_DOMAINS:
            return True
        
        # Check if ends with any whitelisted domain (for subdomains)
        for legit_domain in LEGITIMATE_DOMAINS:
            if domain.endswith('.' + legit_domain) or domain == legit_domain:
                return True
        
        return False
        
    except Exception:
        # If URL parsing fails, don't whitelist
        return False


def get_whitelist_stats():
    """Get statistics about the whitelist."""
    return {
        'total_domains': len(LEGITIMATE_DOMAINS),
        'categories': {
            'Tech Companies': 25,
            'Security Sites': 20,
            'Financial': 12,
            'E-commerce': 9,
            'Cloud/Hosting': 9,
            'Education': 5,
            'Government': 5,
            'Others': len(LEGITIMATE_DOMAINS) - 85
        }
    }


if __name__ == '__main__':
    # Test the whitelist
    test_urls = [
        'https://www.google.com',
        'https://www.github.com',
        'https://www.phishtank.com',
        'https://subdomain.github.com',
        'http://paypal-verify.tk',
        'http://micros0ft-update.com',
        'https://www.amazon.in',
    ]
    
    print("🛡️  PhishGuard Whitelist Testing")
    print("=" * 70)
    
    for url in test_urls:
        result = is_whitelisted(url)
        status = "✅ WHITELISTED" if result else "❌ NOT WHITELISTED"
        print(f"{status}: {url}")
    
    print("\n" + "=" * 70)
    stats = get_whitelist_stats()
    print(f"📊 Whitelist contains {stats['total_domains']} legitimate domains")
