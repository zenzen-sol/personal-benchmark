# Personal Legal AI Benchmark

## Assumptions

- The benchmark reflects one lawyer’s actual work and can be used in any practice area.
- The starting materials are matter folders and email. A task inventory or playbook is optional.
- The planned harness will guide setup for Claude CLI, Codex CLI, or Vercel AI Gateway and support testing single models and combinations of models.

## Steps

- **Gather a sample.** Start with a small batch of recent matters. Find the original requests, the documents available at the time, and the work the lawyer produced.
- **De-identify the materials.** Use consistent fictional names across documents and emails. Preserve facts that affect the legal analysis. Review the finished copies and use only providers approved to handle them.
- **Find recurring assignments.** Look for the kinds of requests that come up across matters. Pick a mix of routine work and harder cases where mistakes would matter.
- **Create reusable tests.** Save each request and its starting materials. Use the original work to write a short grading checklist that allows defensible answers and identifies material errors. Keep the checklist and original answer out of the test inputs.
- **Run the same tests across workflows.** Give each model or combination the same assignments and materials. Record the model versions, settings, and tools used.
- **Decide what to use.** Compare material errors, how much revision was needed, and total lawyer time against the usual process. Decide which tasks each workflow suits and what review it needs. Rerun the tests when models change and add cases as the lawyer’s work evolves.
