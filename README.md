# Chess

Godot 4.7 project, rendered with **GL Compatibility** so it runs in the editor,
on the desktop and in a browser.

## Run

```
godot --path .
```

## Export to web

```
godot --headless --export-release "Web" build/web/index.html
```

Then serve `build/web` over HTTP (e.g. `python -m http.server -d build/web 8000`)
and open <http://localhost:8000>.

Threads are off in the Web preset, so no COOP/COEP headers are needed for hosting.
