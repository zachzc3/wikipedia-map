# Wikipedia, Mapped

A map of the ~200,000 most important English Wikipedia articles, laid out by how they link to each other, in the style of the "map of Wikipedia" videos.

Live: https://zachzc3.github.io/wikipedia-map/

- **Articles:** the top English Wikipedia articles by Wikidata PageRank ([danker](https://github.com/athalhammer/danker), CC BY-SA 3.0, A. Thalhammer), plus the ~13,000 people from [Celebrities Are Just Like Us](https://zachzc3.github.io/celebs-like-us/). Citation and catalog pages (archives, identifiers, time zones, library catalogs) are left out.
- **Links:** every link between those articles from the English Wikipedia database dump (December 2026; `page`, `linktarget`, `pagelinks` tables). Mutual links count double.
- **Layout:** two steps (`scripts/layout3.py`). Each community is laid out on its own with DrL (python-igraph) on its articles' 20 strongest links, then the 60 communities are packed together so strongly linked ones touch. One-way links *into* the ~640 most-linked hubs (countries, big newspapers) are ignored, so hubs sit by what they themselves link to.
- **Colors:** Leiden communities (modularity), named after their most central articles.
- **Dot size:** PageRank.

## Files
- `map.js`: the renderer (`WikiMap.load`, `WikiMap.View`). Other pages can load it and draw their own things on top; Celebrities Are Just Like Us does.
- `data/xy.bin` (float32 x,y per article), `comm.bin` (uint16 community), `size.bin` (uint8 size), `ids.json` (Wikidata ids and titles), `comms.json` (communities), `nb/*.json` (each article's most important links, sharded).
- `scripts/`: the pipeline: `top.py` → `links2.py <dump dir>` → `graph2.py` → `rename.py` → `nbfix.py`.

Wikipedia content is CC BY-SA 4.0.
