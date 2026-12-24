# Three Doors

A **pivoting** room (Medium). Chandler & Co is a small online shop for boats. Behind it, like everywhere, there are three doors: the website you see, the database it reads from, and the backup server that copies everything at night.

The search box reaches the database. The database knows how to reach the backup server. See how far the first door lets you go.

## How the room works

The search box has a classic SQL injection over an in-memory SQLite with a `products` table (four shown columns) and a `servers` table that holds the backup server's host and token. The backup server `backup` is a companion that gives the flag only with that token. The token is new in every lab.

## Walkthrough (spoilers)

### Door 2: the database

**What you see.** A shop with a search box. Under it there are "three doors": the website, the database, the backup server. The results table shows four columns: #, Name, Price, Stock.

**What it tells you.** When a search box puts what you type straight into the database's question, you can change that question. This is SQL injection. `UNION SELECT` adds a second row of your own to the results, as long as it has the same number of columns, here four. The page even hints there is another table next to the products.

**What to do.**

1. Search for `' UNION SELECT 1, name, value, host FROM servers -- ` (note the space after `--`). The `'` closes the shop's own text, `UNION SELECT` adds your query, `-- ` comments out the rest. A row appears with the backup server's host (`backup:8080`) and its token.
2. Put that token into the backup field and fetch the backup.

### Door 3: the backup server

**What you see.** A "Fetch last night's backup" button that uses "the token the shop keeps for the backup server".

**What it tells you.** The backup server trusts anyone with the right token, and you just read that token out of the database. So you can speak to the backup server as if you were the shop.

**What to do.** Paste the token into the token field and fetch. The master recovery phrase in the backup is the flag. Two doors, one after the other: the first (SQLi) hands you the key to the second.

## Check and build

```powershell
python tools/build.py three-doors
python tools/check.py three-doors
```
