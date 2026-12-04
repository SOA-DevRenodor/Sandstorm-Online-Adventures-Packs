# Submitting a pack

Thank you for making something for Sandstorm! Here is how a pack gets into the launcher.

## The rules

- **One pack at a time.** Each person can have one submission waiting for review. A second one is
  closed automatically with a note; send it again once the first is approved or closed.
- **One pack per submission.** A submission changes the files of a single pack folder only.
- **Your own pack only.** A pack already in the gallery can only be updated by its author (the
  `github` named in its `pack.json`). Making your own take on someone's pack? Give it a new name.
- **Pictures and settings only:** `.png`, `.json`, `.txt`, `.md`, `.csv`, `.ttf`, `.otf`.
  At most 4 MB a file, 16 MB a pack, 300 files.
- Your own work, or work you have the right to share. Nothing taken from the game's discs.
- Every pack is reviewed by a person and may be declined.

## The folder

```
packs/<kind>/<pack name>/
  pack.json        who made it and what it is
  preview.png      the picture on its card (at most 1 MB): see The card's picture
  con-circle.json  the pack's own manifest: ui.json, nameplates.json, con-circle.json,
                   target-line.json, combat-text.json or aoe-circle.json
  ...              its pictures
```

`<kind>` is one of `UI`, `Nameplates`, `Con Circle`, `Target Line`, `Combat Text`, `AoE Circle`. A
Con Circle pack's manifest says `"ground": true` for a ring on the ground; the launcher files it
under **Ground Con Circle**. AoE Circle packs show on the launcher's Con Circle page, under
**AoE Con Circle**.

`pack.json`:

```json
{
 "author": "Your name, as players will see it",
 "github": "your-github-login",
 "discord": "your.discord.name",
 "thread": "https://discord.com/channels/1251536624467050628/<your thread>",
 "description": "One line about it (at most 200 characters).",
 "version": 1
}
```

`github` must be the GitHub account that opens the pull request: the Check refuses any other.

Every field is needed. Before you submit, make a thread for your pack on the official Discord, with
pictures or a video and notes about it, and put its link in `thread` (right-click the thread, **Copy
Link**). The Check takes only a thread on the official Discord. Players open it from the pack's card
in the launcher (its **Discord** button), and `discord` is how the reviewers reach you.

Raise `version` when you send an update: players who have the pack see **Update** on its card.

## The card's picture

`preview.png` shows the pack as players will see it:

- **UI**: a screenshot of the game with your UI on screen (unit frames, bars, chat), not artwork or a mock-up.
- **Nameplates**: a screenshot of your nameplate in the game, over a creature or player.
- **Con Circle, Target Line, Combat Text, AoE Circle**: a screenshot in the game, or a clear picture of the design.

A UI or Nameplates pack without a real screenshot is sent back for one.

## Sending it

1. Make your pack in the game's folders first and try it (the launcher's Settings page opens them).
2. Fork this repository, add your folder under `packs/`, and open a pull request.
3. Tick the boxes in the pull request's form. The **Check** runs on its own; fix anything it lists.
4. A maintainer reviews it. Once approved and merged, the catalog is rebuilt and it appears in the launcher within a few minutes.

You can check your pack yourself first: `python3 tools/gallery.py check`.
