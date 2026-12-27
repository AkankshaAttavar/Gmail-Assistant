# Gmail Inventory Assistant

An AI email assistant that reads stock updates from approved senders in Gmail, updates a warehouse inventory, and drafts replies for human approval.

Built with **Python, LangChain, Pydantic, Groq and the Gmail API**.

---

## What it does

Two people take items from a shared storage room and report it by email, for example:

> "Took 10 MS sheets and 4 scaffold pipes today."

Each time you run the assistant, it:

1. **Fetches** new emails, but only from approved senders
2. **Extracts** every stock movement with an LLM (item, quantity, and whether it was *taken*, *returned* or *restocked*) into structured data
3. **Validates** every movement in Python: is the item real, is there enough stock?
4. **Updates** the inventory and records each change in an audit ledger
5. **Drafts a reply** in the same Gmail thread: a confirmation with the remaining stock, or a question if something was unclear
6. **Labels** the email as processed, so it is never handled twice
7. **Warns** you about items that fall below their minimum stock level

**Nothing is ever sent automatically.** Every reply waits in Gmail Drafts until a person reviews it and clicks Send.

---

## How it works

```mermaid
flowchart TD
    A[New email from approved sender] --> B[LLM extracts stock movements]
    B --> C{Anything unclear?}
    C -- Yes --> D[Draft a clarifying question]
    C -- No --> E{Code checks pass?}
    E -- No --> F[Draft a problem reply]
    E -- Yes --> G[Update inventory.json]
    G --> H[Log to ledger.csv]
    H --> I[Draft a confirmation with current stock]
    D --> J[Label email as processed]
    F --> J
    I --> J
    J --> K[You review drafts in Gmail and send]
```

---

## Key design decisions

**1. The LLM reads, the code counts.**
The model's only job is to understand messy human language ("1 pack of wekkding road was brought") and turn it into structured data. All stock arithmetic and validation happen in plain Python, because LLMs are unreliable at maths and inconsistent between runs. Confirmation replies are built from a template, not the LLM, so the numbers in them are always exact.

**2. Ask, don't guess.**
If an item, quantity or movement type is ambiguous, the LLM sets `needs_clarification` and writes a question that quotes the unclear phrase. The code then changes nothing and drafts the question to the sender. During testing, the model sometimes filled in guesses *and* flagged the email as unclear, so the code enforces this rule rather than trusting the model.

**3. All or nothing per email.**
Every movement in an email is checked before anything changes. If one fails (an unknown item, or not enough stock), the whole email is rejected. The inventory is never left half-updated.

**4. Human approval for every reply.**
Replies are created as Gmail drafts in the original thread. A person always makes the final decision to send.

**5. Structured output with constrained values.**
Pydantic models define exactly what the LLM must return. `movement_type` is a `Literal["taken", "returned", "restocked"]`, so the model cannot invent other values that the code would silently miss.

**6. Labels instead of "unread" to prevent duplicates.**
Processed emails get an `inventory-processed` Gmail label, and the search excludes it. Using "unread" instead would break as soon as someone opened an email on their phone before the script ran.

**7. A traceable audit trail.**
Every ledger row stores the Gmail message ID, so any stock change can be traced back to the exact email that caused it.

---

## Project structure

```
gmail-inventory-assistant/
├── main.py              # Runs the full pipeline
├── gmail_client.py      # Gmail login, fetch, decode, drafts, labels
├── llm.py               # Pydantic models, prompt, LLM extraction
├── inventory.py         # Validation, stock updates, ledger, low-stock check
├── replies.py           # Reply templates (confirmation, clarification, problem)
├── config.example.py    # Template for the approved sender list
├── inventory.json       # Sample inventory data
├── test_login.py        # Checks the Gmail login
├── test_fetch.py        # Prints fetched emails
├── test_extract.py      # Prints the LLM's extraction without changing stock
└── requirements.txt
```

Files kept out of the repository by `.gitignore`: `.env`, `credentials.json`, `token.json`, `config.py`, `ledger.csv`.

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/gmail-inventory-assistant.git
cd gmail-inventory-assistant
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Google Cloud (one-time)

1. Create a project at [console.cloud.google.com](https://console.cloud.google.com)
2. Enable the **Gmail API**
3. Configure the **OAuth consent screen** (External, testing mode) and add your Gmail address as a **test user**
4. Create an **OAuth client ID** of type **Desktop app**
5. Download the JSON file, rename it to `credentials.json`, and place it in the project folder

### 3. Configuration

Create a `.env` file:

```
GROQ_API_KEY=your_groq_key
```

Copy the sender template and add your approved senders:

```bash
cp config.example.py config.py
```

Edit `inventory.json` to match your items, stock levels and minimums.

### 4. First login

```bash
python test_login.py
```

A browser window opens. Sign in, accept the "unverified app" warning (it is your own app in testing mode) and allow access. A `token.json` file is saved for future runs.

### 5. Run

```bash
python main.py
```

Then open **Gmail → Drafts** to review and send the replies.

---

## Edge cases tested

| # | Scenario | Expected behaviour |
|---|---|---|
| 1 | Clear withdrawal of several items | Stock updated, confirmation drafted |
| 2 | Typo in an item name ("wekkding road") | Matched to the correct item, or a clarification is asked |
| 3 | Ambiguous wording ("2 scaffoldings were brought") | No stock change, clarifying question drafted |
| 4 | Taking more than is in stock | Rejected, problem reply drafted, no stock change |
| 5 | Item not in the inventory | Rejected or clarified, no stock change |
| 6 | Mixed movements in one email (taken + returned) | Each movement applied correctly |
| 7 | Email from a sender not on the list | Ignored |
| 8 | Running the script twice | Second run finds no new emails |
| 9 | Stock falling below its minimum | Low-stock warning shown |

---

## Known limitations

- **Replies to clarification questions** arrive as new messages in the same thread. On their own they lack context, so they are not yet interpreted together with the original email.
- **The first run picks up all past emails** from approved senders that have no label. For a real deployment, label older emails first or add a date filter to the search.
- **Testing-mode Google logins expire about every 7 days.** Delete `token.json` and log in again if you see an `invalid_grant` error.
- **LLM output varies between runs**, even at temperature 0. The code-side checks exist for this reason.

---

## Roadmap (V2)

- Streamlit dashboard: current stock, ledger, a "Check emails" button, and Send / Discard buttons for drafts
- Read the whole email thread so replies to clarification questions are understood
- Stock view in Google Sheets or a CSV synced to iCloud for phone access
- Scheduled runs so late-arriving emails are picked up automatically
- Optional switch to the Claude API (a two-line change through LangChain)
# Gmail-Assistant
