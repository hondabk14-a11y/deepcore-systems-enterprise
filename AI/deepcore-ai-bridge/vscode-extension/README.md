# DeepCore AI Bridge for VS Code

Read-only VS Code integration for the DeepCore AI Bridge.

## Development

1. Open this repository in VS Code.
2. Open `AI/deepcore-ai-bridge/vscode-extension`.
3. Press `F5` to launch an Extension Development Host.
4. Open a source file in the DeepCore repository.
5. Use the editor context menu or Command Palette and run **DeepCore: Review Current File with OpenAI**.

The extension launches the repository bridge in a terminal. It does not write files or commit changes.

## Security

- Keep `OPENAI_API_KEY` in the local `.env` used by the bridge.
- Never commit API keys, private keys, wallet seeds, certificates, or other credentials.
- Treat AI output as advisory review material.
- Ledger authority, cryptographic verification, consensus safety, authorization, and production release decisions remain outside the AI bridge.

## Reproducible packaging and dependency checks

Use Node.js 24 (the CI version), run `npm ci`, then `npm audit --audit-level=low`
and `npm run package`. Packaging uses the installed, lockfile-pinned `vsce`
binary. Pull requests changing the extension run the same checks before upload.

`@vscode/vsce` is pinned to 4.1.1. Its `minimatch` dependency is narrowly
overridden to 11.0.28 because the upstream 10.x constraint prevents selecting
the patched major version. The packager's named `minimatch` API calls and VSIX
file selection were verified with this override. Recheck the override when
updating `vsce`, and remove it once upstream permits a patched dependency.
Do not use `npm audit fix --force` or suppress audits to make CI pass.
