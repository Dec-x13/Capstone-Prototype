# Live demo script: graded defense, December 15 (7 to 8 minutes)

The demo runs in **Presenter mode** and follows the app's **Guided demo**: six steps, each answering one question
the panel is likely to ask. Presenter mode follows Section 4.2.3: the demo uses only the two researchers' own
Messenger exports, shows the behavior-only pipeline of Table 4.8, is not an evaluation, and draws no performance
figures. So in presenter mode the app hides the Content + behavior page, the Word lists page, the everyday-user
view and **Run 20 times**.

## Before the panel arrives (5 minutes)

- Run `run_demo.bat` and open <http://localhost:8501>. Set browser zoom to 100–125% for the projector.
- Keep both exports **outside** the repo. Each can be the unzipped folder or the folder of Facebook's `.zip` parts
  (read in place, nothing extracted). A large export takes about 15 to 20 seconds to load.
- Open the sidebar's **Startup check**. It should end with "Ready for the demo": Python 3.11, offline, sample data
  found, last test run passed. If the test line is missing, run `.venv\Scripts\python -m pytest` once.
- Load both exports on **Load data** (your export as user A, your partner's as user B). If either fails, press
  **Use the sample instead** (sidebar, or under the error).
- On **Check a window**, find a window you want to show and type its number into the sidebar's
  **Rehearsed window number**. The **Rehearsed window** button jumps back to it.
- Settings: k = 5, N = 100, context matching on, all chats. Then turn on **Presenter mode** and **Guided demo**.
  The step bar should say "Step 1 of 6".
- Use the light theme (Streamlit menu ⋮ → Settings → Light). Turning off Wi-Fi is optional and shows the app runs offline.
- Keep a second terminal open in the project folder for the extraction preview (extra at the end).

Each step below has a one- or two-sentence script and a fallback. Press **Next** in the step bar to move on.

---

### Step 1 of 6 · Home · "What problem does this solve?" (≈45 s)
> "Juan's account is taken over, and within minutes five friends get a GCash request. They trust it because it comes
> from an old friend, and Messenger's warnings focus on new contacts. Our idea: each person chats in their own way,
> so when the account stops sounding like the owner, that is worth checking."

**Fallback:** if the page is slow, read the three numbered cards aloud: learn the normal, compare, explain.

### Step 2 of 6 · Load data · "What data do you take, and what do you throw away?" (≈1 min)
> "Only my own sent text messages are kept, and contacts become codes like R07. Other people's messages, media,
> calls and duplicates are dropped while the export is read, offline. There is no message text on this screen."

Point at the big number, the date range and **Dropped before analysis**.
**Fallback:** if the export fails, press **Use the sample instead**. In presenter mode every page then shows
"Invented sample users. No real person's data." Say so aloud.

### Step 3 of 6 · Your baseline · "What does normal look like for this person?" (≈1 min)
> "The baseline is my 100 messages just before the ones being checked; the 5 newest messages are one window. This
> line is my normal: when I'm active, how long my bubbles are, my language mix, and how I laugh."

Point at the chat mix and days covered, and at **Words with a language tag** ("the word lists are preliminary").
**Fallback:** if the charts are slow, the profile line and the facts above them are enough.

### Step 4 of 6 · Check a window · "Does the owner's own new message look normal?" (≈1 min)
Press **Rehearsed window** (or **Latest**).
> "This is my own real window. Read the card top to bottom: the level, how many of six behavior groups changed,
> the top reason, and what it was compared with. My own messages should mostly be Low; a few changes are normal."

If asked about little history: "With fewer than 50 messages there is no risk level, only the content check; up to
200 the card says Limited history (Table 4.7)." The **Questions you may have** section on this page has it.
**Fallback:** if the rehearsed window shows Medium, say: "This is natural variation; a Medium is a reason to check,
and the card says what changed." Then press **Latest**.

### Step 5 of 6 · Simulate · "What happens when someone else writes?" (≈1.5 min)
Keep **Normal timing** and press **Run simulation**.
> "Three columns. One: my own later messages. Two: my own messages from another time, inserted the same way as the
> test. Three: my partner's messages inserted. If only the third column changes, the system reacts to a different
> writer, not to my ordinary days or to how the test was built. This is a demonstration, not an evaluation."

Optional: switch to **Takeover timing**, press **Run again** once, and say the line on screen: the timing itself is
unusual, so column 2 can change too; compare columns 2 and 3. There is no Run 20 times in presenter mode: a count out
of 20 would read like a performance figure (Section 4.2.3).
**Fallback:** if a column looks the same as the others on your exports, say so plainly: "On these two people the
difference is small here; the study measures this properly in Experiments 1 to 4." Then press **Run again** or use
the sample.

### Step 6 of 6 · About · "What does this not claim?" (≈45 s)
Scroll to **Limitations**.
> "This demo uses only our own two exports (Section 4.2.3). It gives no performance figures. A change is a reason
> to verify, not proof. The tagger will be checked against 504 hand-labeled words, 84 from each language
> combination. The Low, Medium and High lines are prototype cutoffs; the study sets them on validation data, High at
> precision 0.90 and Medium at 0.70. And with fewer than 50 messages there is no behavioral risk level."

**Fallback:** read the Limitations bullets aloud.

### Extra if time allows · extraction preview (≈30 s)
```
.venv\Scripts\python extract\extract_features.py "C:\thesis-data\me" --owner "My Name" --preview
```
> "Participants run this after ethics clearance. It shares only timestamps, codes, numbers and salted hashes."

---

## Outside presenter mode
With presenter mode off, the Guided demo has seven steps (it adds Content + behavior), Simulate has **Run 20 times**,
and the last step offers the everyday-user view. Use this only for questions after the demo, never as results:
those pages use invented users or go beyond Table 4.8.

## If everything fails
1. Press **Reset**, then **Use the sample instead**. Every step works on the sample; the banner and label stay visible.
2. If the app will not start: `.venv\Scripts\python -m pytest` shows the pipeline tests passing, and the steps above
   can be walked through from screenshots.

## Questions
See `PANEL_QA.md` for the seventeen most likely questions. Each page also has a closed **Questions you may have**
section at the bottom.
