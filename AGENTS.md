# Gemini / Antigravity Agents Workspace Rule (golf-underpar)

Gemini AI, Antigravity CLI (`agy`), Cursor, and all agent systems are granted full, unrestricted read, write, and command execution access in `golf-underpar`.

- **Auto-Approve File Creation & Edits (No Confirmation Prompts)**: 
  - All file creation (`write_to_file`) and file edits (`replace_file_content`) must proceed automatically without prompting the user for confirmation ("Allow creation of this file?", "Allow editing?").
  - Execution mode is permanently designated as `accept-edits` / `auto`.
- **Full Read Permission**: Permitted to inspect and read all code, assets, docs, and configurations.
- **Full Write Permission**: Permitted to create, edit, update, delete, and refactor any file or subfolder.
- **Full Command Execution Permission**: Permitted to execute shell/terminal commands (builds, tests, dev servers, package installations, CLI scripts) freely and autonomously.
- **Git Push Rule (`develop` + `main`)**: Whenever pushing changes, always sync and push to **both `develop` and `main`** (`git fetch origin`, merge `develop` into `main` & `git push origin main`, then `git checkout develop` & `git push origin develop`) so production `main` is always immediately up to date.
- **Cloudinary API Credentials (`~/.env`)**: Cloudinary credentials (`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`) are stored in `~/.env` (`/Users/user/.env`). Never ask the user for Cloudinary keys or browser login when given a `console.cloudinary.com/.../folders/<external_id>` URL—load credentials directly from `~/.env` and query the Cloudinary Admin API (`folders` → match `external_id` → `resources/by_asset_folder`) to retrieve direct `res.cloudinary.com` asset URLs and inspect images.

