---
summary: How files are named and ordered, what gaps in the numbering do, and how chapters get their titles.
---
# Chapters

## File names

A chapter is a file in `chapters/` named with a number, a hyphen and any words you like: `1-arrival.md`, `2-the-letter.md`. The number sets the order. The words are for you and never appear in the book. Leading zeros are allowed, so `007-night.md` is chapter 7. Other `.md` files in the folder, such as `notes.md`, are ignored.

Two files with the same number stop the build. To reorder chapters, rename the files.

## Gaps

Numbering starts at 1. If you skip numbers, each run of missing ones becomes a single placeholder. With files 1, 2 and 9, the book shows “Chapter 3–8” between chapters 2 and 9. A book whose first file is `3-opening.md` starts with a placeholder for chapters 1 and 2.

Placeholders appear in the HTML, the markdown, the stats and the outline, so you can write out of order and see what is left. The manuscript skips them and prints a warning.

## Prologues and epilogues

A file numbered 0, such as `0-prologue.md`, goes before chapter 1. It is otherwise an ordinary chapter. An epilogue is your last chapter with that heading.

## Titles

A chapter’s title is its first `# ` line:

```markdown
# The Lighthouse
```

It can be anything, including `# 3` or `# Chapter Three`, and can use italics or other inline markdown. ms does not add chapter numbers to titles. If you want “Chapter Three”, type it.

A chapter with no `# ` line has no heading in the book. It still starts on a new page. In the contents and the stats it is listed as “Chapter N”, using the file’s number.
