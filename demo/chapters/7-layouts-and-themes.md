---
summary: The three bundled HTML layouts, writing your own template, and the matching Typora themes.
---
# Layouts and themes

Set `template` in `ms.toml` to choose the shape of the HTML output.

## The bundled layouts

`chapters` is the default and is what you’re reading now: a contents sidebar and one chapter at a time, with buttons for the previous and next chapter.

`scroll` puts the whole book on one page, with a sticky contents list that highlights where you are as you scroll.

`book` simulates pages. The text flows into fixed-size pages, and a wide window shows a two-page spread with the title page on the right, as in a printed book. A narrow window shows a single page. Turn pages with the arrow keys, the space bar, a swipe or the buttons at the edges. It has some limits: chapters start on the next page, though not always a right-hand one, the pages have no printed numbers, only a status line, and resizing the window re-flows the text, so you keep your chapter but not your exact line.

All three share one set of typography and one pair of light and dark palettes, so a change to the shared style changes every layout.

## Your own template

`template` can also be a path to your own HTML file. ms fills in these placeholders, written in double braces:

- `title`, `author`, `words`, `pages` and `built` for the book’s details
- `toc` for the contents list and `chapters` for the text itself
- `vars_css`, `base_css`, `prose_css`, `theme_js` and `theme_button` for the shared look, if you want it

The simplest way to start is to copy one of the bundled templates from the ms source and change it.

## Typora themes

If you write in Typora, the `extras/typora` folder of the repository has light and dark themes, `ms.css` and `ms-dark.css`, built from the same styling as the HTML. Copy them into Typora’s themes folder and choose them from the Themes menu, and the editor looks like the finished book.
