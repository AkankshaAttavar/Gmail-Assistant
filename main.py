from gmail_client import fetch_emails, create_draft_reply, mark_processed, build_query
from llm import extract_stock_report
from inventory import process_report, load_inventory, get_low_stock
from replies import build_confirmation, build_clarification, build_problem_reply


def main():
   # print(build_query())
    emails = fetch_emails()
    print(f"Found {len(emails)} new emails\n")

    for email in emails:
        report = extract_stock_report(email["from"], email["body"])
        success, problems = process_report(report, email["from"], email["id"])

        if success:
            body = build_confirmation(report, load_inventory())
            status = "Stock updated"
        elif report.needs_clarification:
            body = build_clarification(report, email["body"])
            status = "Asked for clarification"
        else:
            body = build_problem_reply(problems, email["body"])
            status = "Problem reported"

        create_draft_reply(email["from"], email["subject"], body, email["thread_id"], email["message_id"])
        mark_processed(email["id"])
        print(f"{email['subject']}: {status} (draft created)")

    low = get_low_stock(load_inventory())
    if low:
        print("\n⚠ Low stock:")
        for item in low:
            print("  -", item)



if __name__ == "__main__":
    main()
