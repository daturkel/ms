---
summary: Writing your own HTML template, and Typora themes that match the book.
---
# Templates and editor themes

## Your own HTML template

Set `template` to the path of an HTML file, relative to the book’s folder:

```toml
template = "my-template.html"
```

The easiest start is a copy of one of the [bundled templates](https://github.com/daturkel/ms/tree/main/src/ms/templates). ms replaces these placeholders:

| Placeholder | Replaced with |
|---|---|
| `{{title}}`, `{{author}}` | the settings of the same name |
| `{{words}}`, `{{pages}}` | the word count and estimated pages |
| `{{built}}` | the date and time of the build |
| `{{toc}}` | the contents list |
| `{{chapters}}` | the text |
| `{{vars_css}}`, `{{base_css}}`, `{{prose_css}}` | the colours and typography of the bundled layouts |
| `{{theme_js}}`, `{{theme_button}}` | the light and dark switch |
| `{{notes_style}}`, `{{notes_script}}` | margin notes; empty unless the build has notes |

A template only needs `{{chapters}}` to show the book. Without the two notes placeholders, notes appear between the paragraphs.

A template copied from an older version of ms does not update itself. Compare it with the bundled one after upgrading.

## Typora themes

The repository’s [`extras/typora`](https://github.com/daturkel/ms/tree/main/extras/typora) folder has a light theme, `ms.css`, and a dark one, `ms-dark.css`, with the same typography as the HTML book. They are for Typora 1. Open the theme folder from Preferences, Appearance, copy the files there, and choose one from the Themes menu.

To style writer’s notes in Typora, turn on “GitHub Style Alert” in Preferences, Markdown. Typora knows the labels `NOTE`, `TIP`, `IMPORTANT`, `WARNING` and `CAUTION`. A note with another label looks like an ordinary quotation there.
