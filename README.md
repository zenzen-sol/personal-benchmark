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
   - When you're done, you should have around 20-30 copies of your original matter folders set aside, with some relevant emails saved into each one. This is going to be the sample set that we use to evaluate each new model.

2. **De-identify the materials.** While maybe not strictly necessary depending on your AI setup, de-identifying your sample matters is a best practice and reduces the surface area for unwanted exposure of client secrets.

   - Keep in mind that this is a personal benchmark, intended for your eyes only, so the main concern is what the AI platform that runs the benchmark is going to see. In my opinion, it's worth taking some time to try to get this step right. The goal isn't to make it impossible to re-identify the source materials, but you want to make a serious effort to obscure the names, places, and other specifics for your own peace of mind.
   - I've had a lot of success giving the de-identification task to one of the more capable models (e.g., GPT-6.1 Sol Extra High or Claude Opus 5.5 Extra High, at the time of publication).
   - You want the AI agent to make a de-identified copy of each of your benchmark folders. When you're done, you should have your original working folders, the second copies of those folders that you selected for your benchmark with the emails added to them, and a third copy of each benchmark folder after it has been de-identified.
   - If you ask a capable model to copy and de-identify the folders, it should do a decent job. If you want to be more thorough, use another AI platform to audit the de-identified folders. If you don't have another AI account, just start a new chat session in your AI account and ask that session to audit the other chat session's work. Keep going until you're comfortable that it caught everything you care about.

   - [Prompt 1 — Make a de-identified copy](prompts/de-identify-matter.txt)
   - [Prompt 2 — Audit the de-identified copy](prompts/audit-de-identification.txt)

3. **Find recurring assignments.** In order to establish a baseline to compare new models against, we need to choose some realistic examples of stuff that actually comes up during your work, and that lends itself to a "correct" answer.

   - It's OK if the correctness of the answer is subjective, though. After all, this benchmark is testing whether the model does what *you* want it to.
   - Think about questions that clients ask you. What's the current status? What are the top open issues? What's our liability exposure? What are the next steps? This can help you find the right examples to test.
   - Pick questions you can use on several of your sample matters and whose answers you can check against the files. By the end of this step, you should have 1 to 10 tasks, each written as a question.

4. **Create reusable tests.** Take each question you chose in step 3 and write down the answer you’d accept for each matter where it applies. Do this before you start comparing models.

   - Look at the documents and emails you’ll give the model. Write down the facts or conclusions you’d expect it to find, one per line. Note which file supports each point so you can check it later.
   - Mark which points the model has to get right. For a list task, write down every item you expect it to find and what counts as a match. If the files support more than one answer, write down what else you’d accept.
   - You can ask your AI to draft the list for you. Use this prompt for one matter at a time and give it the same files you’ll use in the test. Check the draft yourself and save it in a separate file for the comparison report. [Draft an answer key](prompts/draft-answer-key.txt)
   - Your goal is to have clear, measurable answers to each question for every matter you’ll test. Each point should be clear enough to score as right, wrong, or missing.

5. **Run the same tests across workflows.** Start in the AI app you already use. If it offers a choice of models or modes, try two on the same tests. Comparing them on your own work is a good way to find the balance of answer quality, speed, and cost that suits you. [Choose a model in Claude](https://support.claude.com/en/articles/8664678-change-the-model-effort-and-thinking-settings) · [Choose a model in ChatGPT](https://help.openai.com/en/articles/20001354-gpt-6-and-other-models-in-chatgpt)

   - If you use Google AI, start in Gemini and choose a model if your account offers a picker. If you use Microsoft Copilot, run the tests in the Copilot app you use for work. Record the model or mode the app shows and whether it could search the web or use other work files. [Gemini models](https://support.google.com/gemini/answer/18648722?hl=en) · [Microsoft Copilot conversation modes](https://support.microsoft.com/en-us/microsoft-365-copilot/conversation-modes-in-microsoft-copilot) · [Microsoft 365 Copilot Chat](https://learn.microsoft.com/copilot/overview)
   - Keep one spreadsheet for all your runs. Use one row per run. Record the matter, question, date, app, model or mode, any settings or tools you used, how long it took, and the cost if the platform shows it. Link to the test or note which files you sent. Save the full answer and link to it from the row. If you’re on a subscription, note any usage limits you ran into.
   - Start a fresh chat for each run. Paste the exact question and give the model the same de-identified files you used to make the answer key. Save the key for the comparison report. If you need to convert a file into a format every model can read, use the same converted copy in each run.
   - If you want to try models from several providers, I recommend Vercel AI Gateway. It gives you access to many models, including Gemini, through one service. Create an AI Gateway key in Vercel and use it with an app or agent that supports the Gateway and can read your test files. Save those answers alongside the results from your usual app. [Vercel AI Gateway model catalog](https://vercel.com/ai-gateway/models) · [Set up an API key](https://vercel.com/docs/ai-gateway/authentication-and-byok)
   - If you want to run many tests in one go, give this prompt to an AI assistant that can build and run software on your computer. [Build a benchmark runner](prompts/build-benchmark-runner.txt)
   - By the end of this step, you should have the answers to the same tests from each model in one place, ready to use in the comparison report. Record any runs that failed so you can account for them when you compare results.

6. **Decide what to use.** Give your AI assistant the saved replies, questions, answer keys, and run log. Ask it to score the replies and produce a report that compares each model or runner on the same tests. [Compile a benchmark report](prompts/compile-benchmark-report.txt)

   - For list tasks, look at precision (how much of what the model returned was right), recall (how much of the correct list it found), and F1 (a score that balances precision and recall). For questions with a single right answer, look at how often each model got it right. For judgment calls, look at how many of your requirements the answer met.
   - Check how many of the same tests each setup completed, including your hard matters. Look at how often it made a mistake that would affect your work. Use the details in the report to understand errors or close calls that could change your choice.
   - Look at speed and cost alongside quality. If you recorded time spent checking or fixing replies, include that when comparing a setup with how you usually work. If two setups are close, repeat a few of the same tests and see whether the difference holds up.
   - When you try a new model or runner, use the same saved questions, files, and answer keys, then regenerate the report with the new results alongside the old ones. To see what difference a new runner makes, try the same model in both. To see what difference a new model makes, use the same runner and settings where you can.
   - If you correct an answer key, note what changed and regenerate the report using the saved replies and the corrected key. If you change a question or the files a model sees, save a new version and rerun that test on the setups you still want to compare.
   - Add tests as your work changes and set aside ones you no longer need. By the end of each round, use the report to write down which setup you’d use for each task and how much review it needs.
