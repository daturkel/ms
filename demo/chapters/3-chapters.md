---
summary: How files become chapters, including numbering and gaps, headings, unnamed chapters and scene breaks.
---
# Chapters

Chapter files are named `1-foo.md`, `2-bar.md` and so on. The number is only for ordering, and the words after it are for you. ms never shows a file name in any output; a chapter’s heading comes from the file’s own text.

## Numbers and gaps

Numbers may skip. If you have files numbered 1, 2 and 9, the book gets one placeholder for the whole run of missing numbers, titled “Chapter 3–8”. It shows up in the contents, the markdown and the HTML, and the manuscript skips it. A placeholder is a reminder that something is meant to go there, and it disappears as soon as you add the files.

Counting always starts at 1, so a book whose first file is `3-opening.md` begins with a “Chapter 1–2” placeholder. Two files with the same number are an error, and leading zeros are fine: `007-bar.md` is chapter 7.

## Headings

A chapter’s title is whatever its first `# ` line says. It can use inline markdown, and it doesn’t have to look like a title: `# The Lighthouse`, `# 3` and `# Chapter Three` are all fine. ms deliberately has no chapter-number formatting. If you want “Chapter Three”, write that.

## Unnamed chapters

A chapter with no `# ` line is unnamed. It has no heading in any output, but it still starts a new page or section, which suits a book that separates its chapters with white space. Wherever a name is needed, as in a contents list or the stats table, ms calls it “Chapter N”.

## Scene breaks

A scene break is `---`, `***` or `* * *` on its own line. Leave a blank line above it: directly under a line of text, `---` makes markdown turn that line into a heading. `ms lint` warns when it finds this. In the manuscript, a scene break comes out as a centred `#`, the usual convention.
