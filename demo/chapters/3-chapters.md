---
summary: How files become chapters, including numbering and gaps, headings, unnamed chapters, scene breaks and front and back matter.
---
# Chapters

Chapter files are named `1-foo.md`, `2-bar.md` and so on. The number is only for ordering, and the words after it are for you. ms never shows a file name in any output; a chapter’s heading comes from the file’s own text.

## Numbers and gaps

Numbers may skip. If you have files numbered 1, 2 and 9, the book gets one placeholder for the whole run of missing numbers, titled “Chapter 3–8”. It shows up in the contents, the markdown and the HTML, and the manuscript skips it. A placeholder is a reminder that something is meant to go there, and it disappears as soon as you add the files.

Counting always starts at 1, so a book whose first file is `3-opening.md` begins with a “Chapter 1–2” placeholder. The exception is a file numbered 0, such as `0-prologue.md`, which goes before chapter 1 and leaves your numbering alone. A prologue or epilogue is just a chapter with that heading. Two files with the same number are an error, and leading zeros are fine: `007-bar.md` is chapter 7.

## Headings

A chapter’s title is whatever its first `# ` line says. It can use inline markdown, and it doesn’t have to look like a title: `# The Lighthouse`, `# 3` and `# Chapter Three` are all fine. ms deliberately has no chapter-number formatting. If you want “Chapter Three”, write that.

## Unnamed chapters

A chapter with no `# ` line is unnamed. It has no heading in any output, but it still starts a new page or section, which suits a book that separates its chapters with white space. Wherever a name is needed, as in a contents list or the stats table, ms calls it “Chapter N”.

## Scene breaks

A scene break is `---`, `***` or `* * *` on its own line. Leave a blank line above it: directly under a line of text, `---` makes markdown turn that line into a heading. `ms lint` warns when it finds this. In the manuscript, a scene break comes out as a centred `#`, the usual convention.

## Front and back matter

Short pages, such as a dedication or a note about the author, are not chapters. They go in `front/` and `back/`, beside `chapters/`, and are named the same way: `front/1-dedication.md`. The number only orders the files within a folder, so gaps don’t matter. This book has a dedication before chapter 1 and a page about the author after the last chapter.

The frontmatter can say what a page is:

```markdown
---
type: epigraph
by: Anne Morrow Lindbergh
---
The sea does not reward those who are too anxious.
```

`type` is `dedication` or `epigraph`, and `by` is the attribution under an epigraph. Both types keep your line breaks as you type them, so put a long prose quotation on one line. A page with no `type` is centred as written, and its wrapped lines are joined, as in a chapter. A misspelled type is an error.

In the HTML each page stands on its own. A page with no `type` may have a `# ` heading, like “About the author”, and is then listed in the contents. A dedication or an epigraph is untitled, so `ms lint` warns about a heading in one. Their words don’t count toward the book’s word count. The manuscript leaves them out unless you ask for them.
