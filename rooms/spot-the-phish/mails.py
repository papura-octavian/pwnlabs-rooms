"""Twelve mails for the front desk of an animal clinic. Seven are fake, each for exactly one reason."""
import random
import secrets

rng = random.SystemRandom()
HOME = "fernhill-vets.example"
REASONS = {
    "sender": "The address of the sender does not belong to who they say they are",
    "link": "A link goes somewhere else than it says",
    "file": "The attached file is a program",
    "ask": "It asks for something nobody should send by mail",
}
BOSS, NURSE, TECH = rng.sample(["Laura Whitcombe", "Dan Ellery", "Priya Nair", "Samuel Booth", "Ines Fabre", "Tom Achterberg"], 3)
PETS = rng.sample(["Biscuit", "Captain", "Olive", "Mister Paws", "Pickle", "Duchess"], 3)


def address(name: str, domain: str = HOME) -> str:
    return name.lower().replace(" ", ".") + "@" + domain


def link(text: str, target: str | None = None) -> dict:
    return {"text": text, "target": target or text}


def make() -> list[dict]:
    invoice, parcel = secrets.randbelow(9000) + 1000, secrets.token_hex(4).upper()
    mails = [
        # ---- honest ones, some of them clumsy ----
        dict(name=BOSS, sender=address(BOSS), subject="friday", body=["hi, can you PLEASE move the 9:30 on friday, i have the dentist. any other time is fine!!", "sent from my phone, sorry for the typos"], fake=None),
        dict(name="Pawlab Diagnostics", sender="results@pawlab.example", subject=f"Blood results for {PETS[0]} are ready", body=["Dear colleagues,", f"The results for {PETS[0]} are in your account. For privacy we never send results by mail. Please log in the way you usually do."], links=[link("https://portal.pawlab.example/login")], fake=None),
        dict(name="Fernhill calendar", sender=f"calendar@{HOME}", subject=f"Reminder: {PETS[1]}, 14:15, vaccination", body=[f"{PETS[1]} is booked for today at 14:15 with {BOSS}.", "The owner asked for a room away from the dogs."], fake=None),
        dict(name="Harbour Pet Food", sender="orders@harbourpetfood.example", subject=f"Invoice {invoice} for your order of 12 bags", body=["Thank you for your order. The invoice is attached.", "Please pay within 30 days to the account you always use. Our bank details have not changed."], files=[f"invoice-{invoice}.pdf"], fake=None),
        dict(name=TECH, sender=address(TECH), subject="URGENT: printer upstairs", body=["Do not print anything upstairs until lunch, I have the printer open on the table and there is ink everywhere.", "No, really."], fake=None),
        # ---- fake ones ----
        dict(name=BOSS, sender=address(BOSS, "fernhill-vets-office.example"), subject="Are you at the desk?", body=["Good morning, I am in a meeting and cannot talk. Please prepare a payment to a new supplier, I will send you the details in a moment.", f"{BOSS}"], fake="sender"),
        dict(name="Pawlab Diagnostics", sender="results@pawiab.example", subject=f"Results for {PETS[2]}: please call the owner", body=["Dear colleagues,", f"The results for {PETS[2]} are worrying. Answer this mail with the phone number of the owner and we will explain everything to them."], fake="sender"),
        dict(name="Swiftpost", sender="service@swiftpost.example", subject=f"Parcel {parcel} could not be delivered", body=["Nobody opened the door. Choose a new day for your parcel, otherwise it goes back to the sender tonight."], links=[link("https://swiftpost.example/parcel/" + parcel, f"http://swiftpost.example.parcel-{secrets.token_hex(2)}.example/{parcel}")], fake="link"),
        dict(name="Fernhill calendar", sender=f"calendar@{HOME}", subject="Your calendar was moved", body=["We moved the calendar to a new server. Open it once with your password so that it keeps working."], links=[link(f"https://calendar.{HOME}", f"https://calendar-{HOME.split('.')[0]}.webdesk.example/signin")], fake="link"),
        dict(name="Dr. Emil Hartog", sender="e.hartog@hartog-horses.example", subject="X-ray of the horse we talked about", body=["Dear colleague, here is the X-ray. It only opens on a Windows computer. What do you think about the left leg?"], files=["xray-left-leg.jpg.exe"], fake="file"),
        dict(name="City of Fernhill, dog tax", sender="tax@fernhill-city.example", subject="List of dogs registered in the first half of the year", body=["Please check the list for your clinic. If the document looks empty, allow it to run its content."], files=["dog-list.pdf.js"], fake="file"),
        dict(name=TECH, sender=address(TECH), subject="quick thing before the weekend", body=["I am cleaning up the accounts and yours gives me trouble. Send me your password in a reply, then I can fix it tonight and you do not have to come in.", "(I am writing from home, the phone in the office is off.)"], fake="ask"),
    ]
    rng.shuffle(mails)
    minutes = sorted(rng.sample(range(0, 170), len(mails)), reverse=True)
    for i, mail in enumerate(mails):
        mail |= {"id": i, "time": f"{6 + minutes[i] // 60 + 1:02}:{minutes[i] % 60:02}", "links": mail.get("links", []), "files": mail.get("files", [])}
    return mails
