---
summary: Dedications, epigraphs and other short pages before chapter 1 or after the last chapter.
---
# Front and back matter

Pages that are part of the book but not the story go in `front/` and `back/`, next to `chapters/`. They are named like chapters, such as `front/1-dedication.md`. The number orders the files within one folder. Gaps have no effect.

## Kinds of page

Set the kind in [frontmatter](#ch6) at the top of the file.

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

## Where the pages show up

Each page gets its own page in the HTML. The markdown output and the outline include them. They are left out of the word count; the stats table lists them separately and gives an “All text” total.

The manuscript leaves them out, as submissions usually do. To include them, run `ms build docx --matter` or set `docx_matter = true` in `ms.toml`.
