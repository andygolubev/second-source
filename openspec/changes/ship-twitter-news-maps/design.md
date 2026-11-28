# Design

## Context
The approved standalone HTML captured the public posts and publisher credits. It also embedded calculated paths and totals. Extract the curated documents and explicit edges into source fixtures.

## Decisions
Use one store per case. Each Source has a stable local ID, kind, date, publisher, URL, short excerpt, provenance and editorial reading. Directed CITES_POST and REPUBLISHES edges carry the supporting attribution. Query paths from edition to report to post in Relate. Group editions by credited report. Count as of inclusive publication days and replay equal-date publications together. Aggregate a complete day independently of visible selections.

Render the graph data into the Flask page and expose the same snapshot as JSON. Each tab has a normal shareable case URL. The browser handles layout, keyboard focus, selection and playback. The graph stores provide the nodes, edges, traced ancestors and day counts. Expose the existing closed-file export for each map.

## Risks and boundaries
A dated capture represents the observed sample. Edition counts do not establish the number of independent studies. Keep prepared records separate from live ingestion and retain explicit evidence-reader URLs.
