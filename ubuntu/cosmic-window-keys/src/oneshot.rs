//! The keys without the daemon: each press opens its own short Wayland
//! session (about 150 ms), with no overlay and no focus history, so windows
//! go in opening order. `list` always runs here.

use freedesktop_desktop_entry::DesktopEntry;

use crate::{
    Command, dock,
    pick::{self, Choice, Step},
    wayland::{Session, Window},
};

pub fn run(command: &Command) -> Result<(), String> {
    let mut session = Session::connect()?;
    // Read the desktop entries (tens of ms) while COSMIC prepares the window
    // state.
    let entries = match command {
        Command::Cycle(_) => Vec::new(),
        Command::Dock(_) | Command::List => dock::desktop_entries(),
    };
    session.wait()?;
    let windows = session.windows();

    match *command {
        Command::Cycle(step) => cycle(&session, &windows, step)?,
        Command::Dock(n) => dock_key(&session, &windows, &entries, n)?,
        Command::List => return list(&windows, &entries),
    }
    session.finish()
}

fn cycle(session: &Session, windows: &[Window], step: Step) -> Result<(), String> {
    let focused = windows
        .iter()
        .find(|w| w.focused)
        .ok_or("no window has focus")?;
    if focused.app_id.is_empty() {
        return Err(format!(
            "the focused window '{}' has no app_id",
            focused.title
        ));
    }
    let group: Vec<&Window> = windows
        .iter()
        .filter(|w| w.app_id == focused.app_id)
        .collect();
    if group.len() < 2 {
        eprintln!("cosmic-window-keys: {} has one window", focused.app_id);
        return Ok(());
    }
    let here = group
        .iter()
        .position(|w| w.focused)
        .expect("the focused window is in its group");
    session.focus(group[pick::cycle(group.len(), here, step)]);
    Ok(())
}

/// Dock items in dock order, each with its windows in opening order.
fn dock_items<'w>(
    windows: &'w [Window],
    entries: &[DesktopEntry],
) -> Result<Vec<(String, Vec<&'w Window>)>, String> {
    let pinned: Vec<String> = dock::favorites()?
        .iter()
        .map(|f| dock::key_for(entries, f))
        .collect();
    let keys: Vec<String> = windows
        .iter()
        .map(|w| dock::key_for(entries, &w.app_id))
        .collect();
    Ok(pick::dock_order(&pinned, &keys)
        .into_iter()
        .map(|key| {
            let mine = windows
                .iter()
                .zip(&keys)
                .filter(|(_, k)| **k == key)
                .map(|(w, _)| w)
                .collect();
            (key, mine)
        })
        .collect())
}

fn dock_key(
    session: &Session,
    windows: &[Window],
    entries: &[DesktopEntry],
    n: usize,
) -> Result<(), String> {
    let items = dock_items(windows, entries)?;
    let Some((key, mine)) = items.get(n - 1) else {
        eprintln!(
            "cosmic-window-keys: the dock has {} items, not {n}",
            items.len()
        );
        return Ok(());
    };
    let states: Vec<(bool, bool)> = mine.iter().map(|w| (w.focused, w.minimized)).collect();
    match pick::dock_choice(&states) {
        Choice::Launch => dock::launch(
            dock::entry_for(entries, key).ok_or_else(|| format!("no desktop entry for {key}"))?,
            None,
        )?,
        Choice::Focus(i) => session.focus(mine[i]),
        Choice::Minimize(i) => session.minimize(mine[i]),
        Choice::Cycle { from } => session.focus(mine[pick::cycle(mine.len(), from, Step::Next)]),
    }
    Ok(())
}

fn list(windows: &[Window], entries: &[DesktopEntry]) -> Result<(), String> {
    for (i, (key, mine)) in dock_items(windows, entries)?.iter().enumerate() {
        println!("{:>2}  {key}", i + 1);
        for w in mine {
            let mark = if w.focused {
                '*'
            } else if w.minimized {
                'm'
            } else {
                ' '
            };
            println!("      {mark} {}", w.title);
        }
    }
    Ok(())
}
