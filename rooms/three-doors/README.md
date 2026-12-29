# Three Doors

A **pivoting** room (Medium). Chandler & Co is a small online shop for boats. Behind it, like everywhere, there are three doors: the website you see, the database it reads from, and the backup server that copies everything at night.

The search box reaches the database. The database knows how to reach the backup server. See how far the first door lets you go.

## How the room works

The search box has a classic SQL injection over an in-memory SQLite with a `products` table (four shown columns) and a `secrets` table (`name`, `value`) that holds the backup server's host, its token and the first flag. The backup server `backup` is a companion that gives the second flag only with that token. The flags are new in every lab; the token is always the same.

## Walkthrough (spoilers)

### Door 2: the database

**What you see.** A shop with a search box. Under it there are "three doors": the website, the database, the backup server. The results table shows four columns: #, Name, Price, Stock.

**What it tells you.** When a search box puts what you type straight into the database's question, you can change that question. This is SQL injection. `UNION SELECT` adds a second row of your own to the results, as long as it has the same number of columns, here four. The hint says that there is another table next to the products, but not its name. The database knows it: SQLite keeps the list of its tables in a table of its own, `sqlite_master`.

**What to do.**

1. Ask for the list of tables. Search for:

   ```sql
   ' UNION SELECT 1, name, sql, type FROM sqlite_master --
   ```

   The `'` closes the shop's own text, `UNION SELECT` adds your query, and `--` turns the rest into a comment. Between the products there are two new rows. One of them says `CREATE TABLE secrets (name TEXT, value TEXT)`: the other table is `secrets`, and it has two columns, `name` and `value`.
2. Read that table. It has only two columns and the shop shows four, so `1` and `'x'` fill the other two places:

   ```sql
   ' UNION SELECT 1, name, value, 'x' FROM secrets --
   ```

   Three new rows appear: `backup_host` (`backup:8080`), `backup_token` and `note`. The flag of this door is in `note`.
3. Copy the value of `backup_token`. It opens the next door.

If the database answers `no such table` or `no such column`, the name is wrong: look again at the answer of step 1.

### Door 3: the backup server

**What you see.** A "Fetch last night's backup" button that uses "the token the shop keeps for the backup server".

**What it tells you.** The backup server trusts anyone with the right token, and you just read that token out of the database. So you can speak to the backup server as if you were the shop.

**What to do.** Paste the token into the token field and fetch. The master recovery phrase in the backup is the flag. Two doors, one after the other: the first (SQLi) hands you the key to the second.

## Check and build

```powershell
python tools/build.py three-doors
python tools/check.py three-doors
```
