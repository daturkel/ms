---
summary: What ms does, installing it, and a first book from start to finish.
---
# Getting started

ms is a command-line tool that compiles a folder of markdown files into a book. You write one file per chapter. ms builds an HTML book you can read in a browser, a Word manuscript in standard submission format, a single markdown file, word counts, an outline and a list of your notes to yourself.

A small book looks like this:

```
my-novel/
  ms.toml              settings: title, author, and so on
  chapters/
    1-arrival.md
    2-the-letter.md
  front/               optional: dedication, epigraph
  back/                optional: about the author
  build/               what ms makes; safe to delete
```

Your files are the only source. Everything in `build/` is regenerated from them, so don’t edit anything there. One command changes your own files, `ms lint --fix`, and it takes a backup first.

This manual is itself an ms book, built from the [`demo/` folder](https://github.com/daturkel/ms/tree/main/demo) in the `chapters` layout.

## Install

ms needs Python 3.11 or newer. The package on PyPI is `ms-manuscript` and the command is `ms`.

```sh
uv tool install ms-manuscript     # or: pipx install ms-manuscript
ms --version
```

To upgrade later, run `uv tool upgrade ms-manuscript` or `pipx upgrade ms-manuscript`.

## Create a book

```sh
mkdir my-novel && cd my-novel
ms init
```

`ms init` writes `ms.toml`, with the title taken from the folder name, and `chapters/1-first-chapter.md`, which holds only a heading. It also makes empty `front/` and `back/` folders. It refuses to run if `ms.toml` already exists.

Open `ms.toml` and add your name:

```toml
title  = "My Novel"
author = "Ines Marrow"
```

## Write and preview

Start the preview, then write:

```sh
ms watch --open
```

Your browser opens on the book. Each time you save a chapter, ms rebuilds and the page reloads. Press Ctrl-C to stop.

To add a chapter, make another file with the next number, such as `chapters/2-the-letter.md`, and give it a heading:

```markdown
# The letter

It had been under the door since morning.
```

## Build

```sh
ms build
```

This writes three files to `build/`: `my-novel.md`, `my-novel.html` and `my-novel-stats.md`. The HTML file has its styles and scripts inside it, so you can email it or open it on another computer as it is. For a Word manuscript, run `ms build docx`.

Run `ms` from the book’s folder. To work on a book from somewhere else, put `--root` before the command: `ms --root ~/my-novel build`.
