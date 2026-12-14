# LIFER. Southern African Birding

A phone-sized birding app: life list, sightings logbook, trips, quick lists and a 978-species southern African checklist with SABAP2 regional ranges.

## Hosting on GitHub Pages

1. Upload every file and the `birds` folder to the root of the repository, keeping the folder structure.
2. In the repository, open Settings > Pages, choose "Deploy from a branch", pick the `main` branch and the `/ (root)` folder, and save.
3. After a minute the app is live at `https://<your-username>.github.io/<repository-name>/`.

## Files

- `index.html` – the app
- `species.json` – the checklist (884 BirdLife South Africa species plus 94 from the wider region)
- `changes.json` – BirdLife South Africa checklist change history
- `ranges.json`, `rates.json` – SABAP2 regional ranges and reporting rates (read 13 December 2026)
- `pics.json` and `birds/` – illustrations and their thumbnails
- `bird.png`, `splash.jpg` – header logo and loading screen

## Good to know

When the app runs outside Claude, sightings are stored in the browser on that device only. Use Help > "Back up, restore and import" to move records between devices.

Data credits: BirdLife South Africa Checklist 2026 (v16.1); SABAP2, the Southern African Bird Atlas Project 2.
