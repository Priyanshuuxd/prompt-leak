# Hello World walkthrough

In this session you build a small tool with an AI agent and check that
it tells the truth. You will type **three prompts** in total. Each
prompt costs some of your monthly Copilot credits, so copy them as they
are written here and do not send extra messages "just to chat".

You need: a GitHub account with student benefits, membership in the
course organisation, and a web browser. You do not need to install
anything.

---

## Step 1. Make your own copy of the project

1. Open the course's `hello-world` template repository on GitHub.
2. Click the green **Use this template** button, then
   **Create a new repository**.
3. Owner: choose **yourself**. Name: `hello-world`. Choose **Private**.
4. Click **Create repository**.

You now have your own copy. Nothing you do can break anyone else's.

## Step 2. Open it in a Codespace

A Codespace is a computer in the cloud that GitHub lends you. It runs
VS Code, a code editor, inside your browser.

1. In your new repository, click the green **Code** button.
2. Open the **Codespaces** tab and click **Create codespace on main**.
3. Wait one or two minutes while it starts.

You will see three areas: the **file list** on the left, the **editor**
in the middle, and the **terminal** at the bottom. The terminal is a
window where you type commands to the computer instead of clicking.

## Step 3. Look around before you ask anything

Open these files by clicking them in the file list:

- `README.md` explains what we are building.
- `AGENTS.md` holds the instructions the agent reads before it starts.
  Notice that it tells the agent to explain things simply and keep
  answers short. You can change these rules later.
- `data/sample_news_site.html` is a fictional news page. Scroll
  through it. Each line starting with `<script src="https://...` or
  `<img src="https://...` makes your browser contact another company.

**Question for yourself:** how many outside companies can you spot by
reading the file? Write your guess down. You will compare it with the
tool later.

## Step 4. Open the agent

1. Click the **Copilot chat** icon at the top of the window (or press
   `Ctrl+Alt+I`, `Cmd+Ctrl+I` on a Mac).
2. At the bottom of the chat box, switch the mode from **Ask** to
   **Agent**.

In Agent mode, Copilot can read your files, create new ones and run
commands. It will ask your permission before it runs a command.

## Step 5. Prompt 1: ask it to plan, not to build

Copy this into the chat and press Enter:

> Read README.md, AGENTS.md and the files in data/. Do not write any
> code yet. In five short bullet points, explain how you would build
> the tracker spotter.

Read the plan. Does it make sense to you? If a word is unclear, that is
normal. Agents are good at explaining what they are about to do, so
checking a plan is cheaper than fixing a wrong tool.

## Step 6. Prompt 2: build it

> Go ahead and build it as planned. When you are done, run it on the
> sample page.

The agent will create `tracker_spotter.py` and then ask permission to
run a command such as `python tracker_spotter.py`.

**Before you click Allow, read the command.** A command that starts
with `python tracker_spotter.py` is what we expect. If you see
something you do not recognise, such as `rm`, `curl` or `pip install`,
click **Skip** and ask the agent why it needs it.

When it finishes you should see a short summary in the terminal, and a
new file `output/trackers.csv`. Click that file to open it as a table.

## Step 7. Check the result yourself

This is the most important step of the course. An agent is not a
calculator: if you run the same prompt twice you may get different
code. So you check.

1. Compare the number of companies with the guess you wrote down in
   step 3.
2. Pick two rows from `output/trackers.csv` and find the same
   addresses in `data/sample_news_site.html`.
3. Find the row marked `unknown`. Is that company a tracker? (Hint:
   look up the address in a search engine.) "Not on our list" does not
   mean "harmless", and it does not mean "harmful" either.

If something is wrong, describe what you see in the chat in one or two
sentences, for example: "The table is missing the pixel images at the
bottom of the page." This is how you fix mistakes with an agent.

## Step 8. Prompt 3: change one thing

Choose **one** of these and send it:

> Add a short count at the end of the summary: how many trackers
> belong to each category.

> Add the company "Yahoo" with the domain "yahoo.com" and category
> "advertising" to the tracker list.

> Explain line by line, in plain language, what the function that
> matches addresses to the tracker list does.

Run the tool again yourself. In the terminal type:

```
python tracker_spotter.py
```

## Step 9. Try a real website

In the terminal type the command below, with a news site of your
choice:

```
python tracker_spotter.py https://www.example-news-site.de
```

You will probably find **fewer** trackers than on our sample page.
That is not because the site is clean. Many trackers are added later by
other scripts while the page runs in your browser, and our tool only
reads the first version of the page. Some sites also block tools like
ours. We will use the browser's own tools to see the full picture in a
later session.

## Step 10. Save your work

1. Click the **Source Control** icon on the left (it looks like a
   branch).
2. Click the sparkle icon in the message box to let Copilot suggest a
   message, or write your own, for example "Build tracker spotter".
3. Click **Commit**, then **Sync Changes**.

Your work is now saved in your repository on GitHub.

## Step 11. Stop the Codespace

Codespaces counts the hours it runs. When you are done, open
[github.com/codespaces](https://github.com/codespaces), click the
three dots next to your Codespace and choose **Stop codespace**.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| No Copilot icon | Check that you are signed in with your student account and that your Copilot Student plan is active at github.com/settings/copilot. |
| The agent says you are out of credits | Tell your teacher. Do not create a new account. |
| `python: command not found` | Type `python3` instead of `python`. |
| The tool crashes on a real website | Copy the last three lines of the red text into the chat and ask what they mean. Some sites refuse to talk to tools. Try another one. |
| You clicked Allow on something strange | Stop the Codespace and tell your teacher. Your own computer is not affected. |
