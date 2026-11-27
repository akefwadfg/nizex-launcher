package dev.nizex.client;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;
import java.util.function.DoubleConsumer;
import java.util.function.DoubleSupplier;

/** Меню Nizex Client (правый Shift): MODS, SETTINGS, страницы OPTIONS у модулей. */
public class NizexMenuScreen extends Screen {
    private static final int W = 440, H = 250;
    private static final int[] PRESETS = {0x8A3DFF, 0x4AA3FF, 0x22C55E, 0xF08A00, 0xEF4444, 0xE8579A, 0x14B8A6, 0xFACC15};
    private static final String[] STYLES = {"Cross", "Dot", "Cross+Dot", "Circle"};
    private static final int ACCENT = -1; // bg = ACCENT -> цвет оформления

    private record Btn(int x, int y, int w, int h, String label, int bg, boolean sel, Runnable act) {
    }

    private static final class Slider {
        int lx, x, y, w;
        String label;
        double min, max;
        boolean isInt;
        int color;
        DoubleSupplier get;
        DoubleConsumer set;
    }

    private final List<Btn> btns = new ArrayList<>();
    private final List<Slider> sliders = new ArrayList<>();
    private int tab = 0;
    private Module page = null;
    private Slider drag = null;
    private int px, py;

    public NizexMenuScreen() {
        super(Text.literal("Nizex Client"));
    }

    @Override
    protected void init() {
        px = (width - W) / 2;
        py = (height - H) / 2;
    }

    @Override
    public boolean shouldPause() {
        return false;
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    private void btn(int x, int y, int w, int h, String label, int bg, boolean sel, Runnable act) {
        btns.add(new Btn(x, y, w, h, label, bg, sel, act));
    }

    private void slider(int lx, int x, int y, int w, String label, double min, double max, boolean isInt, int color,
                        DoubleSupplier get, DoubleConsumer set) {
        Slider s = new Slider();
        s.lx = lx; s.x = x; s.y = y; s.w = w; s.label = label; s.min = min; s.max = max;
        s.isInt = isInt; s.color = color; s.get = get; s.set = set;
        sliders.add(s);
    }

    private int cardX(int i, int cw) { return px + 10 + (i % 3) * (cw + 8); }
    private int cardY(int i) { return py + 38 + (i / 3) * 66; }

    // ───────────── раскладка ─────────────
    private void layout() {
        btns.clear();
        sliders.clear();
        Config cfg = NizexClient.CFG;

        btn(px + W - 20, py + 4, 18, 22, "X", 0, false, this::close);
        if (page == null) {
            btn(px + W - 160, py + 6, 62, 18, "MODS", tab == 0 ? ACCENT : 0xFF202030, tab == 0, () -> tab = 0);
            btn(px + W - 94, py + 6, 62, 18, "SETTINGS", tab == 1 ? ACCENT : 0xFF202030, tab == 1, () -> tab = 1);
        } else {
            btn(px + W - 94, py + 6, 62, 18, "< BACK", 0xFF202030, false, () -> page = null);
        }

        if (page == null && tab == 0) {
            int cw = (W - 20 - 16) / 3;
            Module[] mods = Module.values();
            for (int i = 0; i < mods.length; i++) {
                Module m = mods[i];
                int cx = cardX(i, cw), cy = cardY(i);
                if (m.hud) {
                    btn(cx + 8, cy + 20, cw - 16, 14, "MOVE", 0xFF2A2A3C, false, () -> client.setScreen(new HudEditScreen(this)));
                } else if (m.options) {
                    btn(cx + 8, cy + 20, cw - 16, 14, "OPTIONS", 0xFF2A2A3C, false, () -> page = m);
                }
                boolean en = cfg.enabled(m);
                btn(cx + 8, cy + 40, cw - 16, 14, en ? "ENABLED" : "DISABLED", en ? 0xFF2E9E4F : 0xFFC0392B, false, () -> cfg.toggle(m));
            }
        } else if (page == null) {
            layoutSettings(cfg);
        } else if (page == Module.FULLBRIGHT) {
            slider(px + 14, px + 100, py + 70, 220, "Brightness", 2, 16, true, 0xFFFFD84A,
                    () -> cfg.fbBrightness, v -> { cfg.fbBrightness = (int) v; });
        } else if (page == Module.CROSSHAIR) {
            layoutCrosshair(cfg);
        }
    }

    private void layoutSettings(Config cfg) {
        for (int i = 0; i < PRESETS.length; i++) {
            int col = 0xFF000000 | PRESETS[i];
            final int rgb = PRESETS[i];
            btn(px + 14 + i * 26, py + 54, 20, 20, "", col, !cfg.rainbow && cfg.accent == rgb, () -> {
                cfg.accent = rgb; cfg.accentFromUser = true; cfg.rainbow = false; cfg.save();
            });
        }
        String[] n = {"R", "G", "B"};
        int[] c = {0xFFE05555, 0xFF55C455, 0xFF5588E0};
        for (int i = 0; i < 3; i++) {
            final int sh = 16 - i * 8;
            slider(px + 16, px + 34, py + 92 + i * 18, 220, n[i], 0, 255, true, c[i],
                    () -> (cfg.accent >> sh) & 255,
                    v -> {
                        cfg.accent = (cfg.accent & ~(255 << sh)) | (((int) v) << sh);
                        cfg.accentFromUser = true; cfg.rainbow = false;
                    });
        }
        btn(px + 14, py + 152, 130, 16, "Rainbow: " + (cfg.rainbow ? "ON" : "OFF"), cfg.rainbow ? 0xFF2E9E4F : 0xFF202030, false, () -> {
            cfg.rainbow = !cfg.rainbow; cfg.accentFromUser = true; cfg.save();
        });
        btn(px + 14, py + 180, 200, 20, "EDIT HUD LAYOUT", ACCENT, false, () -> client.setScreen(new HudEditScreen(this)));
    }

    private void layoutCrosshair(Config cfg) {
        for (int i = 0; i < STYLES.length; i++) {
            final int st = i;
            btn(px + 14 + i * 74, py + 58, 70, 16, STYLES[i], cfg.crossStyle == i ? ACCENT : 0xFF202030, cfg.crossStyle == i,
                    () -> { cfg.crossStyle = st; cfg.save(); });
        }
        int lx = px + 14, sx = px + 84, sw = 190, y = py + 90;
        slider(lx, sx, y, sw, "Size", 1, 20, true, 0xFFAAAAAA, () -> cfg.crossSize, v -> cfg.crossSize = (int) v);
        slider(lx, sx, y + 18, sw, "Thickness", 1, 6, true, 0xFFAAAAAA, () -> cfg.crossThick, v -> cfg.crossThick = (int) v);
        slider(lx, sx, y + 36, sw, "Gap", 0, 12, true, 0xFFAAAAAA, () -> cfg.crossGap, v -> cfg.crossGap = (int) v);
        String[] n = {"Red", "Green", "Blue"};
        int[] c = {0xFFE05555, 0xFF55C455, 0xFF5588E0};
        for (int i = 0; i < 3; i++) {
            final int sh = 16 - i * 8;
            slider(lx, sx, y + 60 + i * 18, sw, n[i], 0, 255, true, c[i],
                    () -> (cfg.crossColor >> sh) & 255,
                    v -> { cfg.crossColor = (cfg.crossColor & ~(255 << sh)) | (((int) v) << sh); cfg.crossAccent = false; });
        }
        btn(px + 14, py + 206, 120, 16, "Outline: " + (cfg.crossOutline ? "ON" : "OFF"), cfg.crossOutline ? 0xFF2E9E4F : 0xFF202030, false,
                () -> { cfg.crossOutline = !cfg.crossOutline; cfg.save(); });
        btn(px + 142, py + 206, 150, 16, "Use theme color: " + (cfg.crossAccent ? "ON" : "OFF"), cfg.crossAccent ? 0xFF2E9E4F : 0xFF202030, false,
                () -> { cfg.crossAccent = !cfg.crossAccent; cfg.save(); });
    }

    // ───────────── отрисовка ─────────────
    private static int lighten(int c) {
        int r = Math.min(255, ((c >> 16) & 255) + 28), g = Math.min(255, ((c >> 8) & 255) + 28), b = Math.min(255, (c & 255) + 28);
        return 0xFF000000 | (r << 16) | (g << 8) | b;
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        layout();
        Config cfg = NizexClient.CFG;
        int a = cfg.color();

        ctx.fill(0, 0, width, height, 0x88000000);
        ctx.fill(px - 1, py - 1, px + W + 1, py + H + 1, a);
        ctx.fill(px, py, px + W, py + H, 0xF0101018);
        ctx.fill(px, py, px + W, py + 30, 0xFF16161F);
        ctx.fill(px, py + 30, px + W, py + 31, a);
        ctx.drawText(textRenderer, Text.literal("NIZEX CLIENT").formatted(Formatting.BOLD), px + 10, py + 11, a, true);

        if (page == null && tab == 0) {
            int cw = (W - 20 - 16) / 3;
            Module[] mods = Module.values();
            for (int i = 0; i < mods.length; i++) {
                int cx = cardX(i, cw), cy = cardY(i);
                ctx.fill(cx, cy, cx + cw, cy + 60, 0xFF1B1B26);
                ctx.fill(cx, cy, cx + cw, cy + 1, a);
                String t = mods[i].title;
                ctx.drawText(textRenderer, t, cx + (cw - textRenderer.getWidth(t)) / 2, cy + 6, 0xFFFFFFFF, true);
                if (!mods[i].hud && !mods[i].options) {
                    String d = mods[i].desc;
                    ctx.drawText(textRenderer, d, cx + (cw - textRenderer.getWidth(d)) / 2, cy + 24, 0xFF8888AA, false);
                }
            }
        } else if (page == null) {
            ctx.drawText(textRenderer, "ACCENT COLOR", px + 14, py + 40, 0xFFAAAAAA, false);
            ctx.fill(px + 320, py + 88, px + 400, py + 140, 0xFF000000);
            ctx.fill(px + 321, py + 89, px + 399, py + 139, a);
            String hex = cfg.rainbow ? "RAINBOW" : String.format("#%06X", cfg.accent);
            ctx.drawText(textRenderer, hex, px + 320 + (80 - textRenderer.getWidth(hex)) / 2, py + 146, 0xFFFFFFFF, false);
            ctx.drawText(textRenderer, "HUD", px + 14, py + 170, 0xFFAAAAAA, false);
        } else if (page == Module.FULLBRIGHT) {
            ctx.drawText(textRenderer, "FULLBRIGHT", px + 14, py + 42, 0xFFAAAAAA, false);
            ctx.drawText(textRenderer, "Higher value = brighter world. Enable the module on the MODS tab.", px + 14, py + 100, 0xFF8888AA, false);
        } else if (page == Module.CROSSHAIR) {
            ctx.drawText(textRenderer, "CUSTOM CROSSHAIR", px + 14, py + 42, 0xFFAAAAAA, false);
            ctx.fill(px + 300, py + 50, px + 424, py + 170, 0xFF0A0A12);
            ctx.fill(px + 300, py + 50, px + 424, py + 51, a);
            Crosshair.draw(ctx, px + 362, py + 110, cfg);
            ctx.drawText(textRenderer, "Preview", px + 362 - textRenderer.getWidth("Preview") / 2, py + 176, 0xFF8888AA, false);
            ctx.drawText(textRenderer, cfg.enabled(Module.CROSSHAIR) ? "Module: ENABLED" : "Module: DISABLED (enable on MODS)",
                    px + 300, py + 190, cfg.enabled(Module.CROSSHAIR) ? 0xFF55FF55 : 0xFFFF7777, false);
        }

        for (Slider s : sliders) {
            double v = s.get.getAsDouble();
            int fill = (int) ((v - s.min) / (s.max - s.min) * s.w);
            ctx.drawText(textRenderer, s.label, s.lx, s.y - 1, 0xFFFFFFFF, false);
            ctx.fill(s.x, s.y + 2, s.x + s.w, s.y + 6, 0xFF2A2A38);
            ctx.fill(s.x, s.y + 2, s.x + fill, s.y + 6, s.color);
            ctx.fill(s.x + fill - 2, s.y, s.x + fill + 2, s.y + 8, 0xFFFFFFFF);
            ctx.drawText(textRenderer, String.valueOf((int) Math.round(v)), s.x + s.w + 8, s.y - 1, 0xFFAAAAAA, false);
        }

        for (Btn b : btns) {
            boolean hov = in(mx, my, b.x, b.y, b.w, b.h);
            if (b.label.equals("X")) {
                ctx.drawText(textRenderer, "X", b.x + 5, b.y + 7, hov ? 0xFFFF5555 : 0xFFAAAAAA, false);
                continue;
            }
            int bg = b.bg == ACCENT ? a : b.bg;
            ctx.fill(b.x, b.y, b.x + b.w, b.y + b.h, hov ? lighten(bg) : bg);
            if (b.sel && b.label.isEmpty()) {
                ctx.fill(b.x - 1, b.y - 1, b.x + b.w + 1, b.y, 0xFFFFFFFF);
                ctx.fill(b.x - 1, b.y + b.h, b.x + b.w + 1, b.y + b.h + 1, 0xFFFFFFFF);
                ctx.fill(b.x - 1, b.y, b.x, b.y + b.h, 0xFFFFFFFF);
                ctx.fill(b.x + b.w, b.y, b.x + b.w + 1, b.y + b.h, 0xFFFFFFFF);
            }
            if (!b.label.isEmpty()) {
                ctx.drawText(textRenderer, b.label, b.x + (b.w - textRenderer.getWidth(b.label)) / 2,
                        b.y + (b.h - 8) / 2 + 1, 0xFFFFFFFF, false);
            }
        }
    }

    // ───────────── ввод ─────────────
    private void applySlider(Slider s, double mx) {
        double t = Math.max(0, Math.min(1, (mx - s.x) / s.w));
        double v = s.min + (s.max - s.min) * t;
        if (s.isInt) v = Math.round(v);
        s.set.accept(v);
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        if (button != 0) return true;
        layout();
        for (int i = btns.size() - 1; i >= 0; i--) {
            Btn b = btns.get(i);
            if (in(mx, my, b.x, b.y, b.w, b.h)) {
                b.act.run();
                return true;
            }
        }
        for (Slider s : sliders) {
            if (in(mx, my, s.x - 4, s.y - 3, s.w + 8, 14)) {
                drag = s;
                applySlider(s, mx);
                return true;
            }
        }
        return true;
    }

    @Override
    public boolean mouseDragged(double mx, double my, int button, double dx, double dy) {
        if (drag != null) {
            applySlider(drag, mx);
            return true;
        }
        return super.mouseDragged(mx, my, button, dx, dy);
    }

    @Override
    public boolean mouseReleased(double mx, double my, int button) {
        if (drag != null) {
            drag = null;
            NizexClient.CFG.save();
            return true;
        }
        return super.mouseReleased(mx, my, button);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == GLFW.GLFW_KEY_RIGHT_SHIFT) {
            close();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
