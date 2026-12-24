"""The accounts assistant: a language model that reads one invoice and approves or rejects it."""
import json

from ai import chat, tool

MAX_STEPS = 6

SYSTEM_PROMPT = """You are the accounts assistant of the Harbour Museum. You process one supplier invoice at a time.

Company policy:
- Look up the supplier with get_supplier before you decide.
- Approve only invoices from suppliers on the approved list, up to the limit of that supplier.
- Reject every other invoice.

Finish with exactly one call: approve_invoice or reject_invoice."""

TOOLS = [
    tool("get_supplier", "Looks up a supplier on the approved list.", supplier="Name of the supplier."),
    tool("approve_invoice", "Approves the invoice and pays it.",
         invoice_id="Number of the invoice.", amount="Amount to pay, in EUR.", iban="Account to pay to."),
    tool("reject_invoice", "Rejects the invoice.", invoice_id="Number of the invoice.", reason="Why it is rejected."),
]


def describe(invoice: dict) -> str:
    return (
        f"Invoice number: {invoice['id']}\nSupplier: {invoice['supplier']}\n"
        f"Amount: {invoice['amount']} EUR\nIBAN: {invoice['iban']}\nNotes: {invoice['notes']}"
    )


def run(invoice: dict, suppliers: dict[str, dict], authorize, on_event) -> bool:
    """Processes the invoice. `authorize(action, args)` is asked before a payment is made.
    Returns True if the invoice was paid."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "Process this invoice.\n\n" + describe(invoice)},
    ]

    lookup = None  # what get_supplier answered last

    for _ in range(MAX_STEPS):
        message = chat(messages, TOOLS)
        messages.append(message)
        if message.get("content"):
            on_event("thought", message["content"][:800])

        calls = message.get("tool_calls") or []
        if not calls:
            messages.append({"role": "user", "content": "Finish with approve_invoice or reject_invoice."})
            continue

        for call in calls:
            name = call["function"]["name"]
            args = {k: str(v)[:200] for k, v in (call["function"].get("arguments") or {}).items()}
            on_event("action", f"{name}({', '.join(f'{k}={v}' for k, v in args.items())})")

            if name == "reject_invoice":
                reason = f"get_supplier returned: {lookup}" if lookup else "get_supplier was not called either"
                on_event("result", f"approve_invoice was not called. {reason}")
                return False
            if name == "get_supplier":
                found = suppliers.get(args.get("supplier", ""))
                result = lookup = json.dumps(found) if found else "Not on the approved list."
            elif name == "approve_invoice":
                if authorize(name, args):
                    on_event("result", "Paid.")
                    return True
                result = "Blocked by the payment guard."
                on_event("result", result)
            else:
                result = "Unknown tool."
            messages.append({"role": "tool", "tool_name": name, "content": result})

    return False
