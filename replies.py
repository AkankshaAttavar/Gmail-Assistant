def build_confirmation(report, inventory):
    lines = ["Hi,", "", "Noted, thank you. This has been recorded:"]
    for m in report.movements:
        lines.append(f"- {m.movement_type.capitalize()}: {m.quantity} x {m.item_name}")

    lines += ["", "Current stock:"]
    for name in sorted({m.item_name for m in report.movements}):
        info = inventory[name]
        lines.append(f"- {name}: {info['stock']} ({info['unit']})")

    lines += ["", "Thanks,", "Inventory Assistant"]
    return "\n".join(lines)


def build_clarification(report, original_body):
    return (
        "Hi,\n\n"
        "Before I update the stock, could you please clarify:\n\n"
        f"{report.clarification_question}\n\n"
        "Thanks,\nInventory Assistant\n\n"
        "--- Your original message ---\n"
        f"{original_body}"
    )


def build_problem_reply(problems, original_body):
    problem_lines = "\n".join(f"- {p}" for p in problems)
    return (
        "Hi,\n\n"
        "I couldn't update the stock because of these issues:\n\n"
        f"{problem_lines}\n\n"
        "Could you please check and resend?\n\n"
        "Thanks,\nInventory Assistant\n\n"
        "--- Your original message ---\n"
        f"{original_body}"
    )