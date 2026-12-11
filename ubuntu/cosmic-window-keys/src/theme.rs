//! Colors and corner radii from the active COSMIC theme, so the switcher
//! matches the rest of the desktop.
//!
//! The theme lives in RON files such as
//! `~/.config/cosmic/com.system76.CosmicTheme.Dark/v1/accent`; COSMIC's
//! defaults sit in the same layout under `/usr/share/cosmic`.

use std::path::PathBuf;

use ron::Value;

/// Straight (not premultiplied) RGBA, each 0..1.
#[derive(Clone, Copy, Debug)]
pub struct Rgba(pub f32, pub f32, pub f32, pub f32);

pub struct Theme {
    pub accent: Rgba,
    pub background: Rgba,
    pub text: Rgba,
    /// Corner radius of the panel, in logical pixels.
    pub radius_panel: f32,
    /// Corner radius of the selected row, in logical pixels.
    pub radius_row: f32,
}

impl Default for Theme {
    /// COSMIC's default dark theme.
    fn default() -> Self {
        Self {
            accent: Rgba(0.388, 0.816, 0.875, 1.0),
            background: Rgba(0.106, 0.106, 0.106, 1.0),
            text: Rgba(0.753, 0.753, 0.753, 1.0),
            radius_panel: 16.0,
            radius_row: 8.0,
        }
    }
}

impl Theme {
    /// Reads the theme; any value it cannot read keeps COSMIC's default.
    pub fn load() -> Self {
        let mut theme = Self::default();
        let dark = read("com.system76.CosmicTheme.Mode", "is_dark")
            .and_then(|v| v.into_rust::<bool>().ok())
            .unwrap_or(true);
        let component = if dark {
            "com.system76.CosmicTheme.Dark"
        } else {
            "com.system76.CosmicTheme.Light"
        };
        let color = |key: &str, path: &[&str]| read(component, key).and_then(|v| rgba(&v, path));
        if let Some(c) = color("accent", &["base"]) {
            theme.accent = c;
        }
        if let Some(c) = color("background", &["base"]) {
            theme.background = c;
        }
        if let Some(c) = color("background", &["on"]) {
            theme.text = c;
        }
        if let Some(radii) = read(component, "corner_radii") {
            if let Some(r) = first_radius(&radii, "radius_m") {
                theme.radius_panel = r;
            }
            if let Some(r) = first_radius(&radii, "radius_s") {
                theme.radius_row = r;
            }
        }
        theme
    }
}

/// Reads one config key: the user's file, else COSMIC's default.
fn read(component: &str, key: &str) -> Option<Value> {
    let config = std::env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))?;
    let relative = PathBuf::from(component).join("v1").join(key);
    [config.join("cosmic"), PathBuf::from("/usr/share/cosmic")]
        .iter()
        .map(|dir| dir.join(&relative))
        .find_map(|p| ron::from_str(&std::fs::read_to_string(p).ok()?).ok())
}

fn field<'v>(value: &'v Value, name: &str) -> Option<&'v Value> {
    match value {
        Value::Map(map) => map.get(&Value::String(name.into())),
        _ => None,
    }
}

fn number(value: &Value) -> Option<f32> {
    match value {
        #[allow(clippy::cast_possible_truncation)]
        Value::Number(n) => Some(n.into_f64() as f32),
        _ => None,
    }
}

/// Follows `path` into a struct and reads `(red, green, blue, alpha)` there.
fn rgba(value: &Value, path: &[&str]) -> Option<Rgba> {
    let c = path.iter().try_fold(value, |v, name| field(v, name))?;
    Some(Rgba(
        number(field(c, "red")?)?,
        number(field(c, "green")?)?,
        number(field(c, "blue")?)?,
        number(field(c, "alpha")?)?,
    ))
}

/// The first corner of a radius like `radius_m: (16.0, 16.0, 16.0, 16.0)`.
fn first_radius(radii: &Value, name: &str) -> Option<f32> {
    match field(radii, name)? {
        Value::Seq(corners) => number(corners.first()?),
        _ => None,
    }
}
