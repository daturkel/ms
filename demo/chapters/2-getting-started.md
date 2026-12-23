---
summary: Install ms, create a book, write in it and see it in a browser.
---
# Getting started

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
