<!--
SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
SPDX-License-Identifier: CC-BY-4.0
-->

# Software environment for building the StepUp talk

## Requirements

You need a Linux environment with `git` and `curl` installed.
The commands below are [Bash](<https://en.wikipedia.org/wiki/Bash_(Unix_shell)>) commands,
which you can run in a terminal.
It is assumed that you have a [GitHub.com](https://github.com/) account with SSH access.
The `./setup.sh` script will bootstrap a minimal self-contained Python environment
and install StepUp and other dependencies to rebuild the talk from scratch.

The slides are built with [Animo](https://typst.app/universe/package/animo),
a Typst presentation package.
It is assumed that you have [Typst](https://github.com/typst/typst) >= 0.15 installed on your system.

## Getting started

Clone the repository (or fork it and clone your fork):

```bash
git clone git@github.com:reproducible-reporting/2026-talk-stepup-rse.git
cd 2026-talk-stepup-rse
```

Create the Python environment with the `setup.sh` script:

```bash
./setup.sh
```

This will download and install [uv](https://docs.astral.sh/uv/),
create a virtual environment in the `.venv` directory,
and clone the [ugentish](https://github.com/reproducible-reporting/ugentish) repository
(over ssh) with the slide theme into the `ugentish` directory.
It also install [prek](https://prek.j178.dev/) as a pre-commit hook.

### Working in the StepUp environment

Before you can run `stepup build` (or `sb`) or use installed tools,
you need to activate the environment.

A subshell is the simplest and most robust way to activate the environment.

```bash
./shell.sh
```

(This script is created by the `setup.sh` script.)
When you exit the subshell, you will return to your original environment.

The more traditional `source .venv/bin/activate` command is not recommended,
as it does not allow for customization.
In addition, exiting the subshell offers a cleaner way to return to the original environment.

For those who prefer to use [`direnv`](https://direnv.net/),
a `.envrc` file is also created that activates the environment when you `cd` into the repository.

### Rebuilding the talk

The [`talk/`](talk/) directory contains the full source material for the talk,
and a workflow definition to rebuild the talk from scratch.
After activating the environment, you can rebuild the talk with the following commands:

```bash
cd talk/
sb
```

The build produces `slides.html`, to be used for a presentation in a browser, and `handout.pdf`.
