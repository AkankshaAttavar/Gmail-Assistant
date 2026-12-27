import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from config import SPECIAL_SENDERS
from email.message import EmailMessage

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
LABEL_NAME = "inventory-processed"

def get_gmail_service():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def build_query():
    senders = " OR ".join(f"from:{email}" for email in SPECIAL_SENDERS)
    return f"({senders}) -label:{LABEL_NAME}"


def get_header(headers, name):
    for header in headers:
        if header["name"].lower() == name.lower():
            return header["value"]
    return None


def get_body(payload):
    mime_type = payload.get("mimeType")
    data = payload.get("body", {}).get("data")

    if mime_type == "text/plain" and data:
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    for part in payload.get("parts", []):
        text = get_body(part)
        if text:
            return text

    return ""


def fetch_emails():
    service = get_gmail_service()
    query = build_query()

    results = service.users().messages().list(userId="me", q=query).execute()
    messages = results.get("messages", [])

    

    emails = []
    for item in messages:
        msg = service.users().messages().get(userId="me", id=item["id"]).execute()
        # print(msg["payload"]["mimeType"]) - checking if its a list of parts or a plain text
        # print(msg["payload"]["parts"]) - outputs the html part and the text
        headers = msg["payload"]["headers"]

        emails.append({
            "id": msg["id"],
            "thread_id": msg["threadId"],
            "from": get_header(headers, "From"),
            "subject": get_header(headers, "Subject"),
            "snippet": msg["snippet"],
            "body": get_body(msg["payload"]),
            "message_id": get_header(headers, "Message-ID"),
        })
    
    return emails


def create_draft_reply(to, subject, body, thread_id, message_id):
    service = get_gmail_service()

    subject = subject or ""
    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"

    message = EmailMessage()
    message["To"] = to
    message["Subject"] = subject
    message["In-Reply-To"] = message_id
    message["References"] = message_id
    message.set_content(body)

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    draft = service.users().drafts().create(
        userId="me",
        body={"message": {"raw": raw, "threadId": thread_id}}
    ).execute()
    return draft["id"]



def get_or_create_label(service):
    labels = service.users().labels().list(userId="me").execute().get("labels", [])
    for label in labels:
        if label["name"] == LABEL_NAME:
            return label["id"]

    new_label = service.users().labels().create(
        userId="me", body={"name": LABEL_NAME}
    ).execute()
    return new_label["id"]


def mark_processed(msg_id):
    service = get_gmail_service()
    label_id = get_or_create_label(service)
    service.users().messages().modify(
        userId="me", id=msg_id, body={"addLabelIds": [label_id]}
    ).execute()