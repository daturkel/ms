---
summary: The three layouts, their controls, light and dark themes, printing and publishing.
---
# The HTML book

The HTML output is one file. Choose its layout in `ms.toml`:

```toml
template = "book"      # chapters (the default), scroll or book
```

## chapters

A contents list at the side and one chapter at a time. This manual uses it.

- The buttons at the bottom, or the left and right arrow keys, move between chapters.
- The ☰ button shows or hides the contents.
- The address bar tracks the chapter, so you can reload or share a link to it.
- Printing from the browser prints the whole book, each chapter on a new page.

## scroll

The whole book on one page. A contents list stays at the side and highlights the chapter you are reading.

## book

Text laid out in pages, two side by side in a wide window and one in a narrow window.

| To | Use |
|---|---|
| Turn forward | right arrow, Space, Page Down, swipe left, or the right edge |
| Turn back | left arrow, Shift+Space, Page Up, swipe right, or the left edge |
| Go to the start or end | Home or End |
| Jump to a chapter | the ☰ button |

The pages are a simulation. They have no printed numbers, only a status line, and a chapter may start on a left or right page. Resizing the window lays the text out again, which keeps your chapter but not your exact page.

## Light and dark

The book follows your system setting until you press the theme button at the top right. After that it remembers your choice.

## Publishing

Upload the HTML file to any static host. To have it served as the front page, set `name = "index"`. This manual does that and is published with GitHub Pages by [this workflow](https://github.com/daturkel/ms/blob/main/.github/workflows/pages.yml).

If `notes = true` is set, your notes are in the published file. Leave it off, or build without `--notes`, for a copy to share.
