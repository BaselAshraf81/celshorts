# Captions and sound

Word timing, the voice options, AI narration, captions, sound effects, music, the mix and the final composite. Sound is part of the style: every event gets an effect.

Contents: 1 Word timing, 2 Voice options, 3 AI narration, 4 Captions, 5 Sound effects, 6 Music, 7 Mix and final composite, 8 What goes wrong.

## 1. Word timing

Time every word first. Every shot, action and caption hangs on the word times.

| Situation | Method | Kit |
|---|---|---|
| Voiceover with a word-times file next to it | `audio/voice.words.json` from any tool that gives word timestamps: a TTS service's alignment, ElevenLabs speech to text, Whisper run elsewhere | automatic, used first |
| Voiceover and Whisper installed | word timestamps from faster-whisper or openai-whisper, matched back to the script's spelling | automatic |
| Voiceover only | find the speech with ffmpeg silencedetect (noise -34 dB, silences of 0.22 s or more), then spread the script's words across it in proportion to their length | automatic fallback |
| Captions only | about 1.1 s per caption chunk, words spread inside each chunk | `Story(voice=None)` |

The word-times file has the voice file's name with `.words.json`. It holds a list of `{"word", "start", "end"}` in seconds, or `{"words": [...]}` the way speech-to-text services return it (`"text"` instead of `"word"` is fine; entries whose `"type"` is not `"word"` are skipped). The kit matches it to the script, so the captions keep the script's spelling.

1. Whisper needs the script too. If the user wrote their own script, ask for it, so the captions use their exact words.
2. `cel.py timing story.py` prints which method it used, the shot lengths and the pace. Run it again whenever the script or the voice changes.
3. Never install Whisper without asking (`pip install faster-whisper`, about 1 GB of models).

## 2. Voice options

Ask which one in Stage 0, in this order:

1. **The user uploads a voiceover.** Put it in `audio/` and set `Story(voice="audio/voice.wav")`. Check its length against the word budget (narrative-structure.md section 2). Time the words.
2. **You write a script for the user to record.** Hand over the approved script with the note: "Read at about 3.5 words per second with almost no pauses. Send a WAV or MP3." Plan the shots on estimated times (3.5 words per second), then re-time everything from the recording before Stage 5.
3. **An AI narrator.** Section 3.
4. **Captions only, no voice.** The captions carry the story at about 1.1 s per chunk. Sound effects still play.

Audio paths in `Story` are relative to the story folder.

## 3. AI narration

Offer it as option 3. Use it only when the user picks it.

**Recommended: ElevenLabs**, which also makes sound effects and music. Connect it the way the agent supports, with the user's own account:

| Agent | Connect |
|---|---|
| Claude Code | `claude mcp add --transport http elevenlabs https://api.elevenlabs.io/v1/mcp`, then `/mcp` in a session to sign in (OAuth, no API key) |
| Claude app | Customize, Connectors, add a custom connector with the URL `https://api.elevenlabs.io/v1/mcp` |
| Any agent | `npx skills add elevenlabs/skills` (text to speech, speech to text with word timestamps, sound effects, music), with the ElevenLabs CLI (`npm i -g @elevenlabs/cli`, then `elevenlabs auth login`) |

Use only its audio tools. The same connector can generate images and video; never use those here.

Other options:
1. **Free and offline:** Kokoro-82M, a small local voice model (Apache 2.0, about 330 MB, runs on a CPU, many stock voices, no cloning). Ask before installing it and put it where the user keeps large tools.
2. **Anything newer:** search for a current skill with `npx skills find text to speech`, and review it before use.

Rules:
1. **An original voice.** Use a stock voice, or design one from a text description, that fits the narrator, the era and the story's tone.
2. **Never clone or imitate a real person's voice.** No celebrities, politicians, creators or anyone who has not agreed. The user may clone their own voice through their own account. This is the same rule as never drawing a real living person. A historical figure gets an invented voice, never an imitation of their recordings.
3. **Pace.** Aim for about 3.5 words per second with almost no pauses. Generate the whole script in one take so the delivery stays even. If the length is off the word budget by more than 10 percent, adjust the speed setting and generate again; never cut words to fit.
4. **Word times.** Save word timestamps as `audio/voice.words.json`: the service's alignment if it returns one, or its speech to text with word timestamps run on the finished file (section 1).
5. **Rights and labels.** Check that the user's plan allows commercial use and whether it needs attribution; free plans often restrict both. Tell the user the narration is AI, and follow the platform's labelling rules for AI audio.
6. **Keys.** Use OAuth sign-in where the service offers it. Otherwise the user types the key at a prompt or sets it in their environment. Never write a key into project files.

## 4. Captions

| Property | Value | Kit default |
|---|---|---|
| Colour | yellow `#ffe21a` | `CAPTION` |
| Font | bold and rounded | Fredoka 700, bundled (SIL Open Font License) |
| Outline | dark ink `#170b08`, about 12 percent of the font size | stroke on the text only |
| Size | about 8.8 percent of the short side (95 px at 1080), shrunk to fit 88 percent of the width | `rel_size=0.088` |
| Position | lower middle of the frame, centred | band at 73.5 percent of the height |
| Words per chunk | 1 to 3, at most about 16 characters, breaking at punctuation | `chunk_words(max_words=3, max_chars=16)` |
| Timing | a chunk appears when its first word starts and stays until the next chunk | |
| Entry | dim (45 percent) for 3 frames, then full | `dim_frames=3` |
| Case | as written | `Story(upper_captions=True)` for capitals |

Rules:
1. Burn the caption on after the finish, so the text stays crisp. Never run the old-cartoon pass over captions.
2. Keep captions clear of faces and hands. The kit places each chunk once per shot: it builds a mask of the face and hand parts across the chunk's frames and picks the first clear band, trying 73.5, 80, 66.5, 86 and 60 percent of the height. Clear means less than 2 percent of the text over a face or hand.
3. A caption never moves while it is on screen.
4. If no clear spot exists, the audit warns with the number of frames. Reframe the shot (aim the face higher with `aim(eyes=0.32)`, or pull wider) until it is clear.
5. No other text on screen unless the user asks. Props never carry words (set-and-lighting.md section 8).

## 5. Sound effects

Every event gets an effect. Silence is only for a user who asks for it (`Story(synth_sfx=False)`).

Placement:
1. One effect per event, each peaking on its impact frame. The kit finds each sound's loudest moment and starts it early by that much.
2. About 8 effects per 10 s. The audit accepts 6 to 10.
3. All effects sit under the voice (section 7).
4. The kit generates the events from the plan:

| Event | Effect |
|---|---|
| a whip | whoosh at the shot change |
| a shock or fear cue | sting |
| an anger cue, an impact | hit |
| a punch-in on a reveal, a prop appearing | chime |

5. Add events by hand for everything else that makes a noise: a prop landing, a door, a splash, a laugh. Every noun that makes a sound when it acts gets one.

Where each sound comes from, first match wins:
1. **A file named on the event**, for a sound only that moment has: `Shot(sfx=[("w:coin", "sfx/coin-clink.mp3"), (1.2, "pop")])`.
2. **A pack** in `sfx/`, sorted by file name (`Story(sfx_pack="sfx")`). Use the user's pack if they upload one, or generate one (below).
3. **The kit's synthesised effects**: plain whoosh, sting, hit, chime and pop, for every event nothing else covers.

| Kind | Pack file names containing |
|---|---|
| whoosh | whoosh, swoosh, swish, whip, woosh, swipe, transition |
| sting | sting, stinger, shock, dun, orchestra, brass, drama, gasp |
| hit | hit, impact, punch, thud, slam, bang, boom, knock, smack |
| chime | chime, ding, bell, sparkle, shine, reveal, twinkle, magic, glint |
| pop | pop, bubble, click, blip |
| coin | coin, cash, money, jingle |

Generating a pack (ElevenLabs sound effects through its connector or skills, or another sound model):
1. Ask the user first, as with any paid service.
2. Write one short prompt per sound, in old-cartoon terms: "cartoon slide whistle swoosh", "brass orchestra sting, comic", "wooden mallet bonk", "tiny bell chime sparkle". Keep each 0.3 to 2 s.
3. Make 2 or 3 of each kind (`whoosh-1.mp3`, `whoosh-2.mp3`) so repeats rotate, plus one file per special event.
4. Check without listening: after `cel.py render`, read the `sound` list in `report.json`. Every event shows its kind or file and its impact time.

## 6. Music

Optional. The source style does not call for music, so add it only when the user wants it (ask in Stage 0).

1. **Style:** old-cartoon scoring: piano, brass, woodwinds, pizzicato strings, tempo matching the story's energy. Instrumental only under narration.
2. **Source:** the user's track, or generated (ElevenLabs music, with an instrumental prompt), with the same rights check as narration.
3. **Level:** `Story(music="audio/music.mp3")`. The kit loops it to the video's length, fades it in over 0.5 s and out over the last 1.5 s, and sets it about 18 dB under the voice's loud parts, ducked a further 8 dB while the voice talks (`music_db` changes the level). Without a voice it sits under the effects.
4. Stings stay effects. Never let the music cover a sting or a hit.

## 7. Mix and final composite

1. The voice is on top. Effects sit about 9 dB under the voice's loud parts and duck a further 4 dB while the voice talks. Music sits under both. With no voice, effects and music play at fixed levels.
2. Add sound last, with the video stream copied. Never re-encode the picture to add sound:

```
ffmpeg -i video.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest final.mp4
```

3. Check the result with `ffprobe final.mp4`: one h264 video stream at 1080x1920 and 30 fps, one audio stream, and the two durations within one frame of each other.

`cel.py render` does all of this and writes `video.mp4`, `mix.wav` and `final.mp4`.

## 8. What goes wrong

| Problem | Fix |
|---|---|
| Captions drift away from the voice | Save word timestamps as `voice.words.json`, or re-time from the recording; check the script matches what was said |
| Captions sit on a mouth or a hand | Reframe the shot; never accept the overlap |
| Text looks soft or grainy | The finish ran after the captions; burn captions last |
| Chunks of 4 or more words (other pipelines) | Chunk like the kit: 1 to 3 words, about 16 characters, break at punctuation |
| A silent stretch | An event without a sound; the kit's synthesised effects cover every event unless `synth_sfx=False` |
| Effects or music drown the voice | Keep the default levels; lower `music_db` |
| An effect lands late | Its file has a long lead-in; the kit aligns the peak, so check the file plays its hit at its loudest point |
| The AI narration rushes or drags | Adjust the speed setting and generate again; never cut words to fit |
| Re-encoded picture when adding sound | Use `-c:v copy` |
