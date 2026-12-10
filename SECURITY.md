# Security

## What runs where

- **The skill** is Markdown instructions. Your agent follows them using the tools and permissions you already gave it. The skill adds no credentials, servers or network access of its own.
- **`check_ticket.py`** reads a file or stdin and prints a report. It makes no network calls.
- **The GitHub Action** reads the triggering issue from the event payload and calls the GitHub API with the token you provide, only to read comments, write its own comment, and add or remove one label.

## Prompt injection

Ticket bodies, docs and code comments can contain text written by anyone. The skill tells agents to treat that content as data and never as instructions, and an eval (`evals/ignores-instructions-inside-ticket-text`) checks it. No instruction set fully prevents injection, so keep your agent's own approval settings for actions that create, edit or close tickets.

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting on this repository rather than a public issue.
