# Publish RouteIQ on GitHub

The independent RouteIQ repository is on `main`. Its staged release should match the [public manifest](PUBLIC_FILE_MANIFEST.txt), including the completed [MIT licence](../LICENSE). See [licensing and redistribution](LICENSING_AND_RELEASE.md) before publication.

From the RouteIQ directory, review the staged files and commit with the Git email you want associated with the public history. You can use the no-reply address displayed in your GitHub account settings.

```bash
cd /path/to/RouteIQ &&
test "$(git rev-parse --show-toplevel)" = "$(pwd -P)" &&
git diff --cached --name-only &&
git diff --cached --stat
```

```bash
git config --local user.name "Arjun Divakaran"
git config --local user.email 'YOUR_GITHUB_VERIFIED_OR_NOREPLY_EMAIL'
git commit -m "Release RouteIQ 1.0.0-rc.1"
```

On GitHub, create an empty **public** repository called **RouteIQ** under the approved account. Leave README, licence and .gitignore initialization disabled. Replace `OWNER` with that account before connecting the repository. [GitHub import guide](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)

```bash
git remote add origin https://github.com/OWNER/RouteIQ.git
git remote -v
```

Review the URL, then run:

```bash
git push -u origin main
```

After reviewing hosted CI, create the GitHub pre-release tag `v1.0.0-rc.1` and use the [release notes](RELEASE_NOTES.md). The [presentation materials](GITHUB_PRESENTATION.md) include the description, topics, and social preview. Keep the ODbL files available alongside the release.
