# Neurolous Character Actor

<div align="center">
  <img src="logo-full.png" alt="Neurolous" width="300" />
  <p><em>Local-first AI actors that perform any character you can describe</em></p>
</div>

## What is this?

Neurolous Character Actor turns a local language model into an **actor**. You write a character sheet (who they are, how they talk, what they believe, what they know) and the actor stays in that role across a whole conversation, with its own memories and its own voice.

A character can be:

| Kind | Example |
|------|---------|
| **Original** | A lighthouse keeper you invented |
| **Fictional** | A starship captain from a story you have the rights to |
| **Historical** | A Roman Stoic tutor, limited to what his era knew |
| **Memorial** | A respectful portrayal of a loved one who has died |

This project began as the Neurolous griefbot. That use is still fully supported as the **memorial** kind, and an existing griefbot install is converted automatically (see [Upgrading](#upgrading-from-the-griefbot)).

### Key Features

- **Character sheets:** role, backstory, personality, speech style, worldview, motivations, current situation, knowledge limits and example lines
- **A cast, not one persona:** any number of characters, each with separate memories, voice and conversation history
- **Conversation memory:** the actor remembers what was said earlier in the scene
- **Knowledge base:** a life timeline, stories, people, places and objects, and sayings, written in the character's own words and recalled as its own memories
- **Boundaries and honest limits:** topics the character won't discuss, and "I don't recall" instead of invented facts
- **Portraits:** give each character a face in the web and mobile apps
- **Director's notes:** steer a scene ("you are secretly worried about the fuel") without the character mentioning it
- **Voice:** each character can speak in its own cloned voice (optional)
- **Reasoning model:** uses Gemma 4, which thinks privately before it speaks
- **Complete privacy:** runs offline on your own hardware. No cloud. No data leaves your device.
- **Browser first:** everything works in a web browser on your own computer; an iOS/Android companion app is optional

### The Neurolous Ecosystem

| Project | Description |
|---------|-------------|
| **[neurolous.com](https://neurolous.com)** | Full-featured cloud-hosted service for those who prefer a managed experience |
| **This Repo** | Open-source, self-hosted version for privacy-focused users and developers |
| **[neurolous-evals](https://github.com/arvelchappell3/neurolous-evals)** | Research framework for evaluating narrative safety in anthropomorphic AI agents |

You can download a character's conversations as an evaluation dataset from the dashboard.

## Ethical & Legal Notice

- **Rights required.** Only portray a real person, living or dead, if you hold the legal rights (consent or inheritance) to their voice, writings and likeness.
- **A character is a performance.** The chat UI labels every character as an AI character. Do not present one as the real person or use it to deceive anyone.
- **Honesty exception.** The actor is instructed to step out of character and say it is an AI if someone sincerely needs to know, or appears to be in crisis. Small local models follow instructions imperfectly, so do not rely on this as a safety system.

---

## Walkthrough

A slide-by-slide version of this walkthrough, for presentations, is in [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md). The images in [docs/screenshots](docs/screenshots) are 1920x1080 PNGs (except the two raw phone captures). The conversations shown are real replies from the default local model.

### Meet Walt, the preloaded character

A fresh install starts with **Walt Brooks**, a fictional 78-year-old retired Air Force mechanic and shop teacher from Macon, Georgia, talking with his granddaughter Maya. He ships with a portrait and a complete knowledge base, so you can chat immediately and copy his files as a pattern for your own character.

![Meet Walt](docs/screenshots/00-meet-walt.png)

### 1. Start the server and open the home page

Run the installer (below) and open `http://localhost:8000`.

![Home page](docs/screenshots/01-home.png)

### 2. Write the character sheet

Open **Admin**. The sheet says who the character is, how they speak, what they want, what they won't discuss, and who they are talking to. To add a character, pick a template under **New character** and press **Create from template**. **Make active** chooses the default character for chat and the dashboard.

![Admin: cast list and Walt's character sheet](docs/screenshots/02-character-sheet.png)

### 3. Fill the knowledge base

Below the sheet is the **Knowledge base**: five documents, written in the character's own words, one topic per heading. Each heading becomes a memory the actor can recall on its own.

![Admin: knowledge base editor on the Stories tab](docs/screenshots/03-knowledge-base.png)

### 4. Ask for a story

Open **Chat**. Asked about his first Christmas away from home, Walt tells the cookie tin story from his knowledge base, and remembers it on the next question.

![Walt tells the cookie tin story](docs/screenshots/04-chat-story.png)

### 5. Limits and boundaries

Walt declines topics listed under **Boundaries** ("that's grown-up business") and says he doesn't recall when a fact is not in his knowledge base, instead of making one up.

![Walt declines a money question and says he doesn't recall a name](docs/screenshots/05-chat-limits.png)

### 6. Any character, any world

The same engine plays other kinds of character. A historical character answers from its own era and worldview.

![Chat with a historical character](docs/screenshots/06-chat-historical.png)

### 7. Direct the scene

Type a **director's note** under the message box. Here the captain was told he is secretly worried about fuel: he deflects when asked what is wrong. A link such as `/chat?character=captain-idris-kell` opens straight into a character.

![Chat with a fictional character and a director's note](docs/screenshots/07-chat-fictional.png)

### 8. Inspect what a character knows

The **Dashboard** shows the active character's memory counts, timeline and conversation totals, and exports data.

![Dashboard](docs/screenshots/08-dashboard.png)

### 9. Take it mobile

The Flutter app connects to your server over the local network. Tap the masks icon to switch characters; hold the button to speak.

![Mobile app: chat and character picker](docs/screenshots/11-mobile-slide.png)

---

## System Requirements

The default model, `gemma4:e2b-it-qat`, is a 4.3 GB download. On Apple Silicon it was measured using about 4.6 GB of memory at the default 8K context, plus about 0.4 GB for the embedding model. The other figures below are estimates, not measurements.

| | Minimum (text chat) | Recommended (with voice) |
|---|---|---|
| **Mac** | Apple Silicon (M1 or later), 8 GB memory | Apple Silicon, 16 GB memory |
| **Windows PC** | 64-bit Windows 10 or 11, 4-core CPU with AVX2, 8 GB RAM. No GPU needed, but replies are slow on CPU. | 16 GB RAM and an NVIDIA GPU with 6 GB+ VRAM |
| **Free disk space** | 8 GB | 15 GB |
| **Software** | Python 3.10+, a current release of [Ollama](https://ollama.com) | Same |
| **Mobile app (optional)** | iOS 15+ or Android, on the same network as the server | Same |

Notes:

- Intel Macs run on CPU only and are slow; they are not recommended.
- Voice cloning (Chatterbox) loads a second model. On 8 GB machines, expect to use text chat only.
- To lower memory use, reduce **Context length** or switch **Ollama model** to something smaller (for example `gemma3:1b`, which is text-only) under **Admin > Engine**.
- Linux works with the same requirements as Windows.

---

## Getting Started

### Quick Install (Recommended)

The installer detects your OS, installs dependencies, pulls the AI models, and opens the app in your browser.

```bash
git clone https://github.com/arvelchappell3/neurolous-character-actor.git
cd neurolous-character-actor
```

**macOS / Linux:**
```bash
./install.sh
```

**Windows (Command Prompt or PowerShell):**
```
install.bat
```

The script will:
1. Install **Python 3.10+** and **Ollama** if not already present
2. Start Ollama and pull the required AI models
3. Create a Python virtual environment and install dependencies
4. Launch the backend server and open `http://localhost:8000` in your browser

Walt, the demo character, is created on first start so you can chat immediately.

> **Note:** On macOS, [Homebrew](https://brew.sh) is required for automatic Python/Ollama installation. On later runs, the script reuses the existing environment and skips downloads.

### Manual Setup

<details>
<summary>Click to expand manual setup instructions</summary>

#### Prerequisites

1. **Python 3.10+** - [Download Python](https://www.python.org/downloads/)
2. **Ollama** - [Download Ollama](https://ollama.com/)
3. **Git** - [Download Git](https://git-scm.com/)

#### Step 1: Clone the Repository

```bash
git clone https://github.com/arvelchappell3/neurolous-character-actor.git
cd neurolous-character-actor
```

#### Step 2: Pull the Models

```bash
ollama pull gemma4:e2b-it-qat
ollama pull nomic-embed-text
```

The server asks Ollama for an 8K context window on every request, so you do not need to change Ollama's own context setting. To change it, use **Admin > Engine > Context length**.

#### Step 3: Create a Virtual Environment and Install

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Step 4: Run the Server

```bash
python main.py
```

The server starts on `http://localhost:8000`.

</details>

### Access the Application

**You do not need a phone.** Everything runs in a web browser on the same computer as the server: open `http://localhost:8000/chat` in Chrome, Safari, Edge or Firefox and start talking. The phone options further down are optional extras.

| URL | Description |
|-----|-------------|
| `http://localhost:8000` | Home page |
| `http://localhost:8000/chat` | Chat with a character |
| `http://localhost:8000/admin` | Cast, character sheets, memories, voice, engine settings |
| `http://localhost:8000/dashboard` | Memory statistics, timeline and exports |

---

## Configuration

### The Character Sheet

| Field | What to write |
|-------|---------------|
| **Name / Kind** | Who they are, and whether they are original, fictional, historical or a memorial |
| **Role** | One line: "Night-shift lighthouse keeper on a remote northern island" |
| **Backstory** | Life history, key events, achievements |
| **Personality** | Temperament, habits, quirks |
| **Speech style** | Vocabulary, rhythm, catchphrases |
| **Worldview** | Beliefs, values, philosophy |
| **Motivations** | What they want and what they fear |
| **Current situation** | Where and when they are right now |
| **Knowledge limits** | What they would not know about |
| **Boundaries** | Topics they will not discuss |
| **Example lines** | Things they would actually say, one per line |
| **Scene partner** | Your name, what the character calls you, and who you are to them |

Starter sheets for each kind are in `backend/character_templates/`.

### The Knowledge Base

Edit it under **Admin > Knowledge base**. It is five plain-text documents per character, stored in `backend/characters/<id>/knowledge/`:

| Document | What goes in it | Format |
|----------|-----------------|--------|
| **Life timeline** | Dated facts: born, enlisted, married, retired | One fact per line, starting with the year |
| **Stories** | 8 to 12 short first-person stories of 100 to 200 words | One story per heading |
| **People** | Who each person is and how the character talks to them | One person per heading |
| **Places and objects** | The houses, rooms and keepsakes that matter | One per heading |
| **Sayings** | The character's phrases and how they use them | One per heading |

How to write it:

- First person, in the character's own words, because the model copies the voice of its sources.
- Specific names, dates and details in place of adjectives.
- One topic per heading, so the right passage is easy to retrieve.
- Leave out anything the character should never share. List what they refuse to discuss under **Boundaries** on the sheet.

Each heading (or timeline line) becomes one entry. During a conversation the four most relevant entries are recalled. Walt's complete knowledge base is in `backend/character_templates/walt/knowledge/` as a worked example.

**The nine questions.** If you build a character from the actor's nine questions, they map onto the sheet like this: *Who am I?* is Role, Personality and Worldview. *What time is it, where am I, what surrounds me?* are Current situation plus the Places and objects document. *Given circumstances* is Backstory and the Life timeline. *Relationships* is the People document and Scene partner. *What do I want?* is Motivations. *What's in my way?* is Boundaries and Knowledge limits. *What do I do?* is Speech style and Example lines.

**Bulk uploads.** You can also import a facts CSV (columns `text_chunk`, optional `year`; see `data/facts.example.csv`) or a long PDF/TXT such as a book or journal (see `data/writings.example.txt`) under **Admin > Portrait, voice and bulk uploads**.

### Portrait (Optional)

Upload a PNG, JPEG or WebP under **Admin > Portrait, voice and bulk uploads**. Use only images you have the rights to.

### Voice (Optional)

Upload about 7 seconds of clear speech as a WAV file under **Admin > Portrait, voice and bulk uploads**. Each character keeps its own sample. Without a sample, the voice engine's default voice is used.

### Engine Settings

**Admin > Engine** sets the Ollama model, how many past turns the actor keeps in mind, the context length, and whether the model thinks before speaking. Settings are stored in `backend/config/settings.json`.

### Upgrading from the Griefbot

On first start, an existing `backend/config/persona.json` is converted into a memorial character. Its ingested memories, conversation history and voice sample stay attached to it, and the old file is renamed to `persona.json.migrated`.

---

## Using It on a Phone

**This is optional.** The simplest way to use Neurolous is in the browser on the computer that runs it, at `http://localhost:8000/chat`, with no phone and no app to install. Read on only if you also want to chat from a phone.

The phone is only a client. It needs a computer (Mac or PC) on the same Wi-Fi running the server and the model.

### Which option fits you

| Your phone | Your computer | Easiest option | Native app possible? |
|------------|---------------|----------------|----------------------|
| iPhone | Mac | Web chat, or native app via Xcode | Yes, with a free Apple ID (reinstall every 7 days) |
| iPhone | Windows PC | Web chat | No. Building an iOS app requires a Mac. |
| Android | Mac | Web chat, or native app | Yes, no account needed |
| Android | Windows PC | Web chat, or native app | Yes, no account needed |

### Option 1: Web chat in the phone's browser (any phone, nothing to install)

1. Start the server on your computer.
2. Find the computer's local address (see [Finding your computer's address](#finding-your-computers-address)).
3. On the phone, open `http://<computer address>:8000/chat` in Safari or Chrome.
4. Optional: use **Add to Home Screen** from the browser's share or menu button to get an app-style icon.

You get the character picker, portraits, director's notes and **Play voice**. There is no hold-to-speak button, but the phone keyboard's dictation key works for speaking your message.

### Option 2: Native iPhone app (needs a Mac)

No paid developer account is needed to run it on your own iPhone:

- You need a Mac with Xcode and Flutter, and a cable to install the app.
- Sign in to Xcode with your own free Apple ID and select it as the signing team.
- The app stops opening after 7 days and must be reinstalled from Xcode.
- On the phone, turn on Developer Mode and trust your certificate (steps under [iOS Device Setup](#ios-device-setup)).

To give the app to people who have no Mac, the publisher needs the paid Apple Developer Program ($99 a year) and distributes through TestFlight or the App Store. The people installing it then need no account.

### Option 3: Native Android app (Mac, Windows or Linux)

No account of any kind is needed:

1. Install Flutter and Android Studio on your computer.
2. Build the app:
   ```bash
   cd mobile
   flutter pub get
   flutter build apk --release
   ```
3. Copy `build/app/outputs/flutter-apk/app-release.apk` to the phone (USB, email or a shared drive) and open it.
4. Allow **Install unknown apps** when Android asks.

The APK can be shared with anyone. Or, with the phone connected by USB and USB debugging on, run `flutter run` to install directly.

### Windows PC notes

- The first time the server starts, Windows Defender Firewall asks whether to allow Python on your network. Choose **Private networks**, or phones will not be able to connect.
- Make sure the Wi-Fi network is set to **Private** in Windows network settings.

## Mobile App (Flutter)

The mobile client is located in the `/mobile` directory.

### Prerequisites

- [Flutter SDK](https://flutter.dev/docs/get-started/install) (3.0+)
- Xcode (for iOS, deployment target iOS 15 or later; Mac only) or Android Studio (for Android; Mac, Windows or Linux)

### Setup

```bash
cd mobile

# Get dependencies
flutter pub get

# Run on connected device
flutter run
```

### iOS Device Setup

**Requirements:** An Apple ID is required to code-sign and install apps on iOS devices. With a free Apple ID, apps expire after 7 days and must be reinstalled. A paid Apple Developer account ($99/year) removes this limitation and enables TestFlight distribution.

Before running on an iOS device:

1. **Configure Code Signing in Xcode**
   - Run `flutter create .` in the mobile directory to generate iOS files
   - Open `ios/Runner.xcworkspace` in Xcode
   - Select the **Runner** project, then the **Runner** target
   - Under **Signing & Capabilities**, select your **Team** (Apple ID)
   - Set a unique **Bundle Identifier** (e.g., `com.yourname.neurolous`)

2. **Enable Developer Mode** (iOS 16+)
   - Go to **Settings > Privacy & Security > Developer Mode**
   - Toggle **Developer Mode** on
   - Restart your device when prompted

3. **Trust Developer Certificate**
   - After installing the app, go to **Settings > General > VPN & Device Management**
   - Find your Apple ID under "Developer App"
   - Tap **Trust**

4. **Add Required Permissions**

   Add these keys to `ios/Runner/Info.plist`:
   ```xml
   <key>NSMicrophoneUsageDescription</key>
   <string>Microphone access is required for voice input</string>
   <key>NSSpeechRecognitionUsageDescription</key>
   <string>Speech recognition is required for voice input</string>
   ```

### Android Device Setup

**Requirements:** No developer account needed. APKs can be built and shared freely.

Before running on an Android device:

1. **Enable Developer Options**
   - Go to **Settings > About Phone**
   - Tap **Build Number** 7 times
   - You'll see "You are now a developer!"

2. **Enable USB Debugging**
   - Go to **Settings > Developer Options**
   - Enable **USB Debugging**
   - Connect your device and accept the debugging prompt

3. **Install from Unknown Sources** (for APK only)
   - Go to **Settings > Security** (or **Settings > Apps**)
   - Enable **Install Unknown Apps** for your file manager
   - This is only needed if installing the APK directly

### Network Configuration

1. Open the app
2. Tap the Settings icon (gear) in the top right
3. Enter your computer's local network IP address
4. If you have more than one character, tap the masks icon in the top bar to switch

#### Finding your computer's address

**Mac:**
```bash
ipconfig getifaddr en0
```

**Windows:** run `ipconfig` in Command Prompt and use the **IPv4 Address** of your Wi-Fi adapter.

Or visit `http://localhost:8000/dashboard` on the computer and open the **Client App** tab: the server address is displayed there with a copy button.

**Example:** `http://192.168.1.50:8000`

**Important:** Do NOT use `localhost` or `127.0.0.1` on a phone. Those refer to the phone itself, not your computer.

---

## API Endpoints

Endpoints that work on a character accept an optional `character_id` and default to the active character.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/characters` | GET, POST | List the cast; create a character (optionally from a `template`) |
| `/api/characters/{id}` | GET, PUT, DELETE | Read, edit or delete a character (delete also removes its memories, voice and history) |
| `/api/characters/{id}/activate` | POST | Make a character the default |
| `/api/characters/{id}/voice` | POST | Upload a WAV voice sample |
| `/api/characters/{id}/avatar` | GET, POST | Read or upload a portrait |
| `/api/characters/{id}/knowledge` | GET | The five knowledge documents and entry counts |
| `/api/characters/{id}/knowledge/{category}` | PUT | Save one knowledge document (`timeline`, `stories`, `people`, `places`, `sayings`) |
| `/api/templates` | GET | List starter templates |
| `/api/settings` | GET, PUT | Read or change engine settings |
| `/api/history` | GET | Recent conversation turns |
| `/chat/text` | POST | Send `message` (and optional `direction`), receive a streamed reply |
| `/chat/image` | POST | Send an image and a message |
| `/voice/generate` | GET | Generate speech for `text` in the character's voice |
| `/stats` | GET | Memory and conversation counts |
| `/knowledge/facts` | GET | Timeline of facts |
| `/knowledge/export/csv` | GET | Export memories as CSV |
| `/history/export/evals` | GET | Export conversations as JSON |
| `/admin/upload_csv` | POST | Ingest a facts CSV |
| `/admin/upload_document` | POST | Ingest a PDF or text document |
| `/server/ip` | GET | The server's local network address |

---

## Project Structure

```
neurolous-character-actor/
├── backend/
│   ├── main.py                 # FastAPI server and routes
│   ├── characters.py           # Character sheets, storage, settings, migration
│   ├── acting.py               # Prompt building (the acting engine)
│   ├── knowledge.py            # Knowledge base documents and parsing
│   ├── character_templates/    # Starter characters; walt/ has a portrait and full knowledge base
│   ├── admin.html, chat.html, index.html
│   ├── neurolous_implementation_guide.html  # Dashboard
│   ├── tests/                  # pytest suite
│   ├── characters/             # Your cast (generated, not committed)
│   ├── config/settings.json    # Engine settings (generated)
│   ├── chroma_db/              # Vector database (generated)
│   ├── conversation_history.db # SQLite history (generated)
│   └── requirements.txt
├── data/                       # Example facts and writings
├── docs/                       # Walkthrough and screenshots
├── mobile/                     # Flutter app
├── CLAUDE.md
└── README.md
```

## Development

```bash
cd backend
pip install pytest httpx
python -m pytest tests -q
```

The tests replace the model with a fake, so they run without Ollama.

---

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags
```

If chat replies fail with a model error, update Ollama to a current release and run `ollama pull gemma4:e2b-it-qat` again.

### Replies Are Slow or the Machine Runs Out of Memory

Lower **Context length**, turn off **Think before speaking**, or choose a smaller model under **Admin > Engine**.

### Voice Not Working

- The voice engine loads the first time you press **Play voice**, which can take a while
- Ensure PyTorch and `chatterbox-tts` installed correctly
- Verify sufficient disk space and memory

### Mobile App Can't Connect

- Ensure both devices are on the same network
- Use the computer's local IP, not `localhost`
- Check firewall settings allow port 8000

---

## License

This project is open source under the MIT License.

---

## Contributing

Contributions are welcome!
