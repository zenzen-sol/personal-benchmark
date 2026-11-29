# Personal Legal AI Benchmark

## Assumptions

- The benchmark reflects one lawyer’s actual work and can be used in any practice area.
- The best starting materials are matter folders with .docx and .pdf files, and .eml (saved emails).
- If you have a playbook or other extrinsic guidance that summarizes your preferences, that's helpful, but not strictly necessary.
- You're using an AI platform that you already trust with live client information. I'll let you determine what standards apply there. My 2¢ is that a business plan for Claude or ChatGPT is probably OK, but that isn't legal advice and I can't and don't want to make that call for you.

## Steps

1. **Gather a sample.** Start with a small batch of matters that you feel represent both typical examples of your practice, and a few that represent exceptionally complex, subtle or difficult examples.

   - For each matter folder, keep the files in pretty much the same shape as you left them when you concluded the matter. You want this to represent a realistic scenario, even if it's messy.
   - I like to keep a clean separation, so I make a copy of the matter folders I'm going to use for my personal benchmark and store those apart from my real working folders. We're probably going to make some tweaks to the benchmark folder contents and you don't want to corrupt your working folders for the benchmark.
   - For emails, if your AI agent is already able to access your work email, ask it to pull all the messages relating to one of your example matters, and save them as .eml files in an `Emails` subfolder inside the benchmark copy of your matter folder. If your AI agent isn't connected to your email, just do it manually: search your email for the matter and/or the people you worked with, and save the emails into your benchmark matter folder.
   - Mark which matters are typical and which are unusually difficult before you see any results. Use a few whole matters to try out the questions and the runner. Reserve the rest for comparing setups once the instructions are settled. Keep closely related matters together so a second version of the same deal doesn’t end up on both sides.
   - When you're done, you should have around 20-30 copies of your original matter folders set aside, with some relevant emails saved into each one. This is going to be the sample set that we use to evaluate each new model.

2. **De-identify the materials.** While maybe not strictly necessary depending on your AI setup, de-identifying your sample matters is a best practice and reduces the surface area for unwanted exposure of client secrets.

   - Keep in mind that this is a personal benchmark, intended for your eyes only, so the main concern is what the AI platform that runs the benchmark is going to see. In my opinion, it's worth taking some time to try to get this step right. The goal isn't to make it impossible to re-identify the source materials, but you want to make a serious effort to obscure the names, places, and other specifics for your own peace of mind.
   - I've had a lot of success giving the de-identification task to one of the more capable models (e.g., GPT-6.1 Sol Extra High or Claude Opus 5.5 Extra High, at the time of publication).
   - You want the AI agent to make a de-identified copy of each of your benchmark folders. When you're done, you should have your original working folders, the second copies of those folders that you selected for your benchmark with the emails added to them, and a third copy of each benchmark folder after it has been de-identified.
   - If you ask a capable model to copy and de-identify the folders, it should do a decent job. If you want to be more thorough, use another AI platform to audit the de-identified folders. If you don't have another AI account, just start a new chat session in your AI account and ask that session to audit the other chat session's work. Keep going until you're comfortable that it caught everything you care about.

   - Check that the copies still support the same legal conclusions. Changing two company names to the same fictional name, for example, can change the answer to a party-extraction test. Apply your trust standard to each service that receives the files, including the audit platform, model provider, gateway, and judge.
   - [Prompt 1 — Make a de-identified copy](prompts/de-identify-matter.txt)
   - [Prompt 2 — Audit the de-identified copy](prompts/audit-de-identification.txt)

3. **Find recurring assignments.** In order to establish a baseline to compare new models against, we need to choose some realistic examples of stuff that actually comes up during your work, and that lends itself to a "correct" answer.

   - It's OK if the correctness of the answer is subjective, though. After all, this benchmark is testing whether the model does what *you* want it to.
   - Think about questions that clients ask you. What's the current status? What are the top open issues? What's our liability exposure? What are the next steps? This can help you find the right examples to test.
   - Pick questions you can use on several of your sample matters and whose answers you can check against the files. By the end of this step, you should have 1 to 10 tasks, each written as a question.

4. **Create reusable tests.** Take each question you chose in step 3 and write down the answer you’d accept for each matter where it applies. Do this before you start comparing models.

   - Decide when you would have asked the question. For “What’s still open before signing?”, make a packet with the drafts and emails you had that day. A later “all issues resolved” email stays in the matter archive. Check quoted threads, attachments, and tracked changes for later answers too.
   - Look at the documents and emails you’ll give the model. Write down the facts or conclusions you’d expect it to find, one per line. Note which file supports each point so you can check it later.
   - Mark which points the model has to get right. For a list task, write down every item you expect it to find and what counts as a match. If the files support more than one answer, write down what else you’d accept.
   - Decide what makes a reply good enough to use, which errors would make you send it back, and what improvement would be worth switching models for. A model could find nine of ten parties and still miss the guarantor your client can collect from. If the files leave a question open, write down when “we can’t tell from these documents” is the right answer.
   - You can ask your AI to draft the list for you. Use this prompt for one matter at a time and give it the same files you’ll use in the test. Check the draft yourself and save it in a separate file for the comparison report. [Draft an answer key](prompts/draft-answer-key.txt)
   - Your goal is to have clear, measurable answers to each question for every matter you’ll test. Each point should be clear enough to score as right, wrong, or missing.

5. **Run the same tests across workflows.** Choose one AI platform to start your benchmark runs from and one model on that platform to judge the answers. Save the judge’s model, settings, and grading instructions. Come back to that same setup each time you want to try a different model.

   - Choose an assistant that can run the benchmark on your computer or call it through a connected tool. Give it the runner and report prompts together. Use a setup you already work with as your baseline. [Build a benchmark runner](prompts/build-benchmark-runner.txt) · [Report instructions](prompts/compile-benchmark-report.txt)
   - Before trusting the judge, take a few replies from the matters you used to try out the benchmark. Grade them yourself with the model names hidden. Include a plausible answer with a serious mistake if you have one. Have the judge grade the same replies independently. If it gives credit you wouldn’t give, settle the rule and try it on another reply. Save those graded examples. The runner checks them again each round. If the platform only offers a judge that updates automatically, have it grade the saved baseline replies alongside the new ones in the same round.
   - The runner connects to the platform that serves the model you’re testing. It can use tools such as Claude Code CLI, Codex CLI, Google Antigravity CLI, or the Gemini API. I recommend Vercel AI Gateway if you want access to models from several providers through one connection. Microsoft 365 Copilot has a preview Chat API for users with the Copilot add-on. [Vercel AI Gateway model catalog](https://vercel.com/ai-gateway/models) · [Microsoft 365 Copilot Chat API](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/chat/overview)
   - If the runner can’t connect to a chat app you want to test, open a fresh chat there, give it the exact saved question and de-identified files, and import the reply into your runner. For a model comparison, use the same packet and turn off memory, search, and access to other work files. If an app needs extra tools for the workflow you want to test, record them and compare the whole setup. Keep answer keys, previous replies, and later matter files out of reach in either case. Your chosen judge scores those replies too. [Gemini models](https://support.google.com/gemini/answer/18648722?hl=en) · [Microsoft Copilot conversation modes](https://support.microsoft.com/en-us/microsoft-365-copilot/conversation-modes-in-microsoft-copilot)
   - Before running, save the tests, instructions, allowed tools, and limits on time or attempts. Count the first attempt, including failures. To check consistency without paying for every test several times, pick a few typical and hard tests in advance and run those the same number of times on each setup. The runner keeps every attempt, including its settings, time, and cost where available.
   - By the end of this step, you should be able to go back to your chosen assistant and say, “Run my standard personal benchmark against model X.” The runner uses the saved tests and your chosen judge, then gives you the comparison report.

6. **Decide what to use.** Read the report from your runner. If you’re building a report from saved replies, give the reporting prompt to your chosen assistant with access to the saved benchmark folder and results. Use the same judge and grading instructions for every setup you compare. [Compile a benchmark report](prompts/compile-benchmark-report.txt)

   - Start with “How often did I get a usable answer on the first try?” A setup that gives four excellent replies and times out on six of ten assignments delivered four usable answers out of ten. Then look at answer quality on the matters both setups completed, serious errors, and how each did on your hard matters. A test you never ran is a gap to fill before choosing a winner.
   - For a list with a complete answer key, look at precision (how much of what the model returned was right), recall (how much of the correct list it found), and F1 (a score that balances the two). For a single right answer, look at accuracy. For judgment calls, look at which requirements each answer met.
   - Look at speed and cost alongside quality. If you recorded time spent checking or fixing replies, include that when comparing a setup with how you usually work. See how many matters favored each setup and whether one matter accounts for the difference. If the lead disappears across repeated runs or it’s too small to change your work, the report should say there’s no clear quality winner on this sample.
   - When you try a new model or runner, use the same saved questions, files, and answer keys, then regenerate the report with the new results alongside the old ones. To see what difference a new runner makes, try the same model in both. To see what difference a new model makes, use the same runner and settings where you can.
   - If you update an answer key, change judges, or change the grading instructions, regrade the saved replies you still want to compare and regenerate the report. If you change a question or the files a model sees, save a new version and rerun that test on the setups you still want to compare.
   - If you improve a prompt after seeing where it failed, use fresh, reserved matters to check whether the fix generalizes. Keep the familiar cases to catch old mistakes. Add tests as your work changes and set aside ones you no longer need. By the end of each round, use the report to write down which setup you’d use for each task and how much review it needs.

## Further reading

The guidance on trying the grader against human judgments, running independent trials, and comparing results on matched cases draws on [OpenAI’s evaluation guide](https://developers.openai.com/api/docs/guides/evaluation-best-practices), [Anthropic’s guide to agent evaluations](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), and [Evan Miller’s guide to uncertainty in model evaluations](https://arxiv.org/abs/2411.00640).
