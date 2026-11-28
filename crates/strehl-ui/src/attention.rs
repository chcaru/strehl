//! "Tell me when it is done" (U17 of the 2026-11-28 survey): a render or a
//! capture that ends while the window is not in front asks the system for
//! the owner's attention (Windows flashes the taskbar button; macOS bounces
//! the dock icon). Nothing happens while the window has focus.

use eframe::egui;

/// Asks for attention unless the window is focused.
pub(crate) fn request(ctx: &egui::Context) {
    if wanted(ctx.input(|i| i.viewport().focused)) {
        ctx.send_viewport_cmd(egui::ViewportCommand::RequestUserAttention(
            egui::UserAttentionType::Informational,
        ));
    }
}

/// Only a window known to be in the background asks.
fn wanted(focused: Option<bool>) -> bool {
    focused == Some(false)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_a_window_in_the_background_asks() {
        assert!(wanted(Some(false)));
        assert!(!wanted(Some(true)));
        assert!(!wanted(None), "headless or not yet known: no request");
    }
}
