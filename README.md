## A LSP implementation for LogSeq flavored markdown

> **Unmaintained.** There is no active feature development or support. The repository stays open for automated dependency patches; this is not a promise of security fixes or new releases. For the current dependency fixes, build from source. Older release assets and the old checked-in binary don't receive these updates.

- Attempts to improve the cli editing experience of markdown files that have log seq embed and queries by support hover, go to definition, and select references

## Usage

- Build from source with `go build -o logseqlsp .` and put the binary on your PATH. Then configure your lsp integration with the binary name.
- Editor configuration examples:
  - In helix add this to `~/.config/helix/languages.toml`
    - ```yaml
          [[language]]
          name = "markdown"
          scope = "source.md"
          injection-regex = "md|markdown"
          file-types = ["md", "markdown"]
          language-server = { command = "logseqlsp", args=["-t", "{your-token}", "-p", "{lsp-port}", "--log-file", "{/path/to/file}"] }
          indent = { tab-width = 2, unit = "  " }
      ```
  - In Emacs, add the following as your `eglot` config
    - ``` emacs-lisp
      (use-package eglot
        :ensure t
        :config
        (add-to-list 'eglot-server-programs '(markdown-mode . ("logseqlsp" "-t" "{your-token}" "--log-file" "{/path/to/file}")))
        (add-hook 'markdown-mode-hook 'eglot-ensure))
      ```
