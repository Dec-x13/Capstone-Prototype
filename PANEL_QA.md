# Likely panel questions

Short answers, each tied to the manuscript. No results are claimed. Section numbers are the ones the prototype cites;
check them against the final manuscript before the defense.

| # | Question | Short answer | Manuscript |
|---|---|---|---|
| 1 | How accurate is it? | Not measured yet. This prototype only shows the pipeline works end to end. Experiments 1 to 4 will measure it on labeled data. | Section 4.4 |
| 2 | Isn't a long paragraph just the owner explaining something? | It can be, so one feature never decides alone. The card counts how many of six behavior groups changed and says whether the change is in topic-independent habits or only in length. | Table 4.4, Section 4.2.3 |
| 3 | Why is a window Low when 3 of 6 groups changed? | The level comes from how unusual the whole pattern is for this owner (the detector score), compared with the owner's own held-out windows. Groups changing is common; High also needs a rare score. | Section 4.2.2 |
| 4 | Why does High need at least two groups? | So one odd feature, like an emoji-heavy window, cannot reach High alone. | Section 4.2.2 |
| 5 | How did you set Low, Medium and High? | Prototype cutoffs: the 95th and 99th percentile of the owner's held-out baseline windows. The study sets risk levels on validation data: High at precision 0.90, Medium at 0.70. | Section 4.2.2 |
| 6 | Why 100 messages for the baseline? | It is the starting value. Research question 3 tests baselines of 50 to 200 messages. | RQ3 |
| 7 | What if the owner mostly chats in groups? | The baseline page shows the one-to-one vs group mix and the days covered, and the baseline can use one kind of chat. Context matching also compares with the same kind of chat. | Section 4.2.3 |
| 8 | Why not just look for scam words? | Money requests appear in honest messages, and takeovers can happen without them. The study compares behavior-only, content-only and hybrid approaches. | RQ1, RQ2, Section 4.4 |
| 9 | Why simulate instead of using real takeovers? | Real takeovers are rare and private. The study uses reported, staged and imitation scenarios; the demo inserts a different writer and labels it simulated. | Section 4.1.3, Table 4.3 |
| 10 | Doesn't inserting messages leave traces the system picks up? | That is what the self-insertion column tests: the owner's own messages inserted the same way should stay mostly Low under normal timing. | Section 4.1.3 (self-insertion control) |
| 11 | Where do the takeover time gaps come from? | They are provisional values in the config. They will be replaced by the gaps in donated reported-takeover messages. | Sections 4.1.3, 4.3.2 |
| 12 | Do you store our messages? | No. Text stays in memory, is turned into numbers, and is never written to disk, logs or caches. Contacts become codes and anything shown is masked. | Section 4.2.3 |
| 13 | How do donors share takeover messages safely? | With the same offline program: they pick only the other account's messages, confirm how they know, and names, numbers, links and dates are removed before saving. A researcher checks the file again. Donated messages are used only if the ethics committee approves a waiver and the account owner gives permission, which the donor must tick. | Section 4.3.2 |
| 14 | How do you tell Bikol from Tagalog when words overlap? | Words in more than one list are tagged ambiguous and left out of code-switching pairs. The lists are preliminary; native speakers will expand them and the tagger will be checked against 504 hand-labeled words, 84 from each of the six language combinations. | Table 4.4, Section 4.2.1 |
| 15 | Is this a Messenger plug-in? | No. It is an offline analysis of an exported copy of the messages. Integration is out of scope. | Section 1.4 |
| 16 | What if someone has very few messages? | Fewer than 50 messages before the window: no baseline and no behavioral risk level, only the content indicators. From 50 up to the recommended size (provisionally 200, set by Experiment 2): a risk level with a Limited history tag. Fewer than 10 earlier windows to the same person or kind of chat, or a person never messaged before: compared with the whole baseline, and the explanation says so. | Table 4.7 |
| 17 | Why does the demo not run it 20 times? | Section 4.2.3 says the demo draws no performance figures, and a count out of 20 reads like one. Presenter mode shows single runs only; the study measures performance in Experiments 1 to 4. | Sections 4.2.3, 4.4 |
