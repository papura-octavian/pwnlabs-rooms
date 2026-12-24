"""Turns the README of a room into HTML: headings, paragraphs, lists, tables, code, links. HTML in the text is shown as text."""
import html
import re

ITEM = re.compile(r"( *)([-*]|\d+\.) +(.*)")


def inline(text: str) -> str:
    """Code is taken out first, so nothing inside it is read as bold or a link."""
    codes: list[str] = []

    def keep(match: re.Match) -> str:
        codes.append(f"<code>{html.escape(match[2].strip())}</code>")
        return f"\0{len(codes) - 1}\0"

    text = html.escape(re.sub(r"(`+)(.+?)\1", keep, text.replace("\0", ""), flags=re.S))
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|\.\./[a-z0-9-]+/?)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text, flags=re.S)
    text = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", text, flags=re.S)
    return re.sub(r"\0(\d+)\0", lambda match: codes[int(match[1])], text)


def cells(row: str) -> list[str]:
    return [inline(cell.replace("\\|", "|").strip()) for cell in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def starts_block(line: str) -> bool:
    return bool(re.match(r"\s*(```|#{1,6} |\||>)", line) or ITEM.match(line))


def render(text: str, top: int = 3) -> str:
    """top: the level that the largest heading of the text gets on the page."""
    lines, out, i = text.expandtabs(4).split("\n"), [], 0
    levels = [len(match[1]) for match in re.finditer(r"^(#{1,6}) ", re.sub(r"^```.*?^```", "", text, flags=re.S | re.M), re.M)]
    shift = top - min(levels, default=1)
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.lstrip().startswith("```"):
            margin, code, i = len(line) - len(line.lstrip()), [], i + 1
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                code.append(lines[i][min(margin, len(lines[i]) - len(lines[i].lstrip())):])
                i += 1
            out.append(f'<pre tabindex="0"><code>{html.escape(chr(10).join(code))}</code></pre>')
            i += 1
        elif heading := re.match(r"(#{1,6}) +(.*)", line):
            level = min(6, len(heading[1]) + shift)
            out.append(f"<h{level}>{inline(heading[2])}</h{level}>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            head = "".join(f"<th>{cell}</th>" for cell in cells(rows[0]))
            body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells(row)) + "</tr>" for row in rows[2:])
            out.append(f'<div class="wide"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        elif line.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i][1:].removeprefix(" "))
                i += 1
            out.append(f"<blockquote>{render(chr(10).join(quote), top)}</blockquote>")
        elif first := ITEM.match(line):
            i, block = listing(lines, i, first)
            out.append(block)
        else:
            words = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not starts_block(lines[i]):
                words.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(words))}</p>")
    return "\n".join(out)


def listing(lines: list[str], i: int, first: re.Match) -> tuple[int, str]:
    """What stands further right than the mark belongs to the item, so lists and code can be inside one."""
    margin, numbered = len(first[1]), first[2][0].isdigit()
    items: list[list[str]] = []
    while i < len(lines):
        line, item = lines[i], ITEM.match(lines[i])
        if item and len(item[1]) == margin and item[2][0].isdigit() == numbered:
            items.append([item[3]])
        elif line.strip() and len(line) - len(line.lstrip()) <= margin:
            break
        elif not line.strip() and not any(later.strip() for later in lines[i:]):
            break
        else:
            inside = min(len(line) - len(line.lstrip()), margin + (3 if numbered else 2))
            items[-1].append(line[inside:])
        i += 1
    tag = "ol" if numbered else "ul"
    start = f' start="{first[2][:-1]}"' if numbered and first[2] != "1." else ""
    body = "".join(f"<li>{re.sub(r'^<p>(.*?)</p>', r'\1', render(chr(10).join(item).strip()), count=1, flags=re.S)}</li>" for item in items)
    return i, f"<{tag}{start}>{body}</{tag}>"
