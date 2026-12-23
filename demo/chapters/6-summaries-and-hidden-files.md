---
summary: The frontmatter block at the top of a file, the summaries used in the outline, and hiding a chapter.
---
# Summaries and hidden files

A file may start with a block of YAML called frontmatter. It sits between two `---` lines, and the first of them must be the first line of the file.

```markdown
---
summary: Ines finds the lighthouse key and the first locked door.
pov: Ines
status: second draft
---
# The Lighthouse
```

Frontmatter is never printed and never counted. ms reads `summary` and `hidden` in any file, plus `type` and `by` in [front and back matter](#ch5). Other keys, like `pov` and `status` above, are ignored, so you can record what you like.

A value that contains a colon followed by a space needs quotes: `summary: "The key: where it was."` A chapter that opens with a scene break is not mistaken for frontmatter.

## Summaries

`summary` describes a chapter in the [outline](#ch11). Without one, the outline shows the chapter’s first sentence in italics.

## Hiding a file

```markdown
---
hidden: true
---
```

A hidden chapter or page is left out of the HTML, the markdown, the manuscript and the word count. No placeholder takes its place, and the other chapters keep their numbers. The stats and the outline still list it, marked “(hidden)”, and `ms lint` still checks it. Delete the line to restore it.
