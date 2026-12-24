---
summary: Choosing outputs, the live preview, and the markdown, stats and outline files.
---
# Building and previewing

## Outputs

| Name | File in `build/` | Contents |
|---|---|---|
| `md` | `<name>.md` | the whole book in one file |
| `html` | `<name>.html` | the book for a browser |
| `stats` | `<name>-stats.md` | word and page counts |
| `outline` | `<name>-outline.md` | chapters with summaries |
| `notes` | `<name>-notes.md` | your writer’s notes |
| `docx` | `<name>.docx` | the manuscript |

`<name>` is the title in lower case with hyphens, so “My Novel” becomes `my-novel`. Set `name` in `ms.toml` to choose another.

```sh
ms build                # the default set: md, html and stats
ms build docx           # one output
ms build html docx      # several
ms build all            # all six
```

To change the default set, list the outputs in `ms.toml`:

```toml
outputs = ["html", "stats", "outline"]
```

## Previewing

```sh
ms watch
```

`ms watch` builds the HTML, serves it on your computer and prints the address. When you save a chapter, a front or back matter page, your template or `ms.toml`, it rebuilds and the page reloads at the same scroll position. An error, such as two chapters with one number, is printed and the preview keeps running.

| Option | Effect |
|---|---|
| `--open` | open the preview in your browser |
| `--port 9000` | use this port. The default is 8000, or the next free one |
| `--interval 2` | check for changes every 2 seconds. The default is 0.5 |

Name other outputs to have them rebuilt too, as in `ms watch html stats`.

Restart `ms watch` after changing `title`, `name` or `out`. The server keeps serving the file it started with.

The preview is served to your own computer only. To read the book on another device, copy the HTML file to it or put it on a web server.

## Markdown

`build/<name>.md` is the book in one file. It starts with the title, author, word count and build time. A comment before each chapter names its file, which helps when you search the long file. Missing chapters are marked.

If two files use the same footnote or link label, ms renames the labels in this file so each points to the right place.

## Stats

`build/<name>-stats.md` is a table with the words and estimated pages for each chapter, and a total. A page is 250 words. Headings and notes are not counted.

```markdown
| Ch | Title | Words | Pages |
|---:|:------|------:|------:|
| 1 | Arrival | 3,120 | 12.5 |
| 2 | The letter | 2,480 | 9.9 |
| 3–8 | *not written* | – | – |
| | **Total** | **5,600** | **22.4** |
```

## Outline

```sh
ms build outline
```

The outline lists the chapters in order, each with its title, file name, word count and summary. It is not in the default set; add `"outline"` to `outputs` to build it every time.

The start of this manual’s outline:

```markdown
## 1. Getting started

`1-getting-started.md` · 403 words

What ms does, installing it, and a first book from start to finish.

## 2. Organizing your book

`2-organizing-your-book.md` · 694 words

Chapter files and titles, front and back matter, summaries and hiding files.
```

A chapter without a `summary` shows its first sentence in italics, so you can tell which you have not written. A chapter without a heading is listed as “(untitled)”.

The outline is regenerated on each build. To change a summary, edit the chapter’s frontmatter.
