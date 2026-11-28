# Captions and sound

Word timing, the three voice paths, captions, sound effects, the mix and the final composite.

Contents: 1 Word timing, 2 Voice paths, 3 Captions, 4 Sound effects, 5 Music, 6 Mix and final composite, 7 What goes wrong.

## 1. Word timing

Time every word first. Every shot, action and caption hangs on the word times.

| Situation | Method | Kit |
|---|---|---|
| Voiceover and Whisper installed | word timestamps from faster-whisper or openai-whisper, matched back to the script's spelling | `time_words(script, voice)` picks it automatically |
| Voiceover, no Whisper | find the speech with ffmpeg silencedetect (noise -34 dB, silences of 0.22 s or more), then spread the script's words across the speech in proportion to their length | automatic fallback |
| Captions only | about 1.1 s per caption chunk, words spread inside each chunk | `Story(voice=None)` |

1. Whisper needs the script too. If the user wrote their own script, ask for it, so the captions use their exact words.
2. `cel.py timing story.py` prints which method it used, the shot lengths and the pace. Run it again whenever the script or the voice changes.
3. Never install Whisper without asking (`pip install faster-whisper`, about 1 GB of models).

## 2. Voice paths

Ask which one in Stage 0.

1. **The user uploads a voiceover.** Put it in the project's `audio/` folder and set `Story(voice="audio/voice.wav")`. Check its length against the script's word budget (narrative-structure.md section 2). Time the words.
2. **You write a script for the user to record.** Deliver the approved script with the recording note: "Read at about 3.5 words per second with almost no pauses. Send a WAV or MP3." Plan the shots on estimated times (3.5 words per second), then re-time everything from the recording before Stage 5.
3. **Captions only, no voice.** The captions carry the story at about 1.1 s per chunk. Sound effects still apply if there is a pack or the user approves synthesised ones.

## 3. Captions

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

## 4. Sound effects

Ask in Stage 0 whether the user is uploading a sound effects pack.

1. **Pack uploaded:** put it in the project's `sfx/` folder and set `Story(sfx_pack="sfx")`. The kit sorts files by name:

| Kind | File names containing |
|---|---|
| whoosh | whoosh, swoosh, swish, whip, woosh, swipe, transition |
| sting | sting, stinger, shock, dun, orchestra, brass, drama, gasp |
| hit | hit, impact, punch, thud, slam, bang, boom, knock, smack |
| chime | chime, ding, bell, sparkle, shine, reveal, twinkle, magic, glint |
| pop | pop, bubble, click, blip |

   Rename files that do not sort, or tell the user which kinds are missing.
2. **No pack:** ask whether to synthesise plain effects in code (`Story(synth_sfx=True)`). If the user says no, render without effects.

Placement:
1. One effect per event. The kit generates them from the plan:

| Event | Effect |
|---|---|
| a whip | whoosh at the shot change |
| a shock or fear cue | sting |
| an anger cue, an impact | hit |
| a punch-in on a reveal, a prop appearing | chime |

2. Add effects by hand for anything else: `Shot(sfx=[("w:slam", "hit"), (1.2, "pop")])`.
3. Each effect's peak lands on its impact frame. The kit finds each file's loudest moment and starts the file early by that much.
4. About 8 effects per 10 s. The audit accepts 6 to 10.
5. All effects sit under the voice (section 6).

## 5. Music

The style does not call for music. Add it only if the user asks or uploads it. Then keep it under the voice and the effects, and duck it while the voice talks.

## 6. Mix and final composite

1. The voice is on top. Effects sit about 9 dB under the voice's loud parts and duck a further 4 dB while the voice talks. With no voice, effects play at a fixed level.
2. Add sound last, with the video stream copied. Never re-encode the picture to add sound:

```
ffmpeg -i video.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest final.mp4
```

3. Check the result with `ffprobe final.mp4`: one h264 video stream at 1080x1920 and 30 fps, one audio stream, and the two durations within one frame of each other.

`cel.py render` does all of this and writes `video.mp4`, `mix.wav` and `final.mp4`.

## 7. What goes wrong

| Problem | Fix |
|---|---|
| Captions drift away from the voice | Re-time from the recording; check the script matches what was said |
| Captions sit on a mouth or a hand | Reframe the shot; never accept the overlap |
| Text looks soft or grainy | The finish ran after the captions; burn captions last |
| Chunks of 4 or more words (other pipelines) | Chunk like the kit: 1 to 3 words, about 16 characters, break at punctuation |
| Effects drown the voice | Keep effects at the default level under the voice |
| An effect lands late | Its file has a long lead-in; the kit aligns the peak, so check the file plays its hit at the loudest point |
| Re-encoded picture when adding sound | Use `-c:v copy` |
