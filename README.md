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

The laptop browser interface can send and display events. The native Android client can also send typed messages from Termux while continuously listening for incoming events and vibrating through Termux:API.

## Requirements

- Python 3.10 or newer on the laptop.
- Linux laptop and Android phone connected to the same trusted WiFi network.
- A modern browser on the laptop.
- No Python third-party packages are required.

## Run on Linux

From the repository root:

```bash
python3 -m pil_link.server --port 8766
```

The server prints the laptop and phone links. Open the laptop link in the laptop browser. Keep the server terminal open while testing. Both devices must be on the same WiFi network. Do not expose the server port to the public internet.

On the laptop, click **Test this device response** once to allow browser audio.

Stop the server with Ctrl+C.

## Tests

Run the automated tests:

```bash
python3 -m unittest discover -s tests -v
```

The tests verify the HTTP event relay, authentication, device routing, event cursors, input validation, bounded event storage, phone event sending, and Termux vibration invocation. They do not simulate physical phone vibration or laptop speakers.

## Android native two-way client

The native client uses Termux:API for vibration and the local HTTP server for event delivery.

Requirements on the phone:
- Termux installed from F-Droid or the official Termux GitHub release.
- The matching Termux:API Android companion app installed from the same source.
- In native Termux, install the command and Python:

```bash
pkg update
pkg install python termux-api git
```

Clone the PIL repository if it is not already present:

```bash
git clone https://github.com/zakshub/pil.git
cd pil
```

Start the laptop server. In native Termux, run the client using the current laptop IP and session token printed by the server:

```bash
python pil_link/phone_client.py --server http://LAPTOP_IP:8766 --token YOUR_CURRENT_SESSION_TOKEN
```

The client now works in both directions:
- Laptop events addressed to the phone trigger native vibration.
- Type a message at **Send to laptop >** and press Enter. The laptop browser receives the event and plays its alert sound.
- Keep Termux open while the experiment runs.
- Press Ctrl+C to stop the client.

The client skips old incoming events when it starts. It does not execute shell commands from event messages. Run it in native Termux, not inside Debian PRoot.

## Current limitations

1. The server is an experiment, not a hardened production service.
2. The session token is local-network access control, not a replacement for HTTPS or device identity.
3. Events are held in memory and disappear when the server stops.
4. Both devices must be able to reach the laptop over the local network. Guest WiFi and client isolation can prevent this.
5. Android may restrict background activity or battery usage. Keep Termux open during this experiment.
6. PIL Link has no AI dependency and no internet dependency after the repository is available locally.

## Engineering rule

The core event relay must remain useful with AI removed, unavailable, or disabled. Future AI experiments must be separate optional modules and must not become a dependency of PIL Link.
