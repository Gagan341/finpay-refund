# Terminal Workflow

Use these commands from the project root in Cursor, VS Code, or any terminal.

## First setup

```bat
scripts\setup.cmd
```

This creates the backend virtual environment, installs Python packages, and installs frontend packages.

## Run the app

Open two terminals.

Terminal 1:
```bat
scripts\run-backend.cmd
```

Terminal 2:
```bat
scripts\run-frontend.cmd
```

Then open:

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs

## Test

```bat
scripts\test-backend.cmd
```

## Save and push changes

Check what changed:

```powershell
git status
```

Commit and push manually:

```powershell
git add .
git commit -m "Describe your change"
git push
```

Or use the helper:

```bat
scripts\push-changes.cmd -Message "Describe your change"
```

## Clone on another computer

```powershell
git clone https://github.com/Gagan341/finpay-refund.git
cd finpay-refund
scripts\setup.cmd
```

Requirements: Python 3.11+, Node.js 18+, Git.

PowerShell users can also run the matching `.ps1` files directly if script execution is enabled.
