## ADDED Requirements
### Requirement: Launch RTL2 Live Stream
The application MUST start playback of RTL2.fr's live radio stream within five seconds of the user pressing Play when the stream is available.

#### Scenario: Stream starts when available
- **GIVEN** the user opens the RTL2 Textual player and the RTL2.live stream endpoint is reachable
- **WHEN** the user activates the Play control
- **THEN** audio playback begins within five seconds and the UI reflects the "Playing" state

### Requirement: Playback Controls
The player MUST expose Play/Pause and Volume Up/Down controls accessible via keyboard shortcuts.

#### Scenario: Toggle playback state
- **GIVEN** audio is currently playing
- **WHEN** the user activates the Pause control
- **THEN** playback stops and the UI updates to indicate a paused state

#### Scenario: Adjust volume
- **GIVEN** audio is playing at the default volume
- **WHEN** the user triggers the Volume Up control
- **THEN** the playback volume increases within one second and the new volume level is shown in the UI

### Requirement: Playback Status Indicators
The player MUST display the current playback state with an animated sparkline while playing and a static message when paused.

#### Scenario: Animated playing indicator
- **GIVEN** the RTL2 stream is actively playing
- **WHEN** the Textual UI renders the status banner
- **THEN** the banner shows a dynamically updating sparkline waveform alongside a "Playing RTL2 live" message that refreshes at least twice per second

#### Scenario: Paused indicator
- **GIVEN** playback is paused
- **WHEN** the status banner renders
- **THEN** the banner shows a static paused message and the sparkline flattens to near-zero activity

### Requirement: Volume And Time Feedback
The player MUST represent the current volume as a progress bar and show elapsed playback time in `HH:MM:SS` format.

#### Scenario: Volume progress bar updates
- **GIVEN** the user increases the playback volume
- **WHEN** the new level is applied
- **THEN** the volume progress bar extends to reflect the new percentage within one second

#### Scenario: Elapsed playback timer
- **GIVEN** the stream has been playing for at least one second
- **WHEN** the user views the UI
- **THEN** the elapsed timer matches the accumulated playback duration rounded to the nearest second

### Requirement: Display Current Track Metadata
The player MUST show the artist and title of the currently playing RTL2 track sourced from rtl2.fr and keep it up to date according to the Paris broadcast schedule.

#### Scenario: Metadata refresh succeeds
- **GIVEN** the player can reach `https://www.rtl2.fr/quel-est-ce-titre/<date>` using the current day in the `Europe/Paris` timezone
- **WHEN** 30 seconds have passed since the last metadata fetch
- **THEN** the UI updates to show the latest artist and title with a timestamp converted to the user's local timezone and the original Paris time

#### Scenario: Metadata refresh fails gracefully
- **GIVEN** rtl2.fr is unreachable or the response cannot be parsed
- **WHEN** the metadata refresh runs
- **THEN** the UI falls back to showing the RTL2 logo in place of the track text and retries on the next interval

#### Scenario: Album art displayed when available
- **GIVEN** the metadata response includes a thumbnail URL for the current track
- **WHEN** the metadata refresh runs
- **THEN** the player downloads the artwork and renders it below the track information within the amber status panel

### Requirement: Amber Theme Styling
The user interface MUST apply an amber-forward color palette while maintaining contrast ratios that meet WCAG AA for text elements.

#### Scenario: Amber theme renders on load
- **GIVEN** the player launches in a supported terminal
- **WHEN** the main layout renders
- **THEN** header, controls, and progress indicators use the defined amber color tokens and text remains readable

### Requirement: Stream Error Handling
The player MUST detect stream connectivity failures and inform the user without crashing.

#### Scenario: Stream unreachable notification
- **GIVEN** the player cannot reach the RTL2 stream endpoint
- **WHEN** the user attempts to start playback
- **THEN** the player surfaces a visible warning describing the failure and prompts the user to retry later
