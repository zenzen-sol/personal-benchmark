# Personal Legal AI Benchmark

## Assumptions

- The benchmark reflects one lawyer’s actual work and can be used in any practice area.
- The best starting materials are matter folders with .docx files and .eml (saved emails).
- If you have a playbook or other extrinsic guidance that summarizes your preferences, that's helpful, but not strictly necessary.

## Steps

1. **Gather a sample.**

   - Start with a small batch of matters that you feel represent both typical examples of your practice, and a few that represent exceptionally complex, subtle or difficult examples.
   - For each matter folder, keep the files in pretty much the same shape as you left them when you concluded the matter. You want this to represent a realistic scenario, even if it's messy.
   - I like to keep a clean separation, so I make a copy of the matter folders I'm going to use for my personal benchmark and store those apart from my real working folders. We're probably going to make some tweaks to the benchmark folder contents and you don't want to corrupt your working folders for the benchmark.
   - For emails, if your AI agent is already able to access your work email, ask it to pull all the messages relating to one of your example matters, and save them as .eml files in an `Emails` subfolder inside the benchmark copy of your matter folder. If your AI agent isn't connected to your email, just do it manually: search your email for the matter and/or the people you worked with, and save the emails into your benchmark matter folder.
   - When you're done, you should have around 20-30 copies of your original matter folders set aside, with some relevant emails saved into each one. This is going to be the sample set that we use to evaluate each new model.

2. **De-identify the materials.**

   - Use consistent fictional names across documents and emails. Preserve facts that affect the legal analysis. Review the finished copies and use only providers approved to handle them.

3. **Find recurring assignments.**

   - Look for the kinds of requests that come up across matters. Pick a mix of routine work and harder cases where mistakes would matter.

4. **Create reusable tests.**

   - Save each request and its starting materials. Use the original work to write a short grading checklist that allows defensible answers and identifies material errors. Keep the checklist and original answer out of the test inputs.

5. **Run the same tests across workflows.**

   - Give each model or combination the same assignments and materials. Record the model versions, settings, and tools used.

6. **Decide what to use.**

   - Compare material errors, how much revision was needed, and total lawyer time against the usual process. Decide which tasks each workflow suits and what review it needs. Rerun the tests when models change and add cases as the lawyer’s work evolves.
