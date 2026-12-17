# Neurolous Character Actor: Walkthrough for Slides

One section per slide: a title, the image to place, two or three bullets, and a line of speaker notes. The images in `docs/screenshots/` are 1920x1080 (16:9) PNGs, so they fill a widescreen slide without cropping. `09-mobile-chat.png` and `10-mobile-cast.png` are the raw portrait phone captures, and `docs/images/walt-workshop.jpg` is Walt's full workshop photo, if you prefer to lay those out yourself.

The conversations shown are real replies from `gemma4:e2b-it-qat` running locally. Walt Brooks is a fictional demo character.

---

## Slide 1: Meet Walt

**Image:** `screenshots/00-meet-walt.png`

- Walt Brooks, 78: retired Air Force mechanic and shop teacher from Macon, Georgia
- Talks with his granddaughter Maya, 9, whom he calls "sweet pea"
- Preloaded, so the app works the moment it is installed

**Notes:** Everything Walt says in the next slides comes from two things: a one-page character sheet and a small knowledge base written in his own words.

---

## Slide 2: An AI actor for any character

**Image:** `screenshots/01-home.png`

- Describe a character; a local AI model performs it
- Original, fictional, historical or memorial characters
- Runs entirely on your own computer

**Notes:** Neurolous started as a griefbot. The same engine now plays any role.

---

## Slide 3: The character sheet

**Image:** `screenshots/02-character-sheet.png`

- Who he is, how he speaks, what he wants, what he won't discuss
- Who he is talking to: Maya, his granddaughter
- Example lines set the voice

**Notes:** The sheet answers the actor's nine questions. "What's in my way?" becomes the Boundaries field: money, health details and family disagreements.

---

## Slide 4: The knowledge base

**Image:** `screenshots/03-knowledge-base.png`

- Five documents: life timeline, stories, people, places and objects, sayings
- First person, specific details, one topic per heading
- Walt's has 15 dated facts, 12 stories, 7 people, 9 places and objects, 8 sayings

**Notes:** The model copies the voice of its sources, so the stories are written the way Walt would tell them. Each heading is retrieved on its own.

---

## Slide 5: Ask for a story

**Image:** `screenshots/04-chat-story.png`

- "What was your first Christmas away from home like?"
- Walt tells the cookie tin story: Texas, 1967, forty homesick boys, one tin
- He remembers it on the next question

**Notes:** The details come from the Stories and Places documents. Story first, then the lesson: "You share what you have."

---

## Slide 6: Limits and boundaries

**Image:** `screenshots/05-chat-limits.png`

- Money question: "That's grown-up business, sweet pea."
- Unknown fact: "I don't recall the principal's name."
- He declines or admits a gap instead of inventing an answer

**Notes:** A small local model does not follow this perfectly every time. In testing it once invented a detail, so treat the limits as strong guidance, not a guarantee.

---

## Slide 7: Any character, any world

**Image:** `screenshots/06-chat-historical.png`

- The same engine plays a Roman Stoic tutor
- Knowledge limits keep a character inside its era

**Notes:** Four starter templates ship alongside Walt: original, fictional, historical and memorial.

---

## Slide 8: Direct the scene

**Image:** `screenshots/07-chat-fictional.png`

- A director's note steers the performance
- The character acts on it without mentioning it

**Notes:** The note says the captain is secretly worried about fuel. Asked what is wrong, he deflects.

---

## Slide 9: See what a character knows

**Image:** `screenshots/08-dashboard.png`

- Memory counts and a timeline of dated facts
- Conversation totals
- Export memories and conversations for research

**Notes:** The export feeds the neurolous-evals safety research toolkit.

---

## Slide 10: Take it mobile

**Image:** `screenshots/11-mobile-slide.png`

- iOS and Android app, connected over your home network
- Hold to speak; hear replies in the character's voice
- Switch characters from the top bar

**Notes:** The phone is only a client. The model and all data stay on your computer.

---

## Slide 11: Private by design

**Image:** none (text slide)

- No cloud: the model, memories and conversations stay on your hardware
- Rights required to portray any real person, living or dead
- The actor is instructed to say it is an AI when someone sincerely needs to know

**Notes:** Small local models follow instructions imperfectly, so the honesty instruction is guidance for the actor, not a guaranteed safety system.

---

## Slide 12: What you need

**Image:** none (text slide)

| | Minimum (text chat) | Recommended (with voice) |
|---|---|---|
| Mac | Apple Silicon, 8 GB memory | Apple Silicon, 16 GB memory |
| Windows PC | Windows 10/11, 4-core CPU, 8 GB RAM | 16 GB RAM, NVIDIA GPU with 6 GB+ VRAM |
| Disk | 8 GB free | 15 GB free |

**Notes:** The default model is a 4.3 GB download and was measured at about 4.6 GB of memory on Apple Silicon. The other figures are estimates.
