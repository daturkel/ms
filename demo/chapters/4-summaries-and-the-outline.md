---
summary: Optional frontmatter, the outline output, and what it does when you leave summaries out.
---
# Summaries and the outline

A chapter file may begin with a block of YAML frontmatter, starting on the very first line of the file:

```markdown
---
summary: Ines finds the lighthouse key and the first locked door.
pov: Ines
---
# The Lighthouse
```

ms reads `summary` and `hidden`, described below. A summary follows YAML rules, so put quotes around a summary that contains a colon. Every other key in a chapter is yours to use for notes such as point of view, setting or status, and ms ignores it. Nothing in the frontmatter reaches any output or the word counts. A chapter that opens with a scene break isn’t mistaken for frontmatter, because the block has to be valid YAML to count.

## Hiding a chapter

```markdown
---
hidden: true
---
```

A hidden chapter is left out of the HTML, the markdown, the manuscript and the word counts, with no placeholder where it was. The outline and stats table still list it, marked as hidden, so you don’t forget it, and `ms lint` still checks it. Other chapters keep their numbers. To bring it back, delete the line. The same key works on front and back matter pages.

The outline is an output like the others, but it isn’t built by default:

```sh
ms build outline
```

That writes `build/<name>-outline.md`: the chapters in order, each with its title, file name, word count and summary, and a single line for each run of missing chapters. A chapter without a `summary:` shows its opening sentence in italics instead. Front and back matter pages are listed where they fall in the book, labelled by type rather than numbered. The outline is therefore useful from the first draft, and the italics show you which summaries you haven’t written yet. To build it every time, add `"outline"` to `outputs` in `ms.toml`.

Here is the start of this book’s own outline:

```markdown
## 1. What ms does

`1-what-ms-does.md` · 235 words

What ms is for, the one-way idea behind it, and how this page was made.

## 2. Install and a first build

`2-install-and-a-first-build.md` · 225 words

Install ms, scaffold a book, build it, and find what it made.
```

A chapter with no summary shows its opening sentence in italics, a chapter with no heading is listed as `(untitled)`, and a run of missing chapters is a single line:

```markdown
## 4. (untitled)

`4-the-letter.md` · 318 words

*The letter had been under the door since morning.*

## 5–8. *not written*
```

The file opens with an italic note saying that it is generated and that edits will be overwritten. It is a view of your book, not a place to change it. To change a summary, edit the chapter’s frontmatter, and to reorder the book, rename the files.
