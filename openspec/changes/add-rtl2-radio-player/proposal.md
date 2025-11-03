## Why
Listeners want an easy way to launch RTL2.fr's live radio stream from the terminal with a stylish brand-aligned UI.

## What Changes
- Create a Textual application that loads the RTL2 live stream and exposes play/pause and volume controls.
- Apply an amber-forward theme to align with RTL2 styling while staying accessible in a terminal.
- Provide graceful error handling when the stream is unavailable.

## Impact
- Adds a new terminal capability for listening to RTL2 without leaving the command line.
- Introduces audio playback dependencies that must be documented for supported platforms.
- Requires packaging guidance for distributing the Textual application.
