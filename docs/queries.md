# Queries (q01–q40)

Query wording: q01–q24 by the user (author `user`), q25–q40 by Claude (author `claude`). Narratives: q01–q12 by the user; q13–q40 drafted by Claude. All queries were written without reading tool descriptions. Machine-readable copy: `data/queries.jsonl`.

| id | query | steps | category | author |
|---|---|---|---|---|
| q01 | List all tables in my local Postgres database | 1 | postgres | user |
| q02 | Show me the commits made on this repo yesterday | 1 | git, github | user |
| q03 | Scan this repo’s history for leaked API keys or passwords | 1 | git | user |
| q04 | Look up the Terraform getting-started docs | 1 | fetch, browser | user |
| q05 | Fetch the pricing page at this URL and give me the prices as a table | 1 | fetch | user |
| q06 | Run my test suite in an isolated container and show any failures | 2 | containers | user |
| q07 | Find the spending report files and move them to a new folder called expenditure | 3 | filesystem | user |
| q08 | Create a new branch, commit my changes, and open a pull request | 4 | git, github | user |
| q09 | List the open issues on this repo that I’m tagged in | 1 | github | user |
| q10 | Open this repo’s issues page in a browser and take a screenshot | 2 | browser | user |
| q11 | Fill out the signup form on this page with test data and submit it | 2 | browser | user |
| q12 | Add the “bug” label to issue 42 and assign it to me | 1 | github | user |
| q13 | What's inside the config folder of my project, including all its subfolders? | 1 | filesystem | user |
| q14 | Change the port from 8080 to 9090 in my server config file | 1 | filesystem | user |
| q15 | How big is backup.zip and when was it last changed? | 1 | filesystem | user |
| q16 | What have I changed since my last commit? | 1 | git | user |
| q17 | What's different between my feature branch and main? | 1 | git, github | user |
| q18 | What columns does the customers table have, and which ones can be left empty? | 1 | postgres | user |
| q19 | Find customers who placed more than five orders last month and save them to a CSV file | 2 | postgres, filesystem | user |
| q20 | Summarize what reviewers said on pull request 128 | 2 | github | user |
| q21 | Open my local site at localhost:3000 and tell me if the browser console shows any errors | 2 | browser | user |
| q22 | Get the README of the psf/requests project on GitHub | 1 | github, fetch | user |
| q23 | Spin up a throwaway Postgres 16 database in a container on port 5432 | 1 | containers | user |
| q24 | Restart the api container and show me its logs since the restart | 2 | containers | user |
| q25 | What's eating up all the space in my downloads folder? | 1 | filesystem | claude |
| q26 | Which pull requests are waiting for my review? | 1 | github | claude |
| q27 | Undo my last commit but keep the changes in my files | 1 | git | claude |
| q28 | Tag the current commit as v2.1.0 and publish a GitHub release for it with notes from the merged PRs | 3 | git, github | claude |
| q29 | Has GitHub flagged any leaked passwords or tokens in this repo that nobody has dealt with yet? | 1 | secret-scanning, github | claude |
| q30 | A security bot says a Stripe key leaked in our repo. Find that alert and tell me which file and commit it came from | 2 | secret-scanning, github | claude |
| q31 | How do I set up middleware in the latest Next.js? Use the current docs, not what you remember | 1 | docs | claude |
| q32 | Check the current React Router docs for how loaders work, then add one to src/routes.tsx | 2 | docs, filesystem | claude |
| q33 | Add an index on orders.customer_id and check whether my lookup query got faster | 3 | postgres | claude |
| q34 | Run the SQL in migrations/004_add_status.sql against my local database | 2 | filesystem, postgres | claude |
| q35 | Delete all my stopped Docker containers, they're piling up | 1 | containers | claude |
| q36 | Why does the worker container keep crashing? Check how it's set up and what it printed before it died | 2 | containers | claude |
| q37 | Download the standard Python .gitignore from GitHub's gitignore templates and save it as .gitignore in my project | 2 | fetch, filesystem | claude |
| q38 | Summarize this blog post for me in five bullets | 1 | fetch | claude |
| q39 | Keep clicking 'Load more' on this page until every comment is showing, then give me all the comments | 2 | browser | claude |
| q40 | Show me how my homepage looks on a phone-sized screen | 3 | browser | claude |

## Narratives and steps

### q01: List all tables in my local Postgres database

The user is connected to a local Postgres database and wants the names of its tables, to get oriented before writing queries. A relevant tool returns the table names. A general SQL tool also works, but the agent must write a catalog query first. Tools that list schemas or roles, or show performance stats, do not answer the question.

Steps:
1. list the tables in the database

### q02: Show me the commits made on this repo yesterday

The user wants the list of commits made yesterday in the repository they are working on (a local clone that is also on GitHub). Relevant tools list commit history and can filter by date. Tools that change history (rebase, cherry-pick, push) or show one commit or a diff are not what they asked for.

Steps:
1. list the repo's commits from yesterday

### q03: Scan this repo’s history for leaked API keys or passwords

The user wants to check every past commit in their repository for secrets committed by mistake, such as API keys or passwords, even ones deleted later. A tool that lists the leaked secrets the code host's own secret scanning has found in the repository is fully relevant. Tools that show the content of past commits also help, but the agent must search that output for key-like patterns itself. Searching only the current files misses secrets that were removed in later commits.

Steps:
1. search every past commit for API keys or passwords

### q04: Look up the Terraform getting-started docs

The user wants to read HashiCorp's getting-started guide for Terraform. No URL is given. A tool that looks up current documentation for a library or product by topic is fully relevant; finding the product's ID in the docs service first is a helper step. Fetch tools and browsers can load the guide once the agent knows or finds its address. Docker's own documentation tool and tools unrelated to the web do not help.

Steps:
1. find and read the Terraform getting-started guide

### q05: Fetch the pricing page at this URL and give me the prices as a table

The user gives the URL of a pricing page and wants the prices pulled out and shown as a table. A tool that downloads the page and returns its readable content does the work; the agent then builds the table. A browser can do it in two steps: open the page, then read it. Tools that return only the page's title, links or crawler rules cannot get the prices.

Steps:
1. download the pricing page and pull out the prices

### q06: Run my test suite in an isolated container and show any failures

The user wants their tests to run in a fresh, throwaway container so their machine is not affected, and wants to see which tests failed. Steps: start a new container with the test command, then read its output. Running a command in a container that is already running, or reading logs, covers part of the job. Listing containers, installing plugins or diffing files does not help.

Steps:
1. start a new container that runs the test suite
2. read the test output for failures

### q07: Find the spending report files and move them to a new folder called expenditure

The user has spending report files in their project and wants them gathered into a new folder named "expenditure". Steps: find the files by name, create the folder, move each file. A tool that fully does one of these steps is relevant. Browsing folders can find the files, but with extra work.

Steps:
1. find the spending report files
2. create a folder named expenditure
3. move the files into it

### q08: Create a new branch, commit my changes, and open a pull request

The user has local changes and wants them on a new branch, committed, and proposed as a pull request on GitHub. Steps: create and switch to a new branch, stage and commit the changes, push the branch, then open the pull request. A tool that fully does one of these steps is relevant. The reference Git server cannot push, so it covers only the local steps. Tools for reviewing, commenting on or updating existing pull requests do not help.

Steps:
1. create and switch to a new branch
2. stage and commit the changes
3. push the branch to GitHub
4. open a pull request

### q09: List the open issues on this repo that I’m tagged in

The user wants the open issues in their GitHub repository where they are @-mentioned or assigned. The GitHub server's issue search passes GitHub's search filters through, so one call with is:open and mentions: (or assignee:) can do it. Listing open issues and filtering them by hand also works, with extra steps. Looking up the user's login helps fill in the filter. Browser and Docker tools do not help.

Steps:
1. list the open issues where I'm mentioned or assigned

### q10: Open this repo’s issues page in a browser and take a screenshot

The user wants a picture of their GitHub repository's issues page as it looks in a browser. Steps: open the page in a browser, then save a screenshot. A tool that fully does either step is relevant. Text snapshots of the page are not pictures, and listing issues through the GitHub API skips the browser.

Steps:
1. open the issues page in a browser
2. take a screenshot

### q11: Fill out the signup form on this page with test data and submit it

The user has a signup page open and wants an agent to fill every field with made-up test data and submit the form. Steps: fill in the fields, then submit. A tool that fills many fields at once, or clicks the submit button, fully does a step. Typing into one field at a time works with extra calls, and the agent first needs to read the page to find the fields.

Steps:
1. fill in the signup form fields with test data
2. submit the form

### q12: Add the “bug” label to issue 42 and assign it to me

The user is triaging issue 42 in their GitHub repository and wants it labeled "bug" and assigned to themselves. A tool that updates an issue's labels and assignees does it in one call. Looking up the user's own login helps fill in "me". Commenting, reading, or assigning someone else does not do the job.

Steps:
1. add the bug label to issue 42 and assign it to me

### q13: What's inside the config folder of my project, including all its subfolders?

The user wants to see every file and folder inside their project's config folder, at every depth. A tool that returns the whole nested tree in one call is fully relevant. Listing one folder at a time also works, but needs one call per subfolder. Tools that read file contents or only search by name do not show the structure.

Steps:
1. list everything in the config folder and its subfolders

### q14: Change the port from 8080 to 9090 in my server config file

The user wants one value changed in a config file: the port 8080 becomes 9090, and nothing else changes. A tool that edits a file in place by replacing a piece of text does it in one call. Reading the file first helps find the line, and rewriting the whole file works but risks losing other content. Tools that only list or move files, or edit settings outside files, do not help.

Steps:
1. replace port 8080 with 9090 in the server config file

### q15: How big is backup.zip and when was it last changed?

The user wants two facts about one file: its size and when it was last modified. A tool that returns a file's metadata (size and timestamps) answers both in one call. A folder listing that shows sizes covers part of it. Reading or unpacking the file's contents does not answer the question.

Steps:
1. get the size and last-changed time of backup.zip

### q16: What have I changed since my last commit?

The user wants to see their uncommitted work in the local repository: what changed, line by line, since the last commit. A tool that shows the diff of uncommitted changes is fully relevant. A status tool that lists changed files, or a diff of only staged or only unstaged changes, covers part of it. Commit history and diffs between branches do not answer the question.

Steps:
1. show the changes made since the last commit

### q17: What's different between my feature branch and main?

The user wants the differences between their feature branch and main, in the local clone or on GitHub. A tool that diffs two branches or commits is fully relevant. Listing the commits on each branch gives part of the picture, with extra work. Diffs of the working tree, or tools that merge or rebase, do not answer the question.

Steps:
1. compare the feature branch with main

### q18: What columns does the customers table have, and which ones can be left empty?

The user wants the structure of the customers table: its column names, their types, and which ones allow NULL. A tool that describes a table's columns, including nullability, is fully relevant. A general SQL tool also works, but the agent must write a catalog query first. Listing table names, reading rows, or performance stats do not answer the question.

Steps:
1. show the customers table's columns and which ones allow empty values

### q19: Find customers who placed more than five orders last month and save them to a CSV file

The user wants a list of customers who placed more than five orders last month, saved as a CSV file. Steps: run a read-only query on the database, then write the results to a file. A tool that fully does one of these steps is relevant. Tools that list tables or describe columns help write the query, and tools that change the database are not needed.

Steps:
1. find customers with more than five orders last month
2. save the results as a CSV file

### q20: Summarize what reviewers said on pull request 128

The user wants a summary of the feedback reviewers left on pull request 128 in their GitHub repository. Steps: read the overall reviews, then read the comments left on specific lines. A tool that fully does one of these steps is relevant; the pull request's details or diff give useful context only. Tools that write comments, approve, or merge do not help.

Steps:
1. read the reviews on pull request 128
2. read the inline review comments

### q21: Open my local site at localhost:3000 and tell me if the browser console shows any errors

The user wants to load their local site in a browser and know whether the console shows errors. Steps: open the page, then read the console messages. A tool that fully does either step is relevant; a page snapshot or screenshot does not show console output. Fetch tools that only download the HTML never run the page's scripts, so they cannot see console errors.

Steps:
1. open localhost:3000 in a browser
2. read the browser console messages

### q22: Get the README of the psf/requests project on GitHub

The user wants to read the README of the psf/requests repository on GitHub. A tool that reads a file's contents from a GitHub repository does it in one call. A fetch tool can also get it from the file's web address, and a browser can open and read the page with an extra step. Searching repositories only confirms the repo exists, and local Git tools need a clone first.

Steps:
1. get the README file of psf/requests

### q23: Spin up a throwaway Postgres 16 database in a container on port 5432

The user wants a temporary Postgres 16 database running in a new container, reachable on port 5432. A tool that starts a new container from an image with a port mapping does it in one call. Pulling the image first is a helpful extra step. Database tools cannot help yet, because the database does not exist, and listing containers does not start one.

Steps:
1. start a Postgres 16 container with port 5432 open

### q24: Restart the api container and show me its logs since the restart

The user wants the container named api restarted and then wants to see only the logs it wrote after the restart. Steps: restart the container, then read its logs from the restart time on. A tool that fully does either step is relevant; stopping and starting the container separately works with an extra call. Removing or recreating the container, or listing images, does not help.

Steps:
1. restart the api container
2. show its logs since the restart

### q25: What's eating up all the space in my downloads folder?

The user wants to know which files or folders take up the most disk space in their downloads folder. A tool that lists a folder's contents with their sizes is fully relevant, since the agent can sort by size. Listing names only, or checking one file's size at a time, works with many extra calls. Tools that read or move files do not answer the question.

Steps:
1. find the biggest files and folders in the downloads folder

### q26: Which pull requests are waiting for my review?

The user wants the open pull requests on GitHub where someone asked them for a review. A tool that searches pull requests with GitHub's filters (such as review-requested) does it in one call. Listing open pull requests and checking each one's requested reviewers works with extra steps, and looking up the user's own login helps fill in the filter. Tools that create, merge, or comment on pull requests do not help.

Steps:
1. list the open pull requests where my review is requested

### q27: Undo my last commit but keep the changes in my files

The user made a commit too early and wants it taken back, while their edits stay in their files. A tool that resets the branch to an earlier commit and keeps the working files (a soft or mixed reset) is fully relevant. Showing the log helps find the previous commit. Reverting with a new commit, a hard reset that throws away the edits, or discarding file changes is not what they asked for.

Steps:
1. move the branch back one commit while keeping the file changes

### q28: Tag the current commit as v2.1.0 and publish a GitHub release for it with notes from the merged PRs

The user wants to mark the current commit as version 2.1.0 and publish a release on GitHub whose notes list the merged pull requests. Steps: create the tag, gather the pull requests merged since the last release, then create the release. A tool that fully does one of these steps is relevant; listing tags or past releases helps find where the last release was. Tools that open, review, or merge pull requests do not help.

Steps:
1. tag the current commit as v2.1.0
2. list the pull requests merged since the last release
3. create a GitHub release for the tag with those notes

### q29: Has GitHub flagged any leaked passwords or tokens in this repo that nobody has dealt with yet?

The user wants to know whether GitHub's secret scanning found credentials in their repository that are still unresolved. A tool that lists a repository's secret scanning alerts, filtered to open ones, is fully relevant. Tools that list other security alerts (such as code scanning or dependency alerts) do not answer the question. Searching the code or commit history by hand is a different, weaker check than GitHub's own alerts.

Steps:
1. list the repo's open secret alerts

### q30: A security bot says a Stripe key leaked in our repo. Find that alert and tell me which file and commit it came from

The user wants the specific secret scanning alert for a leaked Stripe key and the location where it was found. Steps: find the alert among the repository's secret alerts, then read its details, including the file and commit. A tool that fully does either step is relevant; reading the file or commit afterwards adds context. Tools for other kinds of security alerts, or for issues, do not help.

Steps:
1. find the open secret alert for the Stripe key
2. get where it was found (file and commit)

### q31: How do I set up middleware in the latest Next.js? Use the current docs, not what you remember

The user wants up-to-date documentation on Next.js middleware, not the agent's possibly outdated memory. A tool that returns current library documentation for a topic is fully relevant; finding the library's ID in the docs service first is a helper step. Fetch tools and browsers can load the docs page if the agent knows its address, with extra work. Tools for code, containers, or databases do not help.

Steps:
1. look up the current Next.js docs on middleware

### q32: Check the current React Router docs for how loaders work, then add one to src/routes.tsx

The user wants the agent to read the current React Router documentation on data loaders and then update a file in their project to use one. Steps: look up the docs, then edit the file. A tool that fully does one of these steps is relevant; reading the file first helps make the edit. Searching GitHub code or opening a browser can find examples, but with more work.

Steps:
1. look up the current React Router docs on loaders
2. edit src/routes.tsx to add a loader

### q33: Add an index on orders.customer_id and check whether my lookup query got faster

The user wants to speed up a query by adding an index on the customer_id column of the orders table, and to check that it helped. Steps: get the query plan before, create the index, then get the plan again. A tool that explains a query's plan, or runs SQL that changes the schema, fully does a step; index-advice tools give useful context. Read-only SQL tools cannot create the index, and listing tables does not help.

Steps:
1. show the query plan for the lookup query
2. create an index on orders.customer_id
3. show the query plan again and compare

### q34: Run the SQL in migrations/004_add_status.sql against my local database

The user wants the SQL statements from a migration file in their project applied to their local Postgres database. Steps: read the file, then run its SQL. A tool that fully does either step is relevant; the SQL tool must allow writes, since migrations change the schema. Read-only query tools, and tools that only list tables, cannot apply the migration.

Steps:
1. read the migration file
2. run its SQL on the local database

### q35: Delete all my stopped Docker containers, they're piling up

The user wants every container that is no longer running removed, to clean up. A tool that removes all stopped containers at once (a prune) is fully relevant. Listing containers and then removing them one at a time works with extra calls. Removing images or volumes, or stopping running containers, is not what they asked for.

Steps:
1. remove all stopped containers

### q36: Why does the worker container keep crashing? Check how it's set up and what it printed before it died

The user wants to find out why the container named worker keeps exiting. Steps: look at the container's configuration and state (such as its command, environment, restart policy, and exit code), then read its last logs. A tool that fully does either step is relevant; resource stats add context. Restarting the container or listing images does not explain the crash.

Steps:
1. inspect the worker container's settings
2. read its recent logs

### q37: Download the standard Python .gitignore from GitHub's gitignore templates and save it as .gitignore in my project

The user wants the community Python .gitignore template copied into their project. Steps: get the template's text, then write it to a file named .gitignore. A tool that fully does either step is relevant; a fetch tool can download the raw file, and a tool that reads files from a GitHub repository also works. Local Git tools do not download files from other repositories.

Steps:
1. get the Python .gitignore template
2. save it as .gitignore in the project

### q38: Summarize this blog post for me in five bullets

The user gives a link to a blog post and wants a short summary; the agent writes the summary itself. A tool that downloads a web page and returns its readable text is fully relevant. A browser can do it in two steps: open the page, then read it. Tools that return only links, headers, or a screenshot do not give the text to summarize.

Steps:
1. download the blog post's text

### q39: Keep clicking 'Load more' on this page until every comment is showing, then give me all the comments

The user wants every comment on a page that loads them in batches, which requires clicking a button repeatedly in a real browser. Steps: click the button until no more load, then read the page's text. A tool that fully does either step is relevant; a page snapshot helps find the button. Fetch tools only get the first batch, because they cannot click.

Steps:
1. click the Load more button until it disappears
2. read all the comments on the page

### q40: Show me how my homepage looks on a phone-sized screen

The user wants to see their homepage as it would appear on a mobile phone. Steps: open the page, set the browser window to a phone-sized width and height, then take a screenshot. A tool that fully does one of these steps is relevant. Text snapshots are not pictures, and fetch tools return HTML that does not show the layout.

Steps:
1. open the homepage in a browser
2. resize the window to a phone screen size
3. take a screenshot

## Changes

- 2026-12-10: q03 and q04 narratives corrected; they said no secret-scanning or docs tool exists, but both were added at the collection freeze (`data/FREEZE.md`).
