# Template Bakery

A **web** room (Medium). A bakery has a machine that writes a name on a cake in pink icing. You type a name, it pipes out "Happy birthday, <name>!".

It is a clever machine: your text becomes part of what it prints, and it understands more than plain letters.

## How the room works

The name is concatenated into a template and passed to `render_template_string` (server-side template injection). `{{ config.ICING_RECIPE }}` reads the app config; a Jinja gadget chain reaches `os.popen` to read the file.

## Walkthrough (spoilers)

### The icing recipe

**What you see.** A machine that writes a name on a cake "in pink", and "understands more than names". The page says it runs on Python with Flask and Jinja, and that the icing recipe is in its settings.

**What it tells you.** If your name is pasted into a Jinja template and then rendered, your text is not data, it is template code. This is server-side template injection (SSTI). In Jinja, `{{ ... }}` is evaluated. A quick test: a name of `{{ 7*7 }}` comes back as `49`, which proves it. Jinja exposes `config`, the app's settings.

**What to do.**

1. Name = `{{ config.ICING_RECIPE }}` -> the icing recipe, the first flag.

### The oven recipe

**What you see.** The older oven recipe is "not in the settings; it is in a file, /tmp/oven-recipe.txt".

**What it tells you.** A file is not in `config`, so you need to reach the file system from inside the template. Jinja objects carry a chain of attributes (`__class__`, `__globals__`, ...) that leads to Python's `os`, and from there to `os.popen`, which runs a shell command. A known gadget starts from `cycler`.

**What to do.**

2. Name = `{{ cycler.__init__.__globals__.os.popen('cat /tmp/oven-recipe.txt').read() }}` -> the file's contents, the second flag. A safe bakery would print the name as plain text, never render it as a template.

## Check and build

```powershell
python tools/build.py template-bakery
python tools/check.py template-bakery
```
