# PIL

**Physical Intelligence Laboratory** is a practical engineering workspace for learning how computers and connected devices sense, communicate with, and respond to the physical world.

PIL starts with conventional engineering. AI is an optional enhancement, never a dependency of the core system.

## First experiment: PIL Link

PIL Link connects a Linux laptop and an Android phone over the same local WiFi network.

- Laptop to phone: send an event and request a phone vibration.
- Phone to laptop: send an event and trigger a laptop browser sound.
- Both directions: exchange events through a local Python server.
- No cloud service, account, external API, or AI model is used.
- The server keeps a bounded event history in memory. It does not write personal data to disk.

Phone vibration depends on Android browser support for the Vibration API. If the browser does not support it, event delivery still works and the interface reports the limitation.

## Requirements

- Python 3.10 or newer on the laptop.
- Linux laptop and Android phone connected to the same trusted WiFi network.
- A modern browser on each device.
- No Python third-party packages are required.

## Run on Linux

From the repository root:

\`\`\`bash
python3 -m pil_link.server
\`\`\`

If Python cannot find the package when launched from the repository root, use:

\`\`\`bash
PYTHONPATH=. python3 -m pil_link.server
\`\`\`

The server prints two links. Open the laptop link on the laptop and the phone link on the phone. The phone link uses the laptop's local network address.

Keep the server terminal open while testing. Both devices must be on the same WiFi network. Do not expose port 8765 to the public internet.

On the laptop, click **Test this device response** once to allow browser audio. On the phone, use the same button to test whether vibration is supported. Then send events in both directions.

Stop the server with Ctrl+C.

## Tests

Run the automated server tests:

\`\`\`bash
python3 -m unittest discover -s tests -v
\`\`\`

These tests verify the HTTP event relay, authentication token handling, device routing, event cursors, input validation, and bounded event storage. They do not simulate physical phone vibration or laptop speakers.

## Current limitations

1. The server is an experiment, not a hardened production service.
2. The session token is a local-network access control, not a replacement for HTTPS or device identity.
3. Browser vibration support varies. A dedicated Android integration may be needed if the browser blocks vibration on the local HTTP page.
4. Events are held in memory and disappear when the server stops.
5. Both devices must be able to reach the laptop over the local network. Guest WiFi and client isolation can prevent this.
6. This version has no AI code and no internet dependency after the files are available locally.

## Engineering rule

The core event relay must remain useful with AI removed, unavailable, or disabled. Future AI experiments must be separate optional modules and must not become a dependency of PIL Link.
