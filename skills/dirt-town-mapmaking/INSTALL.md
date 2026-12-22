# Install the Dirt Town skill

## 1. Get Claude

Download the Claude app from https://claude.ai/download and sign in.

- Asking questions works on any plan.
- Letting Claude edit your game files (part 3) needs a paid plan.

## 2. Ask questions (Claude app, chat)

1. Download `dirt-town-mapmaking.zip` from this repo's **Releases** page. Don't unzip it.
2. In Claude, open **Settings → Capabilities → Skills → Upload skill** and pick the zip. Make sure it is switched on.
3. Start a new chat and ask your Dirt Town questions.

## 3. Let Claude build maps and mods (Claude Code)

1. In the Claude app, open the **Code** tab.
2. Choose your Dirt Town folder: press Windows + R, type `%APPDATA%\Dirt Town`, and select that folder.
3. Drag the zip into the chat and say: *"This is a skill. Install it for Claude Code."*
4. Ask it things like:
   - *"Make me a new map with a valley and a river."*
   - *"Add a job where I move the rocks off the beach."*
   - *"Make a trailer mod for the truck."*
5. When it's done, quit the game completely, start it again, and press **New** on the map.

## Before you start

- **Back up** `%APPDATA%\Dirt Town\<numbers>\sites`. Deleting a map from the game menu deletes it forever.
- If something is missing after loading, tell Claude: *"check the game log for skipped lines"*.
