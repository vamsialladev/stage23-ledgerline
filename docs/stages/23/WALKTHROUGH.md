# Offline walkthrough

Ledgerline is fictional and the data is synthetic. Everything runs on your computer with Python 3.11 or newer. It needs no internet, account or key.

You will see the decision, change it, and follow one customer's challenge to its end. Allow about ten minutes.

## Start

From the repository folder:

```powershell
python -m meridian demo
```

```powershell
python -m meridian serve
```

Open http://localhost:8023. You start as the **Head of Product**. When a step asks you to be someone else, pick them under **Viewing as** and press **Switch**.

## 1. Read the decision

The page says **Hold the upgrade**: both models contribute $5,250 per 5,000 payments (synthetic · projected). The options, the disagreement and the review date are below it.

## 2. Try to change the answer

1. Open **Compare models**.
2. Set **New model, $ per attempt** to `0.20` and press **Compare with these numbers**.
3. The answer becomes **Run a limited pilot, subject to quality checks**, and the new model shows $7,500.
4. Press **Download this comparison (CSV)** to keep it.
5. Press **Back to the baseline**. Nothing in the original changed.

Try `0.59` and `0.60` to see where the answer turns. Break-even is $0.65. The pilot opens lower, at $0.59, because at that price the model still pays if its quality gain is at the low end of the range.

## 3. See where customers leave

Open **Plans and retention**. Three in four self-serve accounts are gone by week four. Further down, contribution turns into a loss of $18,920 once support and overhead are paid.

## 4. Settle a challenge

1. Switch to **Reviewer A**, open **Inbox**, and set **Show** to **Challenged by a customer**.
2. Open **CASE-000002**. Fernhill Bakery says, in Spanish, that this invoice was already paid. They also asked for a person.
3. The reference and amount are the same on both records. Leave **Keep the match**, write a reason, and press **Record decision**.
4. Press **Show the updated case**. The first decision, the challenge and your ruling are all in the history.
5. Under **Answer the customer**, write a short message and press **Send answer**.

## 5. See what the customer sees

Switch to **Fernhill Bakery**, open CASE-000002 and choose **Español**. The status says the match was checked again and confirmed, and your message is in the history. The customer cannot see your name or your notes, and can challenge again. A second challenge needs a reviewer who has not yet ruled on it.

## 6. Break a rule

As **Fernhill Bakery**, open http://localhost:8023/inbox. The page refuses you. The server makes that decision, not the browser.

## Reset

Press Ctrl+C to stop the app, then:

```powershell
python -m meridian reset
```

```powershell
python -m meridian demo
```

Reset deletes only the synthetic database and refuses any other file. The rebuilt files are identical every time.

To check the three stress cases (weak retention, negative margin, cheaper rival):

```powershell
python -m meridian scenarios
```

## If something goes wrong

| You see | Do this |
|---|---|
| "No data yet" | Run `python -m meridian demo` first |
| The port is in use | Add `--port 8030` to `serve`, and use that number in the address |
| "You cannot open this" | Switch to a person who is allowed, such as the Head of Product |
