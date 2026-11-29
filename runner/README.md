# Benchmark runner

`runner.py` sends each test in your benchmark to a setup, saves every answer, has your judge grade each answer against your key, and writes a scoresheet in the same format as [the manual track's template](../templates/scoresheet.csv). It is one Python file, so you or your assistant can read exactly what it does.

You can run it yourself, or ask Claude Code or Codex to do it for you. A request like "Use runner/runner.py to run my benchmark in ~/benchmark against the codex setup, then show me the scoresheet" is enough.

## What you need

- uv, a small program that runs Python scripts. It installs Python and the two libraries the runner uses the first time you run it. Nothing else needs to be set up.
- At least one way to reach a model. Each is called a route, and you only need the routes your setups and judge use:
  - `claude-cli` needs Claude Code installed and signed in. It uses your Claude plan or API key.
  - `codex-cli` needs the Codex CLI installed and signed in. It uses your ChatGPT plan or OpenAI API key.
  - `gateway` needs a [Vercel AI Gateway](https://vercel.com/docs/ai-gateway) API key in the `AI_GATEWAY_API_KEY` environment variable. Set it in the terminal before running, for example with `export AI_GATEWAY_API_KEY=...`. The runner reads the key from the environment and never writes it to disk.

## Try the sample first

The repository includes a small, fictional benchmark with two tests on one made-up matter. Copy it somewhere outside the repository, then work on the copy.

```sh
cp -R examples/sample-benchmark ~/sample-benchmark
uv run runner/runner.py check ~/sample-benchmark
uv run runner/runner.py run ~/sample-benchmark baseline
```

Open `~/sample-benchmark/benchmark.toml` first and change the judge and setups to models you can reach. `run` makes real model calls: two answers and two grades for the sample. Through Claude Code or Codex they count against your plan's usage limits, and through the gateway they're billed per call. The sample's hard test (`bluefin-rejection-deadline`) has a trap: counting from the partial delivery gives the wrong date. In a trial run, one small model miscounted the business days and the judge failed it. That is the kind of difference the benchmark is meant to show.

## Folder layout

Keep your real benchmark outside this repository, in a folder your firm allows. The runner reads and writes only inside that folder.

```
my-benchmark/
  benchmark.toml          judge, time limit, and setups
  tests/
    <test-id>/            one folder per test, such as acme-open-issues
      test.toml           matter, task, typical_or_hard, and optional as_of
      question.md         the exact question every setup gets
      packet/             the only files a setup sees (.docx, .pdf, .eml, .txt, .md)
      key.md              your answer key and pass rule; never sent to a setup
  runs/                   written by the runner
    <setup-name>/<test-id>/attempt-1/
      prompt.txt          exactly what was sent
      answer.md           the full, unedited first answer
      meta.json           setup, time taken, cost, tokens, result, and file fingerprints
      grade.md            the judge's full reply
      grade.json          pass, serious error, counts, judge note, and what was used to grade
  scoresheet.csv          rebuilt from runs/ after every run or grade
```

`test.toml` looks like this:

```toml
matter = "Acme / Beta supply agreement"
task = "Open issues before signing"
typical_or_hard = "typical"
as_of = 2026-01-20
tryout = false
```

`as_of` is optional. When you set it, the prompt tells the setup that the question comes up as of that date. `tryout` is optional too. Set it to `true` for the matters you use to try out your questions and check the judge, so the report can keep them apart from the matters you compare setups on.

Save the key you approved with [the answer key prompt](../prompts/draft-answer-key.txt) as `key.md`: the points you expect, the file behind each, how to match them, and a pass rule that names the serious errors.

## benchmark.toml

```toml
judge = "gateway:openai/gpt-6-astra"
timeout_seconds = 600

[setups]
baseline = "claude-cli:sonnet"
codex = "codex-cli:gpt-6.2-sol"
sonnet-gateway = "gateway:anthropic/claude-sonnet-5.5"
```

A setup string is the route, a colon, and the model name that route accepts. For `claude-cli`, that is an alias such as `sonnet` or `opus`, or a full model name. For `codex-cli`, it is a Codex model name. For `gateway`, it is a model ID from the [AI Gateway model list](https://vercel.com/ai-gateway/models).

The names on the left are yours. They become folder names, so use letters, numbers, dots, dashes, and underscores. Pick one judge and keep it. If you change the judge, regrade everything you want to compare.

## Commands

Run every command as `uv run runner/runner.py <command> <benchmark folder> ...`.

- `check <benchmark>` checks the folder and settings, converts every packet file, and lists each file with its character count and the email attachments it read. It flags files it can't read, PDF pages without text, and email attachments it skipped. It ends with a list of problems to fix, or says every test can be read. It makes no model calls, so it doesn't confirm that you're signed in or that your model names work. The first run shows that.
- `run <benchmark> <setup> [--tests id,id] [--repeat N]` sends each test to one setup, then grades the new answers and rebuilds the scoresheet. It never overwrites an attempt. If it stops partway, run the same command again and it picks up where it left off. `--repeat 3` makes sure attempts 1 to 3 exist for each test, which is how you check consistency. A test with a file the runner can't read is skipped and reported.
- `grade <benchmark> [--setup name] [--regrade]` grades answers that don't have a grade yet, each in a fresh judge session. Use `--regrade` after you change a key, the judge, or the grading prompt. If the judge fails during a regrade, the earlier grade is kept.
- `import <benchmark> <setup> <test-id> <answer-file> [--app "..."] [--note "..."] [--result refused|failed]` saves an answer you got from a chat app the runner can't call. Attach the files from the test's `packet` folder in the app, paste `question.md`, and save the full first reply to a text file. The setup name can be anything, such as `gemini-app`; it does not need to be in benchmark.toml. Use `--result refused` or `--result failed` to record a refusal or a failure. Imported answers are graded like any other.
- `scoresheet <benchmark>` rebuilds `scoresheet.csv` from the saved results without calling any model.

## How results are recorded

- Every attempt counts, including failures. A timeout, an error, or a refusal stays saved as attempt 1, and the scoresheet shows it as a failed first try. To retry, use `--repeat 2`, so the retry is recorded as attempt 2. If an attempt failed because of a problem on your side, such as being signed out or out of credit, delete that attempt's folder and run again.
- The result column uses the manual track's words. A timeout appears as `failed` with "timed out" in the notes, and an imported answer appears as `completed`. A configured setup that hasn't run a test gets a `not run` row.
- A blank pass column means the grade is unknown, not failed. That happens when grading hasn't run, the judge call failed, the judge didn't end with a score line in the required form, or the judge flagged a problem with the key. A flag is deliberate: the grading prompt tells the judge to flag an unclear key instead of deciding. The notes column says what the judge wants fixed. Read `grade.md`, fix `key.md`, and run `grade` again. Flagged answers are graded again automatically once the key changes.
- Cost comes from Claude Code's report for `claude-cli` and from the gateway's generation record for `gateway`. Codex doesn't report cost, so that column stays blank. Judge costs are saved in `grade.json`, separately from candidate costs.
- The notes column warns you when a packet, question, key, judge, or grading prompt changed after an answer or grade was saved. The runner compares fingerprints and doesn't change anything on its own. For a changed packet or question, save the test as a new version under a new test ID and run it again.

## What each setup sees

Every route gets the same text: a two-sentence instruction to answer using only the files and to cite file names, the text of each packet file under a `=== FILE: name ===` heading, and the question. It never includes keys, other tests, or earlier answers. The judge gets [the grading prompt](../prompts/grade-answer.txt) word for word, followed by the question, the same packet text, the key, the answer, and one sentence that fixes the format of the final score line. The judge is not told which setup wrote the answer.

The runner converts files to text itself, so every route reads the packet the same way. Some things don't survive that conversion:

- Word tracked changes appear as `[inserted: ...]` and `[deleted: ...]`, and comments and footnotes are listed after the text. Clause numbers that Word generates automatically, such as 6.2 or (a), are added to the start of each paragraph, so a setup can cite them. Bullets appear as •.
- PDFs need a text layer. A page without text is marked in the packet, and a PDF with no text at all can't be used until you run OCR on it.
- Emails include the From, To, Cc, Date, and Subject lines, the plain-text body (or the HTML body as text), and the text of .docx, .pdf, .txt, .md, and forwarded .eml attachments. Images and other attachments are listed as not read.
- Images inside documents are not read. Outlook .msg files are not supported, so save them as .eml first.

## How isolated each route is

The goal is that a setup sees only the prompt, with no memory, no web search, and no access to your other files.

- `gateway` sends one request with the prompt and nothing else. The model has no tools and no memory. Your files pass through Vercel and the model provider.
- `claude-cli` runs `claude -p` in a new, empty temporary folder with all tools turned off (`--tools ""`), so it can't read or list files or search the web. It also uses `--safe-mode`, which leaves out your CLAUDE.md files, memory, skills, plugins, and hooks; `--strict-mcp-config`, which leaves out MCP servers; and `--no-session-persistence`, so nothing is saved for later sessions. We checked this by asking it to read a planted file and `~/.claude/CLAUDE.md`. It had no tools to do either, and without `--safe-mode` it could quote CLAUDE.md, which is why the flag is there. What remains is Claude Code's own system prompt, which tells the model it is a coding assistant and includes the date, your platform, and your account details. Settings your organization manages also still apply.
- `codex-cli` runs `codex exec` in a new, empty temporary folder with a read-only sandbox, web search off, and its shell, browser, computer use, plugins, apps, memories, and sub-agent features turned off. It also runs with a fresh, temporary Codex settings folder that holds only a link to your sign-in, so your `~/.codex/AGENTS.md`, memories, and config are left out. We checked that it had no shell or file tools and that it no longer saw AGENTS.md. Codex still lists a JavaScript tool and sub-agent tools, but when we asked it to use them to read a planted file, the JavaScript tool refused to run because its host is turned off and the sub-agent failed to start. Codex's own system prompt still applies. If Codex refreshes your sign-in during a run, the runner moves the refreshed sign-in back to your Codex folder so you stay signed in.

The two CLI routes are setups in their own right. Their built-in system prompts can make the same model answer differently than it does through the gateway, so compare like with like.

These checks were made with Claude Code 2.1.332 and Codex CLI 0.167.0. Both tools change often. After a major update, you can repeat the check with a test whose question asks the setup to read a file outside its packet and to quote any personal instructions it was given.

## Things the runner doesn't do

- It runs one test at a time, so a large benchmark on a slow model takes a while.
- It doesn't check whether a packet fits a model's context window. `check` shows a rough token count so you can judge.
- It doesn't set reasoning effort or other model settings. Each route uses its defaults for the model you name.
- It doesn't write the comparison report. Give `scoresheet.csv` and [the report prompt](../prompts/compile-benchmark-report.txt) to your assistant.
