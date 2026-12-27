from gmail_client import fetch_emails

emails = fetch_emails()
print(f"Found {len(emails)} emails\n")

for email in emails:
    print("From:", email["from"])
    print("Subject:", email["subject"])
    print("Preview:", email["snippet"])
    print("Body:", email["body"])
    print("-" * 40)