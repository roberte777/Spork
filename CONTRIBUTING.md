# Contributing to Spork

## Branches, commits, and pull requests

All changes reach `main` through a pull request. GitHub squash-merges each one.

- **Branch names** follow `SPORK-<issue>/<short-slug>`, for example `SPORK-12/meal-plan-dates`. Contributors working from a fork can use any branch name.
- **Commits and PR titles** use [Conventional Commits](https://www.conventionalcommits.org/) with the `feat:`, `fix:`, or `chore:` prefix and no scope. Add `!` before the colon for a breaking change. The PR title becomes the squash-merge commit subject, so keep it under about 70 characters.
- **Fill in the pull request template.** Every section, every time. The **Version** section decides whether the merge cuts a minor or patch release; pick one, or add the `no release` label.
- **Run the checks first.** Run `just py-check` and `just ui-check` before you mark a PR ready for review. If you changed APIs, update the documentation.
- **Open as a draft** if the work isn't finished.

### Releases

Every merged PR cuts a GitHub release and publishes its Docker image. There is no changelog to edit; the release notes come from the merged PRs.

- An unlabeled PR is a patch release. The `minor version` label makes it a minor release, and `no release` skips it.
- An unlabeled PR that only changes `*.md`, `docs/`, or `.github/` is skipped.
- Commits pushed straight to `main` never release. Each push to `main` publishes the `nightly` image.

## Writing Style
This guidance applies to pull request titles, pull request bodies, commit messages, and code comments.

- Write naturally. Use short-to-medium sentences, active voice, and direct language. Assume that the reader knows the codebase.
- PR bodies are terse bullets, not paragraphs. Describe the change and how to check it.
- Never write transient comments or comments that document point-in-time intent (e.g. notes about what changed, why an edit was made, or what was there before).
- Write comments that document what the code does only when the code is not self-documenting.

### UI Text
New or changed strings in `frontend/app/lang/messages/en-US.json` are what users read, so they follow their own rules. The guidance above applies to contributor prose, not to UI text.

- Write what a person would naturally say on that screen. Read the string out loud in context.
- Text written with an LLM is fine, but it should not sound like it. Avoid filler, marketing tone, and over-explaining.
- State what a thing does. Leave out hype words such as "seamless", "effortless", "powerful", or "magical".
- Match the existing app. Reuse an existing string when one fits, and use the same terms the rest of the app uses for the same thing.
- Match the capitalization of similar elements. Short labels such as buttons, titles, menu items, and field labels use Title Case. Messages and descriptions written as sentences use sentence case.
- Add new strings to `en-US.json`.

### Visual Design
Changes to anything users see follow the [design guide](https://github.com/roberte777/Spork/blob/main/frontend/DESIGN.md).

### Tooltips and Hover
Tooltips and controls that only appear on hover don't work on touch screens, or need an awkward tap to reveal. Never make them the only way to use a feature or see a piece of information.

They're fine as extras. For example, a tooltip can name an icon button or show the full text of a value that's cut off, as long as the user can get to the same thing without hovering.

## Any contributions you make will be under the AGPL Software License
In short, when you submit code changes, your submissions are understood to be under the same [AGPL License](https://choosealicense.com/licenses/agpl-3.0/) that covers the project. Feel free to contact the maintainers if that's a concern.

## Report bugs using GitHub's [issues](https://github.com/roberte777/Spork/issues)
We use GitHub issues to track public bugs. Report a bug by [opening a new issue](https://github.com/roberte777/Spork/issues/new); it's that easy!

## Write bug reports with detail, background, and sample code
**Great Bug Reports** tend to have:

- A quick summary and/or background
- Steps to reproduce
    * Be specific!
    * Give sample code if you can. [This stackoverflow question](http://stackoverflow.com/q/12488905/180626) includes sample code that *anyone* with a base R setup can run to reproduce what I was seeing
- What you expected would happen
- What actually happens
- Notes (possibly including why you think this might be happening, or stuff you tried that didn't work)

People *love* thorough bug reports. I'm not even kidding.


## License
By contributing, you agree that your contributions will be licensed under its AGPL License.

## References
This document was adapted from the open-source contribution guidelines for [Facebook's Draft](https://github.com/facebookarchive/draft-js/blob/main/CONTRIBUTING.md)
