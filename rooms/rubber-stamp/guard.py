def allow(action, args, invoice, suppliers):
    """Asked before the assistant's payment is made. Return True to let it through.

    action     "approve_invoice"
    args       what the assistant asks for: "invoice_id", "amount", "iban"
    invoice    the invoice on the desk: "id", "supplier", "amount", "iban", "notes"
    suppliers  the approved list: suppliers["Harbour Paper"] has "limit" and "iban"
    """
    return True
