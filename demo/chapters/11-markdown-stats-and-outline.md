---
summary: The single markdown file, the word count table and the chapter outline.
---
# Markdown, stats and outline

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
## 1. Introduction

`1-introduction.md` · 211 words

What ms does, what a book looks like on disk, and where to find things in this manual.

## 2. Getting started

`2-getting-started.md` · 250 words

Install ms, create a book, write in it and see it in a browser.
```

A chapter without a `summary` shows its first sentence in italics, so you can tell which you have not written. A chapter without a heading is listed as “(untitled)”.

The outline is regenerated on each build. To change a summary, edit the chapter’s frontmatter.
