from gmail_client import fetch_emails
from llm import extract_stock_report

for email in fetch_emails():
    report = extract_stock_report(email["from"], email["body"])

    print("Subject:", email["subject"])
    for m in report.movements:
        print(f"  {m.movement_type}: {m.quantity} x {m.item_name}")
    print("Needs clarification:", report.needs_clarification)
    print("Question:", report.clarification_question)
    print("-" * 40)