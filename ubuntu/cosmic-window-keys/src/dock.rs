//! The COSMIC dock's items, matched the way the dock matches them.
//!
//! The dock (cosmic-app-list in pop-os/cosmic-applets) shows the pinned apps
//! from its `favorites` config, then the running apps that are not pinned. It
//! puts a window under an icon when both resolve to the same desktop entry
//! through `freedesktop_desktop_entry::find_app_by_id`; this module does the
//! same with the same crate version as libcosmic (0.8.4).

use std::{os::unix::process::CommandExt, path::PathBuf, process::Command};

use freedesktop_desktop_entry::{self as fde, DesktopEntry, unicase::Ascii};

const FAVORITES: &str = "com.system76.CosmicAppList/v1/favorites";

/// Every desktop entry on the system, loaded the way the dock loads them.
pub fn desktop_entries() -> Vec<DesktopEntry> {
    fde::desktop_entries(&fde::get_languages_from_env())
}

/// The pinned app ids, from the user's config or else COSMIC's default.
pub fn favorites() -> Result<Vec<String>, String> {
    let config = std::env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))
        .ok_or("neither XDG_CONFIG_HOME nor HOME is set")?;
    let path = [
        config.join("cosmic").join(FAVORITES),
        PathBuf::from("/usr/share/cosmic").join(FAVORITES),
    ]
    .into_iter()
    .find(|p| p.exists())
    .ok_or("no dock favorites config")?;
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    ron::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))
}

/// The dock's key for an app id: the id of its desktop entry, or the app id
/// itself when no entry matches (the dock then shows a generic icon).
pub fn key_for(entries: &[DesktopEntry], app_id: &str) -> String {
    fde::find_app_by_id(entries, Ascii::new(app_id))
        .map_or_else(|| app_id.to_string(), |e| e.id().to_string())
}

/// The desktop entry behind a dock key, if one exists.
pub fn entry_for<'a>(entries: &'a [DesktopEntry], key: &str) -> Option<&'a DesktopEntry> {
    entries.iter().find(|e| e.id() == key)
}

/// Starts the app. With `token` (the shortcut's `XDG_ACTIVATION_TOKEN`, which
/// the daemon receives over the socket), COSMIC lets the app's first window
/// take focus; without it, the child inherits this process's own token.
pub fn launch(entry: &DesktopEntry, token: Option<&str>) -> Result<(), String> {
    let mut args = entry
        .parse_exec()
        .map_err(|e| format!("{}: {e}", entry.id()))?;
    if entry.terminal() {
        args.insert(0, "xdg-terminal-exec".into());
    }
    let (program, rest) = args
        .split_first()
        .ok_or_else(|| format!("{}: empty Exec", entry.id()))?;
    let mut cmd = Command::new(program);
    cmd.args(rest).stdin(std::process::Stdio::null());
    if let Some(dir) = entry.path() {
        cmd.current_dir(dir);
    }
    if let Some(token) = token {
        cmd.env("XDG_ACTIVATION_TOKEN", token)
            .env("DESKTOP_STARTUP_ID", token);
    }
    // Its own process group, so closing a terminal that ran this does not take
    // the app with it.
    cmd.process_group(0);
    cmd.spawn().map_err(|e| format!("{program}: {e}"))?;
    Ok(())
}
