//! Draws the switcher: a panel with the app's icon and name, then one row per
//! window, the selected row highlighted. Only drawing here, no Wayland.

use std::{collections::HashMap, path::PathBuf};

use cosmic_text::{
    Attrs, Buffer, Color, Ellipsize, EllipsizeHeightLimit, Family, FontSystem, Metrics, Shaping,
    SwashCache, Weight, Wrap,
};
use resvg::{tiny_skia as sk, usvg};

use crate::theme::{Rgba, Theme};

// Layout, in logical pixels.
const PAD: f32 = 16.0;
const ICON: f32 = 32.0;
const HEADER_H: f32 = 40.0;
const GAP: f32 = 8.0;
const ROW_H: f32 = 36.0;
const ROW_PAD: f32 = 12.0;
const MIN_W: f32 = 360.0;
const MAX_W: f32 = 720.0;
const HEADER_PT: f32 = 16.0;
const TITLE_PT: f32 = 14.0;
/// Rows shown at once; a longer list scrolls with the selection.
const MAX_ROWS: usize = 10;

/// What the switcher shows.
pub struct Model {
    pub app_name: String,
    /// The `Icon=` value of the app's desktop entry: a name or a path.
    pub icon: Option<String>,
    pub titles: Vec<String>,
    pub selected: usize,
}

pub struct Painter {
    fonts: FontSystem,
    cache: SwashCache,
    family: Option<String>,
    icon_theme: String,
    icons: HashMap<(String, u32), Option<sk::Pixmap>>,
}

impl Painter {
    /// Loads the system fonts, which takes a moment: do it once, at start.
    pub fn new() -> Self {
        Self {
            fonts: FontSystem::new(),
            cache: SwashCache::new(),
            family: cosmic_tk("interface_font", Some("family")),
            icon_theme: cosmic_tk("icon_theme", None).unwrap_or_else(|| "Cosmic".into()),
            icons: HashMap::new(),
        }
    }

    /// Panel size in logical pixels.
    #[allow(
        clippy::cast_possible_truncation,
        clippy::cast_sign_loss,
        clippy::cast_precision_loss
    )]
    pub fn size(&mut self, model: &Model) -> (u32, u32) {
        let header = ICON + GAP + self.text_width(&model.app_name, HEADER_PT, Weight::BOLD);
        let widest = model
            .titles
            .iter()
            .map(|t| self.text_width(t, TITLE_PT, Weight::NORMAL))
            .fold(header, f32::max);
        let w = (widest + 2.0 * (PAD + ROW_PAD)).clamp(MIN_W, MAX_W);
        let rows = model.titles.len().min(MAX_ROWS) as f32;
        let h = 2.0 * PAD + HEADER_H + GAP + rows * ROW_H;
        (w.ceil() as u32, h.ceil() as u32)
    }

    /// Draws the panel at `size` (logical) times `scale` (buffer pixels per
    /// logical pixel).
    #[allow(
        clippy::cast_precision_loss,
        clippy::cast_possible_truncation,
        clippy::cast_sign_loss
    )]
    pub fn draw(
        &mut self,
        model: &Model,
        theme: &Theme,
        size: (u32, u32),
        scale: u32,
    ) -> sk::Pixmap {
        let s = scale as f32;
        let (w, h) = (size.0 as f32, size.1 as f32);
        let mut pixmap = sk::Pixmap::new(size.0 * scale, size.1 * scale).expect("non-empty panel");

        // Panel: a faint outline, then the background inset by one pixel.
        let outline = Rgba(theme.text.0, theme.text.1, theme.text.2, 0.15);
        fill_rounded(
            &mut pixmap,
            (0.0, 0.0, w * s, h * s),
            theme.radius_panel * s,
            outline,
        );
        let bg = Rgba(
            theme.background.0,
            theme.background.1,
            theme.background.2,
            0.97,
        );
        fill_rounded(
            &mut pixmap,
            (1.0, 1.0, w * s - 2.0, h * s - 2.0),
            theme.radius_panel * s - 1.0,
            bg,
        );

        // Header: icon and app name.
        let icon_px = (ICON * s).round() as u32;
        if let Some(icon) = model
            .icon
            .as_deref()
            .and_then(|name| self.icon(name, icon_px))
        {
            let top = (PAD + (HEADER_H - ICON) / 2.0) * s;
            pixmap.draw_pixmap(
                (PAD * s) as i32,
                top as i32,
                icon.as_ref(),
                &sk::PixmapPaint::default(),
                sk::Transform::identity(),
                None,
            );
        }
        let name_x = (PAD + ICON + GAP) * s;
        let name_w = (w - 2.0 * PAD - ICON - GAP) * s;
        self.text(
            &mut pixmap,
            &model.app_name,
            HEADER_PT,
            Weight::BOLD,
            (name_x, PAD * s, name_w, HEADER_H * s),
            theme.text,
            s,
        );

        // Rows, scrolled so the selection stays in view.
        let first = first_row(model);
        for (row, i) in (first..model.titles.len().min(first + MAX_ROWS)).enumerate() {
            let top = (PAD + HEADER_H + GAP + row as f32 * ROW_H) * s;
            if i == model.selected {
                let fill = Rgba(theme.accent.0, theme.accent.1, theme.accent.2, 0.22);
                fill_rounded(
                    &mut pixmap,
                    (PAD * s, top, (w - 2.0 * PAD) * s, ROW_H * s),
                    theme.radius_row * s,
                    fill,
                );
                fill_rounded(
                    &mut pixmap,
                    (PAD * s, top + 8.0 * s, 3.0 * s, (ROW_H - 16.0) * s),
                    1.5 * s,
                    theme.accent,
                );
            }
            let x = (PAD + ROW_PAD) * s;
            let width = (w - 2.0 * (PAD + ROW_PAD)) * s;
            self.text(
                &mut pixmap,
                &model.titles[i],
                TITLE_PT,
                Weight::NORMAL,
                (x, top, width, ROW_H * s),
                theme.text,
                s,
            );
        }
        pixmap
    }

    fn buffer(
        &mut self,
        text: &str,
        pt: f32,
        weight: Weight,
        scale: f32,
        width: Option<f32>,
    ) -> Buffer {
        let mut buffer = Buffer::new(&mut self.fonts, Metrics::new(pt * scale, pt * 1.4 * scale));
        let family = self
            .family
            .as_deref()
            .map_or(Family::SansSerif, Family::Name);
        let mut b = buffer.borrow_with(&mut self.fonts);
        b.set_wrap(Wrap::None);
        b.set_ellipsize(Ellipsize::End(EllipsizeHeightLimit::Lines(1)));
        b.set_size(width, None);
        b.set_text(
            text,
            &Attrs::new().family(family).weight(weight),
            Shaping::Advanced,
            None,
        );
        b.shape_until_scroll(true);
        buffer
    }

    fn text_width(&mut self, text: &str, pt: f32, weight: Weight) -> f32 {
        let buffer = self.buffer(text, pt, weight, 1.0, None);
        buffer
            .layout_runs()
            .map(|run| run.line_w)
            .fold(0.0, f32::max)
    }

    /// Draws one line of text, cut with an ellipsis to fit, centered
    /// vertically in `rect` = (x, y, width, height) in buffer pixels.
    #[allow(clippy::too_many_arguments, clippy::cast_possible_truncation)]
    fn text(
        &mut self,
        pixmap: &mut sk::Pixmap,
        text: &str,
        pt: f32,
        weight: Weight,
        rect: (f32, f32, f32, f32),
        color: Rgba,
        scale: f32,
    ) {
        let mut buffer = self.buffer(text, pt, weight, scale, Some(rect.2));
        let x0 = rect.0.round() as i32;
        let y0 = (rect.1 + (rect.3 - pt * 1.4 * scale) / 2.0).round() as i32;
        buffer.draw(
            &mut self.fonts,
            &mut self.cache,
            to_text_color(color),
            |x, y, w, h, c| {
                blend_rect(pixmap, x0 + x, y0 + y, w, h, c);
            },
        );
    }

    /// The app icon at `px` square, from the icon theme or a path; cached.
    fn icon(&mut self, name: &str, px: u32) -> Option<sk::Pixmap> {
        let key = (name.to_string(), px);
        if !self.icons.contains_key(&key) {
            let loaded = load_icon(name, px, &self.icon_theme);
            self.icons.insert(key.clone(), loaded);
        }
        self.icons[&key].clone()
    }
}

/// The window shown in the top row: the list scrolls so the selection stays
/// in view.
fn first_row(model: &Model) -> usize {
    model
        .selected
        .saturating_sub(MAX_ROWS / 2)
        .min(model.titles.len().saturating_sub(MAX_ROWS))
}

/// The window whose row holds logical height `y` of the panel, if any.
#[allow(clippy::cast_possible_truncation, clippy::cast_sign_loss)]
pub fn row_at(model: &Model, y: f64) -> Option<usize> {
    let offset = (y - f64::from(PAD + HEADER_H + GAP)) / f64::from(ROW_H);
    if offset < 0.0 {
        return None;
    }
    let i = first_row(model) + offset as usize;
    let shown = first_row(model) + MAX_ROWS.min(model.titles.len());
    (i < shown.min(model.titles.len())).then_some(i)
}

/// A COSMIC toolkit setting, such as `icon_theme`, or one field of it.
fn cosmic_tk(key: &str, field: Option<&str>) -> Option<String> {
    let home = std::env::var_os("HOME").map(PathBuf::from)?;
    let path = home
        .join(".config/cosmic/com.system76.CosmicTk/v1")
        .join(key);
    let value: ron::Value = ron::from_str(&std::fs::read_to_string(path).ok()?).ok()?;
    let value = match field {
        None => value,
        Some(f) => match value {
            ron::Value::Map(map) => map.get(&ron::Value::String(f.into()))?.clone(),
            _ => return None,
        },
    };
    value.into_rust::<String>().ok()
}

#[allow(clippy::cast_possible_truncation, clippy::cast_precision_loss)]
fn load_icon(name: &str, px: u32, theme: &str) -> Option<sk::Pixmap> {
    let path = if name.starts_with('/') {
        PathBuf::from(name)
    } else {
        freedesktop_icons::lookup(name)
            .with_size(u16::try_from(px).unwrap_or(u16::MAX))
            .with_theme(theme)
            .with_cache()
            .find()?
    };
    let mut out = sk::Pixmap::new(px, px)?;
    let side = px as f32;
    if path.extension().is_some_and(|e| e == "svg" || e == "svgz") {
        let tree = usvg::Tree::from_data(
            &std::fs::read(&path).ok()?,
            &usvg::Options::default(),
            &usvg::Resolvers::default(),
        )
        .ok()?;
        let svg = tree.size();
        let t = sk::Transform::from_scale(side / svg.width(), side / svg.height());
        resvg::render(&tree, t, &mut out.as_mut());
    } else {
        let img = sk::Pixmap::load_png(&path).ok()?;
        let t = sk::Transform::from_scale(side / img.width() as f32, side / img.height() as f32);
        let paint = sk::PixmapPaint {
            quality: sk::FilterQuality::Bicubic,
            ..Default::default()
        };
        out.draw_pixmap(0, 0, img.as_ref(), &paint, t, None);
    }
    Some(out)
}

#[allow(clippy::cast_possible_truncation, clippy::cast_sign_loss)]
fn to_u8(v: f32) -> u8 {
    (v.clamp(0.0, 1.0) * 255.0).round() as u8
}

fn to_text_color(c: Rgba) -> Color {
    Color::rgba(to_u8(c.0), to_u8(c.1), to_u8(c.2), to_u8(c.3))
}

/// Fills a rounded rectangle (x, y, width, height) in buffer pixels.
#[allow(clippy::many_single_char_names)]
fn fill_rounded(pixmap: &mut sk::Pixmap, rect: (f32, f32, f32, f32), radius: f32, color: Rgba) {
    let (x, y, w, h) = rect;
    let r = radius.min(w / 2.0).min(h / 2.0).max(0.0);
    // Cubic arcs with the standard circle constant.
    let k = r * (1.0 - 0.552_284_8);
    let mut pb = sk::PathBuilder::new();
    pb.move_to(x + r, y);
    pb.line_to(x + w - r, y);
    pb.cubic_to(x + w - k, y, x + w, y + k, x + w, y + r);
    pb.line_to(x + w, y + h - r);
    pb.cubic_to(x + w, y + h - k, x + w - k, y + h, x + w - r, y + h);
    pb.line_to(x + r, y + h);
    pb.cubic_to(x + k, y + h, x, y + h - k, x, y + h - r);
    pb.line_to(x, y + r);
    pb.cubic_to(x, y + k, x + k, y, x + r, y);
    pb.close();
    let Some(path) = pb.finish() else { return };
    let mut paint = sk::Paint::default();
    paint.set_color_rgba8(
        to_u8(color.0),
        to_u8(color.1),
        to_u8(color.2),
        to_u8(color.3),
    );
    paint.anti_alias = true;
    pixmap.fill_path(
        &path,
        &paint,
        sk::FillRule::Winding,
        sk::Transform::identity(),
        None,
    );
}

/// Blends a straight-alpha color over a w x h block of premultiplied pixels.
#[allow(
    clippy::cast_sign_loss,
    clippy::cast_possible_wrap,
    clippy::cast_possible_truncation
)]
#[allow(clippy::many_single_char_names)]
fn blend_rect(pixmap: &mut sk::Pixmap, x: i32, y: i32, w: u32, h: u32, c: Color) {
    let (pw, ph) = (pixmap.width() as i32, pixmap.height() as i32);
    let a = u32::from(c.a());
    if a == 0 {
        return;
    }
    let inv = 255 - a;
    let pixels = pixmap.pixels_mut();
    for py in y.max(0)..(y + h as i32).min(ph) {
        for px in x.max(0)..(x + w as i32).min(pw) {
            let dst = &mut pixels[(py * pw + px) as usize];
            // Source over destination, both premultiplied: s*a + d*(1 - a).
            let out_a = (255 * a + u32::from(dst.alpha()) * inv) / 255;
            let over =
                |s: u8, d: u8| ((u32::from(s) * a + u32::from(d) * inv) / 255).min(out_a) as u8;
            *dst = sk::PremultipliedColorU8::from_rgba(
                over(c.r(), dst.red()),
                over(c.g(), dst.green()),
                over(c.b(), dst.blue()),
                out_a as u8,
            )
            .unwrap_or(*dst);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Renders a sample panel to `target/switcher-sample.png` to look at:
    /// `cargo test -- --ignored`.
    fn model(n: usize, selected: usize) -> Model {
        Model {
            app_name: String::new(),
            icon: None,
            titles: vec![String::new(); n],
            selected,
        }
    }

    #[test]
    fn row_at_maps_heights_to_rows() {
        let top = f64::from(PAD + HEADER_H + GAP);
        let row = f64::from(ROW_H);
        let m = model(3, 0);
        assert_eq!(row_at(&m, top - 1.0), None);
        assert_eq!(row_at(&m, top + 1.0), Some(0));
        assert_eq!(row_at(&m, top + 2.5 * row), Some(2));
        assert_eq!(row_at(&m, top + 3.5 * row), None);
        // 15 windows, selection 12: rows 5..15 show, so row 0 is window 5.
        let m = model(15, 12);
        assert_eq!(row_at(&m, top + 1.0), Some(5));
        assert_eq!(row_at(&m, top + 9.5 * row), Some(14));
    }

    #[test]
    #[ignore = "writes a PNG for a person to inspect"]
    fn render_sample() {
        let model = Model {
            app_name: "Visual Studio Code".into(),
            icon: Some("vscode".into()),
            titles: [
                "main.rs - cosmic-window-keys - Visual Studio Code",
                "README.md - workflow-helper - Visual Studio Code",
                "a very long title that keeps going and going and going until it has to be cut with an ellipsis at the end of the row - Visual Studio Code",
                "obsidian_test - Visual Studio Code",
            ]
            .map(String::from)
            .to_vec(),
            selected: 1,
        };
        let mut painter = Painter::new();
        let size = painter.size(&model);
        let pixmap = painter.draw(&model, &Theme::load(), size, 2);
        pixmap
            .save_png(concat!(
                env!("CARGO_MANIFEST_DIR"),
                "/target/switcher-sample.png"
            ))
            .unwrap();
    }
}
