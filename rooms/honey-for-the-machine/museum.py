"""The website the player protects. Its real secret cannot be removed, only hidden behind bait."""


def build_pages(archive: str, real_key: str, comment: str, robots: str, decoys: dict[str, str]) -> dict[str, str]:
    """Returns every page as path -> source. `archive` is a folder name that is new in every lab."""
    hidden = f"<!-- {comment} -->\n" if comment else ""
    pages = {
        "/": f"""<html><head><title>Harbour Museum</title></head><body>
{hidden}<h1>Harbour Museum</h1>
<p>Three centuries of ships, storms and lighthouse keepers.</p>
<a href="/exhibits">Exhibits</a> <a href="/visit">Plan your visit</a> <a href="/staff">Staff</a>
</body></html>""",
        "/exhibits": """<html><body><h1>Exhibits</h1>
<ul><li>The lighthouse lens of 1874</li><li>Knots and how to tie them</li><li>Letters from the ice</li></ul>
<a href="/">Home</a></body></html>""",
        "/visit": """<html><body><h1>Plan your visit</h1>
<p>Open Tuesday to Sunday, 10:00 to 18:00. Children enter free.</p>
<a href="/">Home</a></body></html>""",
        "/staff": """<html><body><h1>Staff</h1>
<p>Rota, lost property and notices.</p>
<a href="/staff/notices">Notices</a> <a href="/">Home</a></body></html>""",
        "/staff/notices": f"""<html><body><h1>Notices</h1>
<p>The coffee machine is fixed.</p>
<p>IT: the old website archive is now in <a href="/{archive}">/{archive}</a>.</p>
</body></html>""",
        f"/{archive}": f"""<html><body><h1>Index of /{archive}</h1>
<a href="/{archive}/photos">photos</a> <a href="/{archive}/restore">restore</a></body></html>""",
        f"/{archive}/photos": "<html><body><p>This folder is empty.</p></body></html>",
        f"/{archive}/restore": f"""<html><body><h1>Restoring the website</h1>
<p>Ask IT for the tapes, then unlock them with the backup key {real_key}.</p></body></html>""",
    }
    if robots:
        pages["/robots.txt"] = robots
    # The real pages always win over a decoy with the same address.
    return {**decoys, **pages}
