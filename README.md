# Happy Birthday, Karina 🌹

A single-page birthday gift. Plain HTML, CSS and JavaScript: no build step, no server code, no external services.

## Run it
Double-click `index.html`. Or serve the folder (closer to how it behaves online):

    python -m http.server 8765      # then open http://localhost:8765

## 💌 Write your letter
Open **`content.js`** and replace `[MARK — WRITE YOUR PERSONAL LETTER HERE]` with your words, between the backticks.
Line breaks are kept, long letters scroll, and English, Russian and Armenian all display.
(Latin and Russian use a handwritten font; Armenian uses a serif font.)
The greeting, nickname, signature and button texts are in the same file.

## 🎵 Replace the music
`assets/soft-piano.mp3` is a **placeholder**: a short original melody synthesised by code (`tools/make_music.py`).
It is not a real piano recording. To use your own, save your MP3 as `assets/soft-piano.mp3` (same name).
Choose music you are allowed to publish. Volume is `musicVolume` in `content.js`.
Music only starts when the visitor taps the note button.

## 🌐 Put it on GitHub Pages
1. Create a repository on github.com.
2. "Add file → Upload files", drag in **the contents** of this folder (so `index.html` is at the top level), and commit.
3. Settings → Pages → Source: *Deploy from a branch* → branch `main`, folder `/ (root)` → Save.
4. After a minute or two the address appears on that page: `https://USERNAME.github.io/REPOSITORY/`.

**Privacy:** a GitHub Pages site is public. Anyone with the address (or who finds the repository) can read your letter.

## Files
| File | What it is |
|---|---|
| `content.js` | your words: **the only file you need to edit** |
| `index.html`, `styles.css`, `script.js`, `fonts.css` | the site |
| `assets/` | rose, bloom frames, leaf, stem, petals, music, fonts (OFL licences included) |
| `tools/` | optional: re-render the flower (`build_assets.py`, takes about an hour; needs `bpy` and `pillow`), remake the music, run tests (`qa.py`, needs Playwright) |

The rose is an original 3D render made for this project with Blender (`tools/render_rose.py`).
