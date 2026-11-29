# Personal Legal AI Benchmark

Last updated November 2026.

Public leaderboards tell you how models do on someone else's tests. This guide helps you build a small test from your own matters, so that when a new model or tool comes out, you can see whether it does your work better than what you use now. You'll end up with a set of real assignments, the answers you'd accept, and a report that compares setups on the same assignments.

You can hand this repo to your AI assistant and ask it to help you build your benchmark. [AGENTS.md](AGENTS.md) tells it what it does, what you decide, and where it has to stop and wait for you.

## Before you start

- The benchmark reflects one lawyer's actual work and can be used in any practice area.
- The best starting materials are matter folders with .docx and .pdf files, and .eml (saved emails).
- If you have a playbook or other guidance that summarizes your preferences, it's useful for drafting tests (step 3). It isn't required.
- You have an AI assistant, such as Claude or ChatGPT, on a platform you already trust with live client information. The guide calls it your assistant. I'll let you determine what standards apply there. My 2¢ is that a business plan for Claude or ChatGPT is probably OK, but that isn't legal advice and I can't and don't want to make that call for you. ABA Formal Opinion 512 (July 2024) is a good starting point for the questions to ask.
- Check your firm's policies before you copy matter files out of your document management system or install software on a firm computer.

### Choose a track

Steps 1 to 4 are the same for everyone. Step 5 has two tracks.

- **Manual track.** You run each test yourself in a fresh chat and record the results in a spreadsheet. You need nothing beyond the chat apps you already use. It works best at about 6 matters and 2 or 3 questions.
- **Automated track.** Your assistant uses the simple runner in this repo to run the tests and grade the answers on your computer. This needs a version of your assistant that can run software, such as Claude Code or Codex. You can grow to 20 to 30 matters and rerun everything with one request. This track assumes you're comfortable installing software, or know someone who is, and that your firm allows it.

Before you start, multiply your matters by your questions. That's how many answer keys you'll check and how many tests each setup runs. As a rough guide, each key takes 10 to 15 minutes of your time to approve with your assistant. Start either track with a first round of about 3 matters and 2 questions, which is 6 keys and 1 to 2 hours of your time. Grow once that round works: to about 15 tests on the manual track, or toward 20 to 30 matters on the automated track.

### Terms

- **Packet:** the files a model gets for one test, limited to what you had when the question came up.
- **Answer key:** the points you'd expect a good answer to contain, each tied to the file that supports it.
- **Pass rule:** what makes an answer usable on the first try, and which mistakes make it unusable even when the rest is right.
- **Assistant:** the AI you already use and trust with client files. It helps you build the benchmark: it de-identifies the files, drafts the answer keys with you, and writes the report. On the automated track, it also operates the runner. It sees everything, including your keys.
- **Setup:** what you're testing, meaning a model plus the app or tool you use it through and its settings. The same model can do better or worse in different apps. A setup sees only the packet and the question.
- **Judge:** the one model you choose to grade answers against your keys. You check it against your own grades before relying on it. It sees the question, the packet, the key, and one answer, but not which setup wrote it.
- **Runner:** the program the automated track uses to send tests to each setup, save the answers, and have the judge grade them. It's a program, not another AI.

One model can fill more than one role. Your assistant is often also your baseline setup, for example. Keep each role in its own fresh chat with memory turned off, so nothing one role has seen carries over to another. Your assistant has seen your keys, so if it answers a test in a chat that remembers them, the test isn't fair.

## Steps

1. **Gather a sample.** Pick matters that represent typical examples of your practice, plus a few that are exceptionally complex, subtle or difficult. Mark which are which before you see any results.

   - Start small. For the first round, pick about 3 matters, including at least 1 hard one. Add more once the first round works.
   - For each matter folder, keep the files in pretty much the same shape as you left them when you concluded the matter. You want this to represent a realistic scenario, even if it's messy.
   - I like to keep a clean separation, so I make a copy of the matter folders I'm going to use for my personal benchmark and store those apart from my real working folders. We're going to make some changes to the benchmark copies, and you don't want to corrupt your working folders. Keep the copies out of folders that sync to the cloud, such as iCloud, Dropbox, OneDrive, or Google Drive, unless your firm allows client files there.
   - For emails, if your assistant can already access your work email, ask it to pull all the messages relating to one of your example matters, and save them as .eml files in an `Emails` subfolder inside the benchmark copy of your matter folder. If your assistant isn't connected to your email, just do it manually: search your email for the matter and/or the people you worked with, and save the emails into your benchmark matter folder.
   - Set one or two matters aside for trying out your questions and grading before the real comparison. In a 3-matter first round, set aside one. Keep closely related matters together, so a second version of the same deal doesn't end up on both sides.

2. **De-identify the materials.** You'll be sending these files to services you may not have vetted the way you vetted your assistant: other model providers, a gateway, chat apps you're trying out, and the judge. De-identifying limits what those services see. It doesn't limit what your assistant sees, because your assistant reads the originals to de-identify them. That's why this step belongs to your assistant and not to a service you're trying out.

   - The goal isn't to make re-identification impossible. A combination of ordinary facts can still point to a client, so check each service's terms on data retention and training before you send it anything. API terms can differ from the business-plan terms you rely on for chat.
   - I've had a lot of success giving this task to one of the more capable models (e.g., GPT-6.1 Sol Extra High or Claude Opus 5.5 Extra High, as of November 2026).
   - Have your assistant make a de-identified copy of each benchmark folder. Then have it audit the copy in a separate chat, or use another platform you trust with client files. Keep going until you're comfortable that it caught everything you care about.
   - Check that the copies still support the same legal conclusions. Changing two company names to the same fictional name, for example, can change the answer to a party-extraction test. Keep governing law, jurisdiction, amounts and the order of dates unless they identify the matter. If they do, change them in a way that doesn't change the answer.
   - You'll end up with three versions of each matter: your working folder, the benchmark copy with emails added, and the de-identified copy. The middle copy holds raw client files outside their usual home. Keep it only as long as you need it to fix de-identification problems, and store it where your firm's records policy allows.
   - [Prompt 1: Make a de-identified copy](prompts/de-identify-matter.txt)
   - [Prompt 2: Audit the de-identified copy](prompts/audit-de-identification.txt)

3. **Choose the assignments.** Pick work that comes up again and again in your practice. The best test questions have an answer you can check against the files in a few minutes, and that two lawyers who know the matter would agree on.

   - Start from questions clients ask you, then tighten each one until it has a definite answer:
     - Instead of "What's our liability exposure?", ask questions like "What is the cap on Seller's liability?", "What exceptions apply to Seller's liability cap?", or "Which clauses address Seller's liability?"
     - Instead of "What's the status?", ask "Which points raised in the term sheet are still unresolved?", "Who owes the next turn?", "What needs to happen before final signatures can be collected?", "Who needs to sign the final documents?", or "Is the contract finalized and signed by all parties?"
     - Instead of "What are the next steps?", ask "List every deadline in the next 60 days, with its date and the party it binds."
     - Instead of "Can we get out of this?", ask "Can Buyer terminate for convenience?" or "How much notice must Buyer give to terminate for convenience?"
   - Say in the question what the answer should look like: a date, an amount, a yes or no, or a list where every item has the same details. That shape becomes your answer key, and grading becomes checking each item.
   - Ask one thing per question. "Identify the risks and recommend changes" is two tests. A list counts as one thing when every item has the same details, and asking for the file or clause behind the answer doesn't count as a second question.
   - For your hard matters, look for questions with a trap that a careless reader falls into: a later email that changes a term, a defined term that narrows a clause, or a deadline that runs from a different event than you'd expect. These still have one right answer, so they're still easy to grade. The [sample benchmark](examples/sample-benchmark) has two examples.
   - If drafting is a big part of your work, include one drafting task, such as marking up a contract against your usual positions or drafting a client email on the open points. There's no single right answer, so you'll score it against a checklist of what the draft must and must not do. A playbook is a natural source for that checklist. Keep drafting and other open-ended tasks to one or two, because they take the longest to grade.
   - Your preferences count. If you'd only accept an answer that takes your usual position, write that position down so it can be checked.
   - Pick tasks you can use on several of your sample matters. You should end up with 2 or 3 tasks on the manual track and up to 10 on the automated track.

4. **Write the answer keys with your assistant.** For each task and each matter where it applies, work with your assistant to write down the answer you'd accept. Do this before you compare any models.

   - Make sure the packet doesn't give away the answer. A common mistake is including something written after the question came up, such as an "all issues resolved" email in a packet that asks which points from the term sheet are still open. The model then copies the answer instead of working it out. You don't have to hunt for these yourself. The answer key prompt has your assistant check each packet for anything that leaks the answer, including quoted threads, attachments, and tracked changes, and tell you which file to fix.
   - Give your assistant the packet, the question, and the answer key prompt, one matter at a time. It checks the packet for leaks, then checks that the files support one answer to your question and suggests tighter wording if they don't. Then it drafts the key and walks you through it point by point: the finding, the passage that supports it, and why it matters. Approve, correct, or reject each point before moving on. Going point by point makes you check each answer against the files instead of approving a polished draft as a whole. [Draft an answer key](prompts/draft-answer-key.txt)
   - A finished key has one point per line, each tied to the file that supports it. For a list, it names every item you expect and what counts as a match. For a drafting task, it says what the draft must include and what it must not do. If the files support more than one answer, it says what else you'd accept.
   - The key ends with a pass rule: what makes the answer good enough to use, and which mistakes would make you send it back. A model could find nine of ten parties and still miss the guarantor your client can collect from. If the files leave a question open, the key says when "we can't tell from these documents" is the right answer.
   - If you can't approve a point in about a minute by reading the passage it cites, the point is too loose, or the question is. Tighten it before you move on.
   - When the walk-through ends, ask yourself what's missing. Your assistant's blind spots can end up in the key, which matters most if it's also one of the setups you'll test. Having a model from another provider review the key can catch what it left out.
   - Keep the keys out of every setup's reach. On the manual track, never attach a key or paste it into a test chat. On the automated track, the runner keeps each key next to its packet and never sends it to a setup, so don't point a chat app at the benchmark folder.

5. **Run the tests.**

   On both tracks:

   - Use a setup you already work with as your baseline.
   - Choose one judge and stick with it. Where you can, pick a model from a different provider than the setups you mainly want to compare, because models tend to favor answers that sound like their own. Save the judge's model, settings, and grading instructions.
   - Check the judge before trusting it. On your tryout matters, grade a few answers yourself with the model names hidden. Include a plausible answer with a serious mistake if you have one. Have the judge grade the same answers. If it gives credit you wouldn't, tighten the rule and try it on another answer. Keep those graded answers and recheck the judge against them each round.
   - Give every setup the same packet and question in a fresh chat, with memory, web search, and access to other work files turned off. If you also want to test an app's extra features, record what you turned on and treat it as a different setup. Keep answer keys, earlier answers, and later matter files out of reach. This matters most when your assistant is also a setup, because it has seen your keys.
   - Decide your limits on time and retries before you start. Count the first attempt, including failures.

   **Manual track**

   - Copy the [scoresheet template](templates/scoresheet.csv) into a spreadsheet. Each row is one test on one setup. In the result column, write completed, failed, refused, or not run.
   - Run each test in a fresh chat: attach the packet, paste the question, and save the full first answer.
   - Grade each answer in its own fresh chat with your judge, one answer per chat. Grading many answers in one long chat makes the judge less reliable. Paste the result into your scoresheet. [Grade one answer](prompts/grade-answer.txt)
   - With about 15 tests, you can also grade every answer yourself. That's slower, but it's the most reliable option.

   **Automated track**

   - This repo includes a simple runner. It sends each test to the setups you name, has your judge grade every answer, and writes the same scoresheet as the manual track. Ask your assistant to set up the runner with your benchmark folder and walk you through it. Use a version of your assistant that can run software on your computer, such as Claude Code or Codex. Try it on the sample benchmark first. That makes a few real model calls, which count against your plan or credit. [Runner instructions](runner/README.md) · [Sample benchmark](examples/sample-benchmark)
   - The runner can reach models three ways. Through Claude Code or Codex, it uses the subscription you already have, with no API key. Through Vercel AI Gateway, one API key reaches models from many providers.
   - If you want more than the simple runner does, such as a setup screen or a full HTML report, give your assistant these prompts and have it build a fuller app. It can also connect to other platforms, such as Google Antigravity CLI or the Gemini API. [Build a benchmark runner](prompts/build-benchmark-runner.txt) · [Report instructions](prompts/compile-benchmark-report.txt)
   - I recommend Vercel AI Gateway if you want access to models from several providers through one connection. It's a developer service with its own account, API key, and billing, and your files pass through Vercel as well as the model provider. [Vercel AI Gateway model catalog](https://vercel.com/ai-gateway/models)
   - Microsoft 365 Copilot has a preview Chat API for users with the Copilot add-on. It needs an app registered in your firm's Microsoft account with read access to your mail, files, and chats, so expect to involve IT. Because it can search your real work data, it's also harder to keep the test clean. [Microsoft 365 Copilot Chat API](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/chat/overview)
   - For chat apps the runner can't call, run the test by hand as on the manual track and import the answer into the runner. Your judge scores those answers too. [Gemini models](https://support.google.com/gemini/answer/18648722?hl=en) · [Microsoft Copilot conversation modes](https://support.microsoft.com/en-us/microsoft-365-copilot/conversation-modes-in-microsoft-copilot)
   - To check consistency without paying for every test several times, pick a few typical and hard tests in advance and run them the same number of times on each setup.
   - By the end of this step, you should be able to go back to your assistant and say, "Run my standard personal benchmark against model X." The runner uses the saved tests and your judge and updates your scoresheet.

6. **Decide what to use.** Give the report prompt and your scoresheet to your assistant. On the automated track, give it access to the runner's saved answers too, so it can check the evidence behind each grade. [Compile a benchmark report](prompts/compile-benchmark-report.txt)

   - Start with "How often did I get a usable answer on the first try?" A setup that gives four excellent answers and times out on six of ten assignments delivered four usable answers out of ten. Then look at serious errors and at how each setup did on your hard matters. A test you never ran is a gap to fill before you pick a winner.
   - For list tasks, the report also shows how much of the correct list each setup found (recall) and how much of what it returned was right (precision). F1 combines the two. These numbers help explain a pass rate, but they rarely decide anything on their own.
   - Look at speed and cost alongside quality. If you tracked how long you spent checking or fixing answers, include that too.
   - With a handful of matters, a difference of one or two answers can be luck. Check how many matters favored each setup and whether one matter accounts for the lead. If the lead disappears when you rerun a few tests, or it's too small to change how you work, call it a tie.
   - Answers from the runner and answers from chat apps measure different things, because each chat app reads files its own way. Compare like with like.
   - When you try a new model or tool, use the same packets, questions, and keys, and regenerate the report with the new results alongside the old ones. If you change a key, the judge, or the grading instructions, regrade the saved answers you still want to compare. If you change a question or a packet, save it as a new version and rerun that test.
   - If you improve your instructions after seeing where a setup failed, check the fix on matters it hasn't seen. Add tests as your work changes and retire ones you no longer need.
   - At the end of each round, write down which setup you'd use for each task and how much review its answers need.

## Further reading

The guidance on checking the judge against your own grades, running independent trials, and comparing results on matched cases draws on [OpenAI's evaluation guide](https://developers.openai.com/api/docs/guides/evaluation-best-practices), [Anthropic's guide to agent evaluations](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), and [Evan Miller's guide to uncertainty in model evaluations](https://arxiv.org/abs/2411.00640).

## License

MIT. See [LICENSE](LICENSE). Copyright 2026 Sol L. Irvine.
