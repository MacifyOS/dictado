# Images

The `.svg` files are the editable sources (Inkscape); the `.png` files are what the README shows.
After editing a source, export it at 1280 px wide:

```bash
inkscape "$PWD/banner.svg" --export-type=png --export-filename="$PWD/banner.png" -w 1280
```

`settings.png` is a screenshot of the real Dictado Settings window.
