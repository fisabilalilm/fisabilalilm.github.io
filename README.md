# fisabilalilm.com

The website of في سبيل العلم (Fi Sabil al-Ilm): the Arabic course on topological matter, the films and the Shorts.

- Arabic pages keep their plain address (`/topology/1/`); the English version of the same page is under `/en/` (`/en/topology/1/`). Single videos (`/v/<id>/`) are Arabic only.
- Courses are listed in `site.json` under `courses`. With two or more, the menu opens `/courses/` by itself.
- `node _source/art/cards.js` redraws the course pictures and the pictures shown when a link is shared.
- `_source/content/` holds the data: `site.json`, `course.json`, `videos.json`, and one folder per lecture under `topology/`.
- `python3 _source/fetch_videos.py` refreshes the list of videos from the public YouTube playlists.
- `python3 _source/build.py` writes the finished pages to the root of this repository, which GitHub Pages serves.

A lecture's notes, code, captions and transcript are added to its folder only at its premiere.
The `3b05b4c688d033231c143eca9dbac829.txt` file proves to Bing that we own the site (IndexNow). Keep it.
Lecture addresses are permanent: `/topology/1/` to `/topology/32/`.
