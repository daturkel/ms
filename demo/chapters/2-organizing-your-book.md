---
summary: Chapter files and titles, front and back matter, summaries and hiding files.
---
# Organizing your book

## Chapters

### File names

A chapter is a file in `chapters/` named with a number, a hyphen and any words you like: `1-arrival.md`, `2-the-letter.md`. The number sets the order. The words are for you and never appear in the book. Leading zeros are allowed, so `007-night.md` is chapter 7. Other `.md` files in the folder, such as `notes.md`, are ignored.

Two files with the same number stop the build. To reorder chapters, rename the files.

### Gaps

Numbering starts at 1. If you skip numbers, each run of missing ones becomes a single placeholder. With files 1, 2 and 9, the book shows “Chapters 3–8” between chapters 2 and 9. A book whose first file is `3-opening.md` starts with a placeholder for chapters 1 and 2.

Placeholders appear in the HTML, the markdown, the stats and the outline, so you can write out of order and see what is left. The manuscript skips them and prints a warning.

### Prologues and epilogues

A file numbered 0, such as `0-prologue.md`, goes before chapter 1. It is otherwise an ordinary chapter. An epilogue is your last chapter with that heading.

### Titles

A chapter’s title is its first `# ` line:

```markdown
# The Lighthouse
```

It can be anything, including `# 3` or `# Chapter Three`, and can use italics or other inline markdown. ms does not add chapter numbers to titles. If you want “Chapter Three”, type it.

A chapter with no `# ` line has no heading in the book. It still starts on a new page. In the contents and the stats it is listed as “Chapter N”, using the file’s number.

## Front and back matter

Pages that are part of the book but not the story go in `front/` and `back/`, next to `chapters/`. They are named like chapters, such as `front/1-dedication.md`. The number orders the files within one folder. Gaps have no effect.

### Kinds of page

Set the kind in [frontmatter](#frontmatter) at the top of the file.

A dedication:

```markdown
---
type: dedication
---
For anyone who has put off writing
by building a tool for writing.
```

An epigraph, with its source in `by`:

```markdown
---
type: epigraph
by: Anne Morrow Lindbergh
---
The sea does not reward those who are too anxious.
```

Dedications and epigraphs keep your line breaks, so put a prose quotation on one line. They have no heading.

A page with no `type` is for anything else. Its lines are joined as in a chapter, and it may have a heading:

```markdown
# About the author

Ines Marrow lives in Port Elwin.
```

A page with a heading is listed in the contents. This manual has a dedication at the front and an “About the author” page at the back.

### Where the pages show up

Each page gets its own page in the HTML. The markdown output and the outline include them. They are left out of the word count; the stats table lists them separately and gives an “All text” total.

The manuscript leaves them out, as submissions usually do. To include them, run `ms build docx --matter` or set `docx_matter = true` in `ms.toml`.

## Frontmatter

A file may start with a block of YAML called frontmatter. It sits between two `---` lines, and the first of them must be the first line of the file.

```markdown
---
summary: Ines finds the lighthouse key and the first locked door.
pov: Ines
status: second draft
---
# The Lighthouse
```

Frontmatter is never printed and never counted. ms reads `summary` and `hidden` in any file, plus `type` and `by` in [front and back matter](#front-and-back-matter). Other keys, like `pov` and `status` above, are ignored, so you can record what you like.

A value that contains a colon followed by a space needs quotes: `summary: "The key: where it was."` A chapter that opens with a scene break is not mistaken for frontmatter.

### Summaries

`summary` describes a chapter in the [outline](#outline). Without one, the outline shows the chapter’s first sentence in italics.

### Hiding a file

```markdown
---
hidden: true
---
```

A hidden chapter or page is left out of the HTML, the markdown, the manuscript and the word count. No placeholder takes its place, and the other chapters keep their numbers. The stats and the outline still list it, marked “(hidden)”, and `ms lint` still checks it. Delete the line to restore it.
