# Relevance judging: task and scale

## Task

An AI agent is connected to many tool servers. A developer has written a request in plain English.
The agent will read a short list of tools and pick the ones it calls to carry out the request.

You get the request, a narrative that says what the developer wants and what counts as relevant,
the steps the request needs, and a list of tools. Each tool has its server, name, description, and
parameters. Grade how relevant each tool is to the request, on the scale below. Grade every tool on
its own; tools from different servers that do the same job get the same grade.

## Relevance scale

- **3**: does the request, or one required step of a multi-step request, by itself.
- **2**: does it partly, only with extra steps, or looks up something a step needs (such as the user's login).
- **1**: related, but cannot do the request.
- **0**: not relevant.

Each tool gets the highest grade that fits.

## Evidence

Judge only from the tool's name, description and schema. If a grade depends on behavior the
description doesn't state, say so in the reason.

Give a short reason for each grade.
