//! Decisions with no Wayland in them, so tests can run without a desktop.

/// Direction of a cycle through one app's windows.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Step {
    Next,
    Prev,
}

/// Index in a group of `len` windows after stepping once from `from`, wrapping.
pub fn cycle(len: usize, from: usize, step: Step) -> usize {
    match step {
        Step::Next => (from + 1) % len,
        Step::Prev => (from + len - 1) % len,
    }
}

/// What a dock key press does, like a click on the dock icon.
#[derive(Debug, PartialEq)]
pub enum Choice {
    /// The app has no window: start it.
    Launch,
    /// Focus window `i` of the app (un-minimizing it if needed).
    Focus(usize),
    /// Minimize window `i`: the app's only window already has focus.
    Minimize(usize),
    /// The app has several windows and window `from` has focus: move on
    /// from it (the switcher, or the next window without one).
    Cycle { from: usize },
}

/// Picks the action for a dock item whose windows have these (focused,
/// minimized) states, in preference order: most recently used first when
/// that is known, else opening order.
///
/// One window toggles like a click on the icon: focus it, or minimize it if
/// it has focus. Where the dock opens a window list for several windows, a key
/// press cycles if the app has focus, else focuses the first window that is
/// not minimized.
pub fn dock_choice(windows: &[(bool, bool)]) -> Choice {
    match windows {
        [] => Choice::Launch,
        [(true, _)] => Choice::Minimize(0),
        [_] => Choice::Focus(0),
        _ => match windows.iter().position(|&(focused, _)| focused) {
            Some(from) => Choice::Cycle { from },
            None => Choice::Focus(
                windows
                    .iter()
                    .position(|&(_, minimized)| !minimized)
                    .unwrap_or(0),
            ),
        },
    }
}

/// Dock order: pinned keys first, in their order, then the keys of running
/// apps that are not pinned, in the order their first open window appears.
pub fn dock_order(pinned: &[String], window_keys: &[String]) -> Vec<String> {
    let mut order = pinned.to_vec();
    for key in window_keys {
        if !order.contains(key) {
            order.push(key.clone());
        }
    }
    order
}

/// Moves `item` to the front of a most-recently-used list, adding it if new.
pub fn touch<T: PartialEq>(mru: &mut Vec<T>, item: T) {
    if let Some(i) = mru.iter().position(|x| *x == item) {
        mru.remove(i);
    }
    mru.insert(0, item);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cycle_wraps_both_ways() {
        assert_eq!(cycle(3, 2, Step::Next), 0);
        assert_eq!(cycle(3, 0, Step::Prev), 2);
        assert_eq!(cycle(3, 1, Step::Next), 2);
    }

    #[test]
    fn dock_choice_follows_the_icon_click() {
        assert_eq!(dock_choice(&[]), Choice::Launch);
        assert_eq!(dock_choice(&[(false, false)]), Choice::Focus(0));
        assert_eq!(dock_choice(&[(false, true)]), Choice::Focus(0));
        assert_eq!(dock_choice(&[(true, false)]), Choice::Minimize(0));
    }

    #[test]
    fn dock_choice_with_several_windows() {
        assert_eq!(
            dock_choice(&[(false, false), (true, false)]),
            Choice::Cycle { from: 1 }
        );
        // Not focused: first window that is not minimized.
        assert_eq!(
            dock_choice(&[(false, true), (false, false)]),
            Choice::Focus(1)
        );
        // All minimized: the first.
        assert_eq!(
            dock_choice(&[(false, true), (false, true)]),
            Choice::Focus(0)
        );
    }

    #[test]
    fn dock_order_appends_unpinned_apps_once() {
        let pinned = ["code".to_string(), "firefox".to_string()];
        let windows = ["chromium", "code", "term", "chromium"].map(String::from);
        assert_eq!(
            dock_order(&pinned, &windows),
            ["code", "firefox", "chromium", "term"]
        );
    }

    #[test]
    fn touch_moves_to_front_once() {
        let mut mru = vec![1, 2, 3];
        touch(&mut mru, 3);
        assert_eq!(mru, [3, 1, 2]);
        touch(&mut mru, 4);
        assert_eq!(mru, [4, 3, 1, 2]);
    }
}
