---
summary: Finding problems with lint, curling quotes, taking snapshots and deleting the build folder.
---
# Checking and backups

## Lint

```sh
ms lint
```

`ms lint` lists problems and changes nothing. It checks for:

- a chapter with no text apart from its heading
- straight and curly quotes mixed in a chapter, or between chapters
- a scene break directly under a line of text
- double spaces between words
- a `TODO` or `FIXME` in the text
- a note that would be printed because it is inside a list or quotation

Code is ignored. The exit status is 1 if there is anything to report, so you can use it in a script.

## Curling quotes

```sh
ms lint --fix
```

This rewrites straight quotes as curly ones in your chapters and front and back matter, after taking a snapshot. It leaves frontmatter, code, HTML and link addresses alone. It does not fix anything else on the list.

It decides which way a quote faces from the characters around it, and can get unusual cases wrong. Look over the changes if your text has many apostrophes at the start of words.

## Snapshots

```sh
ms snapshot
```

This writes a dated zip of the book’s folder to `snapshots/`. It leaves out `build/`, `snapshots/` and `.git`. To restore something, unzip the snapshot elsewhere and copy the file back.

A snapshot is stored next to the book, so it won’t help if you lose the disk. Keep the folder in a synced drive or a git repository as well.

## Cleaning

```sh
ms clean
```

This deletes the output folder. It refuses if `out` in `ms.toml` points to a folder that holds your own files.
