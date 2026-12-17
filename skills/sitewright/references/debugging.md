# Fixing bugs

The fastest fix starts with a way to see the bug fail. Without that, every change is a guess.

1. **Reproduce.** Write down exact steps, the input, what happened and what should have happened. Get it failing on demand: a test, a script, or a browser run. If it only fails sometimes, find what varies (data, timing, browser, account).
2. **Shrink.** Remove steps and data until the smallest case still fails. A small failing case usually points at the cause.
3. **Read the evidence.** Console, network tab, server log, the actual response, the database row. State what you saw, not what you expect.
4. **Guess more than once.** List two or three possible causes, say what each predicts, and run the cheapest check that tells them apart. Change one thing at a time.
5. **Fix the cause.** A fix that hides the symptom (a try/catch that swallows, a retry, a longer timeout) is a last resort and is labelled as such.
6. **Prove it.** The reproduction now passes, a test that would have caught it stays in the suite, and the neighbouring flows still work.
7. **Report.** Cause, fix, how it was checked, anything similar that may be broken elsewhere.

If three fixes in a row fail, stop and follow "When something fails" in `SKILL.md`: say what was tried and offer two different directions.

## Production bugs

Reproduce on a copy of the data, never on live customer records. Check recent deploys and config first, because most outages follow a change. Roll back before debugging if customers are affected and a rollback is safe. Write down what happened for the owner in plain words.
