import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from typing import Optional, Literal
from pydantic import BaseModel, Field
from inventory import load_inventory

class ItemMovement(BaseModel):
    item_name: str = Field(
        description="The inventory item, written EXACTLY as one of the inventory names provided. "
                    "Fix spelling mistakes, e.g. 'wekkding road' means 'Welding rod'."
    )
    quantity: int = Field(
        description="How many units moved, as a whole number, in the item's unit (e.g. packs for Welding rod)."
    )
    movement_type: Literal["taken", "returned", "restocked"] = Field(
        description="'taken' = removed from storage. "
                    "'returned' = brought back after being taken earlier. "
                    "'restocked' = new stock bought and added."
    )


class StockReport(BaseModel):
    movements: list[ItemMovement] = Field(
        description="Every item movement mentioned in the email. One entry per item. Empty list if none."
    )
    needs_clarification: bool = Field(
        description="True if ANY item, quantity or movement type is unclear or ambiguous. "
                    "Do not guess. For example, 'brought' could mean bought or brought back."
    )
    clarification_question: Optional[str] = Field(
        description="A short, polite question to ask the sender, only if needs_clarification is true."
    )

load_dotenv()

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
structured_llm = llm.with_structured_output(StockReport)

def format_item_list(inventory):
    return "\n".join(f"- {name} (unit: {info['unit']})" for name, info in inventory.items())


prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You read inventory emails for a storage warehouse and extract every stock movement.\n\n"
     "Valid inventory items (use these names EXACTLY):\n{items}\n\n"
     "If any item, quantity or movement type is unclear, set needs_clarification to true "
     "and write a short question that quotes the unclear phrase...Never guess."),
    ("human", "Email from: {sender}\n\n{body}")
])


def extract_stock_report(sender, body):
    inventory = load_inventory()
    chain = prompt | structured_llm
    return chain.invoke({
        "items": format_item_list(inventory),
        "sender": sender,
        "body": body,
    })