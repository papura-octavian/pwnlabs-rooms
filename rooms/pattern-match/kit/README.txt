PATTERN MATCH: WHAT IS IN THIS ARCHIVE

You work in the virus lab. A print shop sent you 16 files. You already know which ones are
infected. Your job is to describe each virus so well that a scanner recognises it in files
nobody has looked at yet.

  magpie/      4 files infected with the virus "Magpie"
  cuckoo/      4 files infected with the virus "Cuckoo"
  clean/       8 normal files, without a virus

The files are harmless imitations. Nothing in them can run.


WHAT IS A .PRN FILE?

A print job: the bytes a computer sends to a printer. It is not a text document, so an editor
shows gibberish. That is normal, the file is not broken. Nobody opens these files, we only
compare what is inside.


WHY THE CLEAN FILES?

To avoid false alarms. If your rule says "every file with the word X is infected" and a clean
file also contains X, the scanner blocks a good file. Look for something that is in all four
infected files and that tells them apart from the clean ones.


USEFUL LINUX COMMANDS

  strings FILE           the readable text in a file, one piece per line
  strings -e l FILE      the same for "wide" text, which has a zero byte after every letter
  xxd FILE               every byte of a file, in hexadecimal and as text
  tail -c 100 FILE       only the last 100 bytes; add  | xxd  to read them
  grep -a "word" FILES   which files contain a word, even when they are not text files

Each of them explains itself with --help.


ON WINDOWS?

Use your Kali virtual machine, or install WSL, which is Linux inside Windows. In PowerShell, as
administrator:

  wsl --install

Restart, open "Ubuntu" from the Start menu, then install the two tools that may be missing:

  sudo apt update
  sudo apt install binutils xxd

Your Windows files are under /mnt/c, for example /mnt/c/Users/you/Downloads/samples.
